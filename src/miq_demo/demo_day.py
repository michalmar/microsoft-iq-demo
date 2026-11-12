"""One bounded demo-day attempt, reusing the operational CLIs without redeployment."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import date, datetime, timezone
from pathlib import Path
from uuid import uuid4

from miq_demo.capacity import SKUS
from miq_demo.config import (
    ConfigError, TENANT_DOMAIN, TENANT_ID, az_env, current_account, load_environment, load_settings, verify_target,
)
from miq_demo.identities import ApiError, LiveTransport, SecretFile, check_tenant_consent, git_ignored, verify_graph_identity
from miq_demo.scenario import load_scenario
from miq_demo.smoke import ACCEPTANCE_POLICY
from miq_demo.validate import validate

JANA = f"jana.kralova@{TENANT_DOMAIN}"
VERSIONS = ["v0", "v1", "v2", "v3", "v4"]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--date", required=True, type=date.fromisoformat, help="company scenario date, YYYY-MM-DD")
    p.add_argument("--execute", action="store_true", help="authorize reset/reseed, capacity writes and model calls")
    p.add_argument("--root", type=Path, default=Path.cwd(), help="checkout with the existing ignored azd/local config")
    p.add_argument("--output-dir", type=Path, help="new private directory for this attempt; never reused")
    p.add_argument("--azure-config-dir", default=str(Path.home() / ".azure-365-jana"),
                   help="Jana's signed-in CLI profile (operator profile remains in the azd environment)")
    p.add_argument("--scale", choices=SKUS, help="scale to this SKU after resuming")
    p.add_argument("--scale-down", choices=SKUS, help="scale to this SKU afterwards, including on failure")
    p.add_argument("--suspend", action="store_true", help="suspend afterwards, including on failure")
    p.add_argument("--background", action="store_true", help="use the existing bounded smoke background/poll mode")
    args = p.parse_args(argv)
    attempt_started = time.monotonic()
    if not args.execute:
        print("demo-day refused: --execute is required for capacity writes, reset/reseed and model calls",
              file=sys.stderr)
        return 2
    root = args.root.resolve()
    output = args.output_dir or root / "out" / "demo-day" / (
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:8])
    try:
        output.mkdir(parents=True, mode=0o700, exist_ok=False)
    except OSError as e:
        print(f"demo-day refused: cannot create a fresh evidence directory: {e}", file=sys.stderr)
        return 2
    report = {"demo_date": args.date.isoformat(), "decision": "NO-GO", "policy": ACCEPTANCE_POLICY,
              "agent_configuration": "existing deployed agents; no redeployment or model change", "stages": []}
    caller = ["--azure-config-dir", args.azure_config_dir, "--as-user", JANA]
    commands = [("sender-auth", "workiq_seed", ["auth", "--non-interactive"]),
                ("resume", "capacity", ["resume"])]
    if args.scale:
        commands.append(("scale", "capacity", ["scale", args.scale]))
    commands += [
        ("reset", "workiq_seed", ["reset", "--date", args.date.isoformat(), "--non-interactive"]),
        ("seed", "workiq_seed", ["seed", "--date", args.date.isoformat(), "--non-interactive"]),
        ("warmup", "warmup", caller),
        ("smoke", "smoke", ["--versions", *VERSIONS, "--json", "--date", args.date.isoformat(),
                            "--run-context", *caller]),
    ]
    if args.background:
        commands[-1][2].append("--background")
    operations_started = False
    interrupted = False
    missing = []

    def save() -> None:
        path = output / "summary.json"
        with path.open("w", encoding="utf-8") as f:
            os.chmod(path, 0o600)
            json.dump(report, f, indent=2)

    def stage(name: str, module: str, options: list[str]) -> bool:
        started = time.monotonic()
        item = {"stage": name, "status": "FAIL", "seconds": 0.0}
        report["stages"].append(item)
        try:
            with (output / f"{name}.stdout").open("x", encoding="utf-8") as stdout, (
                output / f"{name}.stderr"
            ).open("x", encoding="utf-8") as stderr:
                os.chmod(stdout.name, 0o600)
                os.chmod(stderr.name, 0o600)
                result = subprocess.run([sys.executable, "-m", f"miq_demo.{module}", *options],
                                        cwd=root, env=child_env, stdout=stdout, stderr=stderr, check=False)
            item["exit_code"] = result.returncode
            item["status"] = "PASS" if result.returncode == 0 else "FAIL"
            if result.returncode != 0:
                item["detail"] = f"Exit {result.returncode}; see {name}.stdout and {name}.stderr. No stage retry."
                if module in ("workiq_seed", "warmup", "smoke"):
                    item["detail"] += (" If authentication/consent is missing: M2, sign in as Jana and complete "
                                       "Foundry consent; Teams senders: run workiq_seed auth lukas martina.")
            if module == "capacity" and result.returncode == 0:
                capacity = json.loads((output / f"{name}.stdout").read_text())
                states = ("Paused",) if name == "suspend" else ("Active", "Paused") if name == "scale-down" else ("Active",)
                if capacity.get("state") not in states:
                    raise ValueError(f"capacity did not settle to {'/'.join(states)}; no dependent stage may proceed")
                if options[0] == "scale" and capacity.get("sku") != options[1]:
                    raise ValueError(f"capacity did not reach requested SKU {options[1]}")
            if name == "warmup" and result.returncode == 0:
                warmed = [json.loads(line) for line in (output / "warmup.stdout").read_text().splitlines() if line.strip()]
                if (len(warmed) != 2 or {r.get("connection") for r in warmed} != {"fabric-data-agent", "foundry-iq-kb"}
                        or any(r.get("ok") is not True for r in warmed)):
                    raise ValueError("warm-up must succeed for both fabric-data-agent and foundry-iq-kb")
            if name == "smoke":
                rows = [json.loads(line) for line in (output / "smoke.stdout").read_text().splitlines() if line.strip()]
                if (len(rows) != 5 or {r.get("agent") for r in rows} != {f"karel-{v}" for v in VERSIONS}
                        or any(r.get("policy") != ACCEPTANCE_POLICY or r.get("demo_date") != args.date.isoformat()
                               or r.get("verdict") not in ("PASS", "NEEDS-REVIEW", "FAIL") for r in rows)):
                    raise ValueError("smoke result must contain exactly v0-v4 for this date and acceptance policy")
                item["versions"] = {r["agent"].removeprefix("karel-"): r["verdict"] for r in rows}
                if (result.returncode not in (0, 1) or any(r["verdict"] == "FAIL" for r in rows)
                        or result.returncode != 0 and all(r["verdict"] == "PASS" for r in rows)):
                    item["status"] = "FAIL"
                    item["detail"] = "Smoke failed; inspect immutable smoke.stdout and smoke.stderr. No rerun was attempted."
                else:
                    item["status"] = "NEEDS-REVIEW"
                    item["detail"] = (
                        "hybrid-v1 web-alerts for v3/v4 still requires source-linked manual confirmation "
                        "(docs/acceptance.md), even after machine PASS. Review this attempt's smoke.stdout "
                        "answer and returned sources, plus any NEEDS-REVIEW spans; save a separate adjudication "
                        "bound to the raw evidence hashes. Prior-run adjudications do not approve this attempt."
                    )
        except (ValueError, TypeError, AttributeError) as e:
            item["status"] = "FAIL"
            item["detail"] = f"Invalid {name} evidence: {e}"
        except (OSError, subprocess.SubprocessError) as e:
            item["status"] = "FAIL"
            item["detail"] = f"{type(e).__name__}; see stage evidence"
        except KeyboardInterrupt:
            item["status"] = "FAIL"
            item["detail"] = "Interrupted; partial first-attempt evidence retained. No stage retry."
            raise
        finally:
            item["seconds"] = round(time.monotonic() - started, 3)
            for stream in ("stdout", "stderr"):
                path = output / f"{name}.{stream}"
                if path.is_file():
                    item[f"{stream}_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
            save()
        return item["status"] == "PASS"

    try:
        started = time.monotonic()
        preflight = {"stage": "preflight", "status": "FAIL", "seconds": 0.0}
        report["stages"].append(preflight)
        env = load_environment(root)
        settings = load_settings(env)
        report["configured_web_provider"] = settings.web_provider
        report["configured_chat_model_override"] = env.get("MIQ_CHAT_MODEL")
        if not env.get("WEB_PROVIDER"):
            missing.append("Select WEB_PROVIDER explicitly (webiq or intentionally chosen bing); no automatic fallback.")
        if settings.web_provider == "webiq" and not env.get("WEBIQ_API_KEY", "").strip():
            missing.append("M1: WEBIQ_API_KEY missing; obtain the Web IQ key and save it in the ignored azd environment.")
        for key in ("AZURE_AI_PROJECT_ENDPOINT", "FABRIC_CAPACITY_NAME", "MIQ_SEEDER_APP_ID"):
            if not env.get(key, "").strip():
                missing.append(f"{key} missing; prepare the existing environment before demo day.")
        files = {name: SecretFile(root / name) for name in (".env.apps", ".env.users", ".env.seed-tokens")}
        if not files[".env.apps"].get("MIQ_SEEDER_CLIENT_SECRET"):
            missing.append("MIQ_SEEDER_CLIENT_SECRET missing from ignored .env.apps; restore the operator's seeder config.")
        for sender in ("LUKAS", "MARTINA"):
            if not (files[".env.users"].get(f"MIQ_{sender}_PASSWORD")
                    or files[".env.seed-tokens"].get(f"MIQ_{sender}_SEED_REFRESH_TOKEN")):
                missing.append(f"Teams sender {sender}: restore ignored credentials or run workiq_seed auth "
                               f"{sender.lower()} interactively before preparation.")
        for name in files:
            path = root / name
            if path.exists() and (path.stat().st_mode & 0o077 or not git_ignored(path)):
                missing.append(f"{name} must be gitignored and private (chmod 600); no secrets were changed.")
        missing += [str(failure) for failure in validate(load_scenario(args.date))]
        verify_target(current_account(settings.azure_config_dir))
        verify_target(current_account(args.azure_config_dir), expected_user=JANA)
        http = LiveTransport(TENANT_ID, settings.azure_config_dir,
                             lambda: (env["MIQ_SEEDER_APP_ID"], files[".env.apps"]["MIQ_SEEDER_CLIENT_SECRET"]))
        verify_graph_identity(http, TENANT_ID, TENANT_DOMAIN)
        jana_id = http("GET", f"https://graph.microsoft.com/v1.0/users/{JANA}?$select=id", None, "graph")["id"]
        consent = check_tenant_consent(http, jana_id)
        preflight["consent"] = consent["audiences"]
        for audience in consent["audiences"]:
            if audience["status"] != "granted":
                label = "Work IQ" if audience["audience"] == "workiq" else "Fabric"
                missing.append(f"M2: {label} consent missing; complete identities admin consent or "
                               "sign in as Jana and consent in the Foundry portal. No grants were changed.")
        if missing:
            raise ConfigError("\n".join(missing))
        preflight["status"] = "PASS"
        preflight["seconds"] = round(time.monotonic() - started, 3)
        child_env = az_env(settings.azure_config_dir)
        child_env.update(env)
        child_env["AZURE_CONFIG_DIR"] = settings.azure_config_dir
        child_env["DEMO_DATE"] = args.date.isoformat()
        source = str(Path(__file__).resolve().parents[1])
        child_env["PYTHONPATH"] = os.pathsep.join(filter(None, (source, child_env.get("PYTHONPATH"))))
        ok = True
        for name, module, options in commands:
            if ok:
                if name == "resume":
                    operations_started = True
                ok = stage(name, module, options)
            else:
                report["stages"].append({"stage": name, "status": "SKIPPED", "seconds": 0.0})
    except (ApiError, ConfigError, KeyError, OSError, ValueError, subprocess.SubprocessError) as e:
        failure = preflight
        if preflight["status"] == "PASS":
            failure = {"stage": "evidence", "status": "FAIL", "seconds": 0.0}
            report["stages"].append(failure)
        else:
            preflight["seconds"] = round(time.monotonic() - started, 3)
        if isinstance(e, ApiError):
            failure["detail"] = (f"Graph consent inspection failed ({e.status} {e.code}); M2 consent unverified. "
                                  "Use an operator profile permitted to read consent grants; no grants were changed.")
        else:
            failure["detail"] = (str(e) if isinstance(e, ConfigError) else
                                  f"{type(e).__name__}: check configuration, profiles and evidence directory; "
                                  "M2: Jana's Foundry sign-in/consent is required.")
        if missing and not isinstance(e, ConfigError):
            failure["detail"] = "\n".join([*missing, failure["detail"]])
    except KeyboardInterrupt:
        interrupted = True
        if preflight["status"] != "PASS":
            preflight["detail"] = "Preflight interrupted; no operational stages started."
            preflight["seconds"] = round(time.monotonic() - started, 3)
    finally:
        seen = {s["stage"] for s in report["stages"]}
        for name, _, _ in commands:
            if name not in seen:
                report["stages"].append({"stage": name, "status": "SKIPPED", "seconds": 0.0})
        cleanup = []
        if args.scale_down:
            cleanup.append(("scale-down", ["scale", args.scale_down]))
        if args.suspend:
            cleanup.append(("suspend", ["suspend"]))
        for name, options in cleanup:
            if operations_started:
                try:
                    stage(name, "capacity", options)
                except KeyboardInterrupt:
                    interrupted = True
                except OSError as e:
                    report["stages"].append({"stage": f"{name}-evidence", "status": "FAIL", "seconds": 0.0,
                                             "detail": f"{type(e).__name__}: cannot persist cleanup evidence."})
            else:
                report["stages"].append({"stage": name, "status": "SKIPPED", "seconds": 0.0})
    report["decision"] = ("NO-GO" if interrupted or any(s["status"] == "FAIL" for s in report["stages"]) else
                          "NEEDS-REVIEW" if any(s["status"] == "NEEDS-REVIEW" for s in report["stages"]) else "GO")
    report["seconds"] = round(time.monotonic() - attempt_started, 3)
    try:
        save()
    except OSError as e:
        report["decision"] = "NO-GO"
        print(f"demo-day evidence failed: {type(e).__name__}; summary could not be saved in {output}", file=sys.stderr)
    print(f"{report['decision']} for {report['demo_date']} (evidence: {output})")
    for item in report["stages"]:
        print(f"{item['stage']}: {item['status']} ({item['seconds']:.3f}s)")
        if item.get("detail"):
            print(item["detail"])
    return 130 if interrupted else 0 if report["decision"] == "GO" else 3 if report["decision"] == "NEEDS-REVIEW" else 1


if __name__ == "__main__":
    sys.exit(main())
