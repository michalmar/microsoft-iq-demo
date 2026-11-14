import contextlib
import hashlib
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, unquote

from miq_demo.config import SUBSCRIPTION_ID, TENANT_DOMAIN, TENANT_ID
from miq_demo.demo_day import main
from miq_demo.identities import CONSENT_AUDIENCES, FOUNDRY_APP_ID
from miq_demo.workiq_seed import main as seed_main


JANA = f"jana.kralova@{TENANT_DOMAIN}"


class DemoDayTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.output = self.root / "attempt"
        self.calls = []
        self.requests = []
        self.codes = {}
        self.outputs = {}
        self.verdicts = {}
        self.consent = {"workiq": True, "fabric": True}
        self.interrupt = None
        self.env = {
            "WEB_PROVIDER": "webiq", "WEBIQ_API_KEY": "test-key-not-for-output",
            "FABRIC_CAPACITY_NAME": "demo", "AZURE_AI_PROJECT_ENDPOINT": "https://demo.invalid",
            "MIQ_SEEDER_APP_ID": "seeder",
            "MIQ_TENANT_CONSENT_WORKIQ": "granted", "MIQ_TENANT_CONSENT_FABRIC": "granted",
        }
        for name, text in {
            ".env.apps": "MIQ_SEEDER_CLIENT_SECRET=fake-secret",
            ".env.users": "MIQ_LUKAS_PASSWORD=fake-password\nMIQ_MARTINA_PASSWORD=fake-password",
        }.items():
            path = self.root / name
            path.write_text(text)
            path.chmod(0o600)

    def run_command(self, argv, **kwargs):
        self.requests.append(argv)
        if argv[:2] == ["git", "check-ignore"]:
            return subprocess.CompletedProcess(argv, 0)
        if argv[:3] == ["azd", "env", "get-values"]:
            return subprocess.CompletedProcess(argv, 0, "\n".join(f"{k}={v}" for k, v in self.env.items()), "")
        if argv[:3] == ["az", "account", "show"]:
            user = JANA if kwargs["env"]["AZURE_CONFIG_DIR"].endswith("jana") else f"admin@{TENANT_DOMAIN}"
            return subprocess.CompletedProcess(argv, 0, json.dumps({
                "tenantId": TENANT_ID, "id": SUBSCRIPTION_ID, "user": {"name": user},
            }), "")
        if argv[:3] == ["az", "account", "get-access-token"]:
            return subprocess.CompletedProcess(argv, 0, "fake-token", "")
        self.calls.append((argv, kwargs))
        module = argv[2].rsplit(".", 1)[-1]
        if module == "capacity":
            result = {"state": "Paused" if "suspend" in argv else "Active",
                      "sku": argv[4] if argv[3] == "scale" else "F8"}
        elif module == "smoke":
            result = None
            text = "\n".join(json.dumps({
                "agent": f"karel-v{i}", "demo_date": kwargs["env"]["DEMO_DATE"], "policy": "hybrid-v1",
                "verdict": self.verdicts.get(f"v{i}", "PASS"),
                "passed": self.verdicts.get(f"v{i}", "PASS") == "PASS", "failures": [],
            }) for i in range(5))
        elif module == "warmup":
            result = None
            text = '\n'.join(json.dumps({"connection": name, "ok": True})
                             for name in ("fabric-data-agent", "foundry-iq-kb"))
        else:
            result = {module: "ok"}
        key = argv[3] if module in ("capacity", "workiq_seed") else module
        if key == self.interrupt:
            kwargs["stdout"].write("partial first attempt")
            raise KeyboardInterrupt
        kwargs["stdout"].write(self.outputs.get(key, json.dumps(result) if result is not None else text))
        return subprocess.CompletedProcess(argv, self.codes.get(key, 0))

    def graph(self, request, **kwargs):
        self.assertEqual(request.get_method(), "GET", "preflight must never repair/create consent")
        url = unquote(request.full_url)
        if "/organization?" in url:
            data = {"value": [{"id": TENANT_ID}]}
        elif "/me?" in url:
            data = {"userPrincipalName": f"admin@{TENANT_DOMAIN}"}
        elif "/users/" in url:
            data = {"id": "jana-id"}
        elif "/servicePrincipals?" in url:
            app_id = url.split("'")[1]
            data = {"value": [{"id": app_id}]}
        elif "/oauth2PermissionGrants?" in url:
            self.assertIn(FOUNDRY_APP_ID, url)
            audience, app_id, scopes = next(a for a in CONSENT_AUDIENCES if a[1] in url)
            data = {"value": ([{"consentType": "Principal", "principalId": "jana-id",
                                "scope": " ".join(scopes)}] if self.consent[audience] else [])}
        else:
            self.fail(f"unexpected HTTP boundary: {url}")
        return io.BytesIO(json.dumps(data).encode())

    def invoke(self, *extra):
        args = ["--date", "2026-11-26", "--root", str(self.root),
                "--output-dir", str(self.output), *extra]
        with patch("subprocess.run", side_effect=self.run_command), patch.dict("os.environ", {}, clear=True), (
            patch("urllib.request.urlopen", side_effect=self.graph)
        ):
            with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
                code = main(args)
        return code, out.getvalue()

    def test_explicit_execution_prepares_all_versions_in_order_and_keeps_first_attempt(self):
        code, text = self.invoke("--execute", "--scale", "F8", "--background")
        self.assertEqual(code, 3, text)
        stages = [(a[2].rsplit(".", 1)[-1], a[3] if len(a) > 3 else "") for a, _ in self.calls]
        self.assertEqual(stages, [
            ("workiq_seed", "auth"), ("capacity", "resume"), ("capacity", "scale"), ("workiq_seed", "reset"),
            ("workiq_seed", "seed"), ("warmup", "--azure-config-dir"), ("smoke", "--versions"),
        ])
        for argv, kwargs in self.calls:
            self.assertEqual(kwargs["env"]["DEMO_DATE"], "2026-11-26")
            self.assertEqual(kwargs["cwd"], self.root.resolve())
            if "workiq_seed" in argv[2]:
                self.assertIn("--non-interactive", argv)
            if "smoke" in argv[2]:
                self.assertEqual(argv[argv.index("--versions") + 1:argv.index("--json")],
                                 ["v0", "v1", "v2", "v3", "v4"])
                self.assertIn("--run-context", argv)
                self.assertIn("--as-user", argv)
                self.assertIn("--background", argv)
        report = json.loads((self.output / "summary.json").read_text())
        self.assertEqual(report["decision"], "NEEDS-REVIEW")
        self.assertTrue(all(s["seconds"] >= 0 for s in report["stages"]))
        self.assertIn("NEEDS-REVIEW", text)
        self.assertNotIn(self.env["WEBIQ_API_KEY"], text + (self.output / "summary.json").read_text())
        raw = (self.output / "smoke.stdout").read_bytes()
        self.calls.clear()
        code, _ = self.invoke("--execute")
        self.assertNotEqual(code, 0)
        self.assertEqual(self.calls, [])
        self.assertEqual((self.output / "smoke.stdout").read_bytes(), raw)

    def test_missing_manual_prerequisites_are_named_before_any_operational_stage(self):
        del self.env["WEBIQ_API_KEY"]
        self.env["MIQ_TENANT_CONSENT_WORKIQ"] = "failed"
        del self.env["MIQ_TENANT_CONSENT_FABRIC"]
        self.consent = {"workiq": False, "fabric": False}
        code, text = self.invoke("--execute", "--suspend")
        self.assertNotEqual(code, 0)
        self.assertEqual(self.calls, [])
        self.assertIn("M1", text)
        self.assertIn("WEBIQ_API_KEY", text)
        self.assertIn("M2", text)
        self.assertIn("Work IQ", text)
        self.assertIn("Fabric", text)

    def test_machine_pass_does_not_skip_essential_source_linked_web_review(self):
        code, text = self.invoke("--execute")
        report = json.loads((self.output / "summary.json").read_text())
        self.assertEqual(code, 3, text)
        smoke = next(s for s in report["stages"] if s["stage"] == "smoke")
        self.assertEqual(smoke["status"], "NEEDS-REVIEW")
        self.assertEqual(smoke["versions"], {f"v{i}": "PASS" for i in range(5)})
        self.assertIn("web-alerts", smoke["detail"])
        self.assertIn("source-linked", smoke["detail"])
        self.assertIn("smoke.stdout", smoke["detail"])
        self.assertNotIn("NO-GO", text)

    def test_seed_failure_stops_preparation_but_runs_each_requested_cleanup_once(self):
        self.codes["seed"] = 3
        self.codes["scale"] = 1
        code, text = self.invoke("--execute", "--scale-down", "F2", "--suspend")
        self.assertEqual(code, 1, text)
        actions = [a[3] for a, _ in self.calls]
        self.assertEqual(actions, ["auth", "resume", "reset", "seed", "scale", "suspend"])
        report = json.loads((self.output / "summary.json").read_text())
        status = {s["stage"]: s["status"] for s in report["stages"]}
        self.assertEqual(status["seed"], "FAIL")
        self.assertEqual(status["warmup"], "SKIPPED")
        self.assertEqual(status["smoke"], "SKIPPED")
        self.assertEqual(status["scale-down"], "FAIL")
        self.assertEqual(status["suspend"], "PASS")
        self.assertIn("NO-GO", text)

    def test_sender_auth_gate_is_noninteractive_and_precedes_capacity_and_reset(self):
        self.codes["auth"] = 1
        code, text = self.invoke("--execute", "--suspend")
        self.assertEqual(code, 1, text)
        self.assertEqual([a[3] for a, _ in self.calls], ["auth"])
        self.assertIn("--non-interactive", self.calls[0][0])
        self.assertIn("Teams senders", text)

    def test_resume_must_reach_active_before_any_reset(self):
        self.outputs["resume"] = '{"state": "Paused", "sku": "F8"}'
        code, text = self.invoke("--execute", "--suspend")
        self.assertEqual(code, 1, text)
        self.assertEqual([a[3] for a, _ in self.calls], ["auth", "resume", "suspend"])
        self.assertIn("resume: FAIL", text)
        self.assertIn("Active", text)

    def test_warmup_must_report_both_fabric_and_kb_before_smoke(self):
        self.outputs["warmup"] = '{"connection": "fabric-data-agent", "ok": true}'
        code, text = self.invoke("--execute")
        self.assertEqual(code, 1, text)
        self.assertNotIn("smoke", [a[2].rsplit(".", 1)[-1] for a, _ in self.calls])
        self.assertIn("warmup: FAIL", text)
        self.assertIn("foundry-iq-kb", text)

    def test_nonzero_smoke_exit_cannot_be_hidden_by_machine_pass_records(self):
        self.codes["smoke"] = 1
        code, text = self.invoke("--execute")
        self.assertEqual(code, 1, text)
        self.assertIn("smoke: FAIL", text)

    def test_existing_per_user_consent_is_not_blocked_by_stale_admin_consent_flags(self):
        self.env["MIQ_TENANT_CONSENT_WORKIQ"] = "failed"
        self.env["MIQ_TENANT_CONSENT_FABRIC"] = "failed"
        code, text = self.invoke("--execute")
        self.assertEqual(code, 3, text)
        self.assertIn("preflight: PASS", text)

    def test_seed_auth_cli_honors_noninteractive_without_requesting_a_device_code(self):
        grants = []

        def entra(request, **kwargs):
            if request.get_method() == "GET":
                return self.graph(request, **kwargs)
            self.assertTrue(request.full_url.endswith("/token"), "must not request an interactive device code")
            grant = parse_qs(request.data.decode())["grant_type"][0]
            grants.append(grant)
            body = {"access_token": "fake-app-token"} if grant == "client_credentials" else {
                "error": "invalid_grant", "error_codes": [50079]}
            result = io.BytesIO(json.dumps(body).encode())
            result.status = 200 if grant == "client_credentials" else 400
            return result

        with patch("subprocess.run", side_effect=self.run_command), patch.dict("os.environ", {}, clear=True), (
            patch("urllib.request.urlopen", side_effect=entra)
        ), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as err:
            code = seed_main(["auth", "lukas", "--non-interactive", "--root", str(self.root)])
        self.assertEqual(code, 1)
        self.assertEqual(grants, ["client_credentials", "password"])
        self.assertIn("Device-code sign-in is required", err.getvalue())

    def test_summary_binds_review_to_private_raw_first_attempt_artifacts(self):
        self.invoke("--execute")
        report = json.loads((self.output / "summary.json").read_text())
        smoke = next(s for s in report["stages"] if s["stage"] == "smoke")
        self.assertEqual(smoke["stdout_sha256"],
                         hashlib.sha256((self.output / "smoke.stdout").read_bytes()).hexdigest())
        self.assertEqual(report["configured_web_provider"], "webiq")
        self.assertEqual(report["agent_configuration"], "existing deployed agents; no redeployment or model change")
        self.assertGreaterEqual(report["seconds"], 0)
        self.assertEqual(self.output.stat().st_mode & 0o777, 0o700)
        for path in self.output.iterdir():
            self.assertEqual(path.stat().st_mode & 0o077, 0)

    def test_execution_requires_explicit_write_authorization_before_even_reading_cloud_config(self):
        code, _ = self.invoke()
        self.assertEqual(code, 2)
        self.assertEqual(self.requests, [])
        self.assertFalse(self.output.exists())

    def test_another_working_date_and_pinned_model_propagate_without_invented_month_restrictions(self):
        self.env["MIQ_CHAT_MODEL"] = "gpt-6.1-sol"
        code, text = self.invoke("--execute", "--date", "2027-01-07")
        self.assertEqual(code, 3, text)
        for argv, kwargs in self.calls:
            self.assertEqual(kwargs["env"]["DEMO_DATE"], "2027-01-07")
            self.assertEqual(kwargs["env"]["MIQ_CHAT_MODEL"], "gpt-6.1-sol")
            if "--date" in argv:
                self.assertEqual(argv[argv.index("--date") + 1], "2027-01-07")
        self.assertTrue(all(a[2] != "miq_demo.agents" for a, _ in self.calls))

    def test_web_provider_must_be_explicit_and_never_silently_falls_back_to_bing(self):
        del self.env["WEB_PROVIDER"]
        code, text = self.invoke("--execute")
        self.assertEqual(code, 1, text)
        self.assertEqual(self.calls, [])
        self.assertIn("WEB_PROVIDER explicitly", text)

    def test_wrong_demo_target_prevents_operational_stages_and_cleanup(self):
        self.env["AZURE_SUBSCRIPTION_ID"] = "wrong-subscription"
        code, text = self.invoke("--execute", "--suspend")
        self.assertEqual(code, 1, text)
        self.assertEqual(self.calls, [])
        self.assertIn("outside the demo scope", text)

    def test_smoke_review_exit_is_a_hold_and_preserves_original_per_version_verdicts(self):
        self.verdicts["v3"] = "NEEDS-REVIEW"
        self.codes["smoke"] = 1
        code, text = self.invoke("--execute", "--scale-down", "F2", "--suspend")
        self.assertEqual(code, 3, text)
        self.assertIn("smoke: NEEDS-REVIEW", text)
        self.assertIn("scale-down: PASS", text)
        self.assertIn("suspend: PASS", text)
        report = json.loads((self.output / "summary.json").read_text())
        smoke = next(s for s in report["stages"] if s["stage"] == "smoke")
        self.assertEqual(smoke["versions"]["v3"], "NEEDS-REVIEW")
        self.assertEqual(smoke["exit_code"], 1)

    def test_partial_smoke_evidence_cannot_be_accepted(self):
        self.outputs["smoke"] = '{"agent":"karel-v0","verdict":"PASS","policy":"hybrid-v1","demo_date":"2026-11-26"}'
        code, text = self.invoke("--execute")
        self.assertEqual(code, 1, text)
        self.assertIn("smoke: FAIL", text)
        self.assertIn("exactly v0-v4", text)

    def test_interrupted_seed_retains_partial_evidence_and_attempts_explicit_cleanup(self):
        self.interrupt = "seed"
        code, text = self.invoke("--execute", "--suspend")
        self.assertEqual(code, 130, text)
        self.assertEqual((self.output / "seed.stdout").read_text(), "partial first attempt")
        self.assertEqual([a[3] for a, _ in self.calls], ["auth", "resume", "reset", "seed", "suspend"])
        self.assertIn("seed: FAIL", text)
        self.assertIn("smoke: SKIPPED", text)

    def test_blocking_smoke_verdict_is_not_relabelled_as_manual_review(self):
        self.verdicts["v2"] = "FAIL"
        self.codes["smoke"] = 1
        code, text = self.invoke("--execute")
        self.assertEqual(code, 1, text)
        self.assertIn("NO-GO", text)
        self.assertIn("smoke: FAIL", text)
        raw = [json.loads(line) for line in (self.output / "smoke.stdout").read_text().splitlines()]
        self.assertEqual(raw[2]["verdict"], "FAIL")

    def test_summary_storage_failure_blocks_preparation_without_misreporting_preflight(self):
        original_open = Path.open
        failures = []

        def storage(path, *args, **kwargs):
            if path.name == "summary.json" and not failures:
                failures.append(True)
                raise PermissionError("test evidence failure")
            return original_open(path, *args, **kwargs)

        with patch("pathlib.Path.open", new=storage):
            code, text = self.invoke("--execute", "--suspend")
        self.assertEqual(code, 1, text)
        self.assertIn("preflight: PASS", text)
        self.assertIn("evidence: FAIL", text)
        self.assertIn("suspend: SKIPPED", text)
        self.assertEqual([a[3] for a, _ in self.calls], ["auth"])


if __name__ == "__main__":
    unittest.main()
