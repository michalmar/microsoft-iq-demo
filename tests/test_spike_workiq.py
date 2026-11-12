import unittest

import json

from miq_demo.foundry import FoundryClient
from miq_demo.spike_workiq import ArmConnections, diagnose_workiq_response, run_spike

EP = "https://acct.services.ai.azure.com/api/projects/proj"
ARM = "https://management.azure.com/subscriptions/s/resourceGroups/rg/providers/Microsoft.CognitiveServices/accounts/a/projects/proj"


LIST_TOOLS = {"type": "mcp_list_tools", "server_label": "workiq",
              "tools": [{"name": "retrieve"}, {"name": "fetch"}, {"name": "ask"}]}


def call(output, name="fetch", error=None):
    item = {"type": "mcp_call", "server_label": "workiq", "name": name,
            "arguments": "{\"entityUrls\":[\"/me\"]}", "output": output, "status": "completed"}
    if error is not None:
        item["error"] = error
    return item


def answer(text):
    return {"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": text}]}


class DiagnoseWorkIqResponseTest(unittest.TestCase):
    def test_missing_billing_policy_is_named_and_proves_the_tool_was_reached(self):
        # Verbatim shape of the live 2026-11-10 admin call through the UserEntraToken connection.
        msg = "The caller tenant does not have a billing policy configured for WorkIQ.\n"
        d = diagnose_workiq_response({"output": [LIST_TOOLS, call(msg), answer(msg.strip())]})
        self.assertEqual(d.outcome, "billing_policy_missing")
        self.assertEqual(d.tools_listed, ["retrieve", "fetch", "ask"])
        self.assertEqual(d.calls, [("fetch", msg.strip())])
        self.assertIn("billing policy", d.advice)

    def test_profile_data_is_success_with_identity_evidence(self):
        out = '{"displayName":"Jana Králová","userPrincipalName":"jana.kralova@contoso.cz"}'
        d = diagnose_workiq_response({"output": [LIST_TOOLS, call(out), answer("Jste Jana Králová.")]})
        self.assertEqual(d.outcome, "data")
        self.assertEqual(d.identity, "jana.kralova@contoso.cz")

    def test_consent_required_error_is_named(self):
        err = {"message": '{"errors":[{"type":"a2a_preview","error":{"code":"CONSENT_REQUIRED",'
                          '"message":"https://login.microsoftonline.com/consent"}}]}'}
        d = diagnose_workiq_response({"output": [LIST_TOOLS, call(None, error=err)]})
        self.assertEqual(d.outcome, "consent_required")
        self.assertIn("M2", d.advice)

    def test_no_tool_call_is_not_success(self):
        d = diagnose_workiq_response({"output": [LIST_TOOLS, answer("Nevím.")]})
        self.assertEqual(d.outcome, "no_tool_call")

    def test_tool_listing_failure_is_named(self):
        item = {"type": "mcp_list_tools", "server_label": "workiq", "tools": [],
                "error": {"message": "401 Unauthorized"}}
        d = diagnose_workiq_response({"output": [item]})
        self.assertEqual(d.outcome, "tool_auth_failed")
        self.assertIn("401", d.detail)


class FakeCloud:
    """HTTP-boundary fake for ARM project connections + Foundry agents/Responses."""

    def __init__(self, response=None, fail_response=False):
        self.connections, self.agents, self.log = {}, {}, []
        self.response = response or {"output": [LIST_TOOLS, call('{"userPrincipalName":"jana@x.cz"}')]}
        self.fail_response = fail_response

    def __call__(self, method, url, headers, body):
        path = url.split("?")[0]
        self.log.append((method, path))
        if path.startswith(ARM + "/connections/"):
            name = path.rsplit("/", 1)[1]
            if method == "PUT":
                self.connections[name] = json.loads(body)["properties"]
                return 200, {"name": name}
            if method == "DELETE":
                self.connections.pop(name, None)
                return 200, None
        if path == EP + "/agents" and method == "POST":
            d = json.loads(body)
            self.agents[d["name"]] = d["definition"]
            return 200, {"name": d["name"]}
        if path.startswith(EP + "/agents/"):
            name = path[len(EP + "/agents/"):].split("/")[0]
            if method == "DELETE":
                self.agents.pop(name, None)
                return 200, None
            if path.endswith("/responses") and method == "POST":
                if self.fail_response:
                    return 500, {"error": "boom"}
                return 200, self.response
        raise AssertionError(f"unexpected {method} {url}")


class RunSpikeTest(unittest.TestCase):
    def clients(self, cloud):
        return (ArmConnections(ARM, token=lambda: "arm", transport=cloud),
                FoundryClient(EP, token=lambda: "admin", transport=cloud),
                FoundryClient(EP, token=lambda: "jana", transport=cloud))

    def test_user_call_goes_through_a_user_entra_token_connection_and_cleans_up(self):
        cloud = FakeCloud()
        arm, admin, user = self.clients(cloud)
        d = run_spike(arm, admin, user, "spike5-workiq", "Kdo jsem?", model="gpt-5.5")
        self.assertEqual((d.outcome, d.identity), ("data", "jana@x.cz"))
        self.assertEqual(cloud.connections, {})
        self.assertEqual(cloud.agents, {})
        put = [p for m, p in cloud.log if m == "PUT"]
        self.assertEqual(put, [ARM + "/connections/spike5-workiq"])

    def test_connection_is_user_entra_token_for_the_work_iq_audience(self):
        cloud = FakeCloud()
        seen = {}
        orig = cloud.__call__

        def spy(method, url, headers, body):
            if method == "PUT":
                seen.update(json.loads(body)["properties"])
            return orig(method, url, headers, body)
        arm, admin, user = self.clients(spy)
        run_spike(arm, admin, user, "spike5-workiq", "Kdo jsem?", model="gpt-5.5")
        self.assertEqual(seen["authType"], "UserEntraToken")
        self.assertEqual(seen["audience"], "fdcc1f02-fc51-4226-8753-f668596af7f7")
        self.assertEqual(seen["target"], "https://workiq.svc.cloud.microsoft/mcp")

    def test_throwaway_resources_are_deleted_even_when_the_call_fails(self):
        cloud = FakeCloud(fail_response=True)
        arm, admin, user = self.clients(cloud)
        with self.assertRaises(Exception):
            run_spike(arm, admin, user, "spike5-workiq", "Kdo jsem?", model="gpt-5.5")
        self.assertEqual((cloud.connections, cloud.agents), ({}, {}))

    def test_refuses_to_touch_anything_not_named_as_a_spike_resource(self):
        cloud = FakeCloud()
        arm, admin, user = self.clients(cloud)
        with self.assertRaises(ValueError):
            run_spike(arm, admin, user, "karel-v4", "Kdo jsem?", model="gpt-5.5")
        self.assertEqual(cloud.log, [])


if __name__ == "__main__":
    unittest.main()
