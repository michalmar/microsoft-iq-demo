"""Offline tests for the #8 Fabric connection, karel-v1 tool wiring and warm-up (HTTP boundary faked).

They validate code paths only; live evidence is recorded in docs/fabric.md and issue #8.
"""
import json
import unittest

from miq_demo.agent_definition import build_agent_definition
from miq_demo.agents import tool_specs
from miq_demo.config import ConfigError, Settings
from miq_demo.connections import (FABRIC_CONNECTION, KB_CONNECTION, POWERBI_AUDIENCE, WEBIQ_CONNECTION, WEBIQ_MCP,
                                  connection_target, fabric_connection_properties, fabric_tool,
                                  kb_connection_properties, kb_tool, resolve_fabric_mcp, upsert_connection,
                                  wanted_web_connection, webiq_connection_properties)
from miq_demo.fabric_client import FabricError
from miq_demo.foundry import ArmConnections, project_arm_id
from miq_demo.warmup import warm_up

ARM = ("https://management.azure.com/subscriptions/s/resourceGroups/rg/providers/"
       "Microsoft.CognitiveServices/accounts/acct/projects/proj")
MCP = "https://api.fabric.microsoft.com/v1/mcp/workspaces/ws/dataagents/da/agent"


class FakeArm:
    def __init__(self):
        self.connections, self.writes = {}, []

    def __call__(self, method, url, headers, body):
        path, _, query = url.partition("?")
        assert query == "api-version=2025-06-01", query
        assert path.startswith(ARM + "/connections/"), url
        name = path.rsplit("/", 1)[1]
        if method == "GET":
            c = self.connections.get(name)
            return (200, {"name": name, "properties": c}) if c else (404, {"error": {"code": "NotFound"}})
        if method == "PUT":
            self.writes.append(name)
            self.connections[name] = json.loads(body)["properties"]
            return 200, {"name": name}
        raise AssertionError(f"unexpected {method} {url}")


def arm(fake):
    return ArmConnections(ARM, token=lambda: "t", transport=fake)


class FabricConnectionTest(unittest.TestCase):
    def test_connection_is_user_entra_token_remote_tool_for_the_power_bi_audience(self):
        p = fabric_connection_properties(MCP)
        self.assertEqual((p["authType"], p["audience"], p["category"], p["group"], p["target"], p["metadata"]),
                         ("UserEntraToken", POWERBI_AUDIENCE, "RemoteTool", "GenericProtocol", MCP,
                          {"type": "custom_MCP"}))
        self.assertNotIn("credentials", p)

    def test_upsert_creates_then_leaves_an_identical_connection_alone(self):
        fake = FakeArm()
        self.assertEqual(upsert_connection(arm(fake), FABRIC_CONNECTION, fabric_connection_properties(MCP)), "created")
        self.assertEqual(upsert_connection(arm(fake), FABRIC_CONNECTION, fabric_connection_properties(MCP)), "unchanged")
        self.assertEqual(fake.writes, [FABRIC_CONNECTION])

    def test_changed_endpoint_updates_the_connection(self):
        fake = FakeArm()
        upsert_connection(arm(fake), FABRIC_CONNECTION, fabric_connection_properties(MCP))
        other = MCP.replace("/da/", "/da2/")
        self.assertEqual(upsert_connection(arm(fake), FABRIC_CONNECTION, fabric_connection_properties(other)), "updated")
        self.assertEqual(connection_target(arm(fake)), other)

    def test_missing_connection_refuses_instead_of_inventing_a_target(self):
        with self.assertRaises(ConfigError):
            connection_target(arm(FakeArm()))

    def test_project_arm_id_is_parsed_from_the_project_endpoint(self):
        s = Settings(chat_model="gpt-5.5", project_endpoint="https://acct.services.ai.azure.com/api/projects/proj",
                     subscription_id="s", resource_group="rg")
        self.assertEqual(project_arm_id(s), ARM)


class ResolveFabricMcpTest(unittest.TestCase):
    class FakeFabric:
        def __init__(self, items):
            self.items, self.calls = items, []

        def list(self, path):
            self.calls.append(path)
            return self.items[path]

    def test_explicit_ids_win_without_any_fabric_call(self):
        fabric = self.FakeFabric({})
        url = resolve_fabric_mcp({"FABRIC_WORKSPACE_ID": "ws", "FABRIC_DATA_AGENT_ID": "da"}, fabric)
        self.assertEqual((url, fabric.calls), (MCP, []))

    def test_lookup_by_the_issue_7_display_names(self):
        fabric = self.FakeFabric({
            "/workspaces": [{"id": "x", "displayName": "Other"}, {"id": "ws", "displayName": "Contoso Moravia - Karel Demo"}],
            "/workspaces/ws/dataAgents": [{"id": "da", "displayName": "da_contoso_moravia"}]})
        self.assertEqual(resolve_fabric_mcp({}, fabric), MCP)

    def test_missing_agent_refuses(self):
        fabric = self.FakeFabric({"/workspaces": [{"id": "ws", "displayName": "Contoso Moravia - Karel Demo"}],
                                  "/workspaces/ws/dataAgents": []})
        with self.assertRaises(ConfigError):
            resolve_fabric_mcp({}, fabric)


class KarelV1DefinitionTest(unittest.TestCase):
    def test_v1_is_v0_plus_only_the_fabric_mcp_tool_from_the_deployed_connection(self):
        fake = FakeArm()
        upsert_connection(arm(fake), FABRIC_CONNECTION, fabric_connection_properties(MCP))
        s = Settings(chat_model="gpt-5.5")
        specs = tool_specs(["v0", "v1"], lambda: arm(fake))
        v0, v1 = build_agent_definition("v0", s, specs), build_agent_definition("v1", s, specs)
        self.assertEqual({k: v for k, v in v1.items() if k != "tools"}, {k: v for k, v in v0.items() if k != "tools"})
        self.assertEqual(v1["tools"], [fabric_tool(MCP)])
        self.assertEqual(v1["tools"][0], {"type": "mcp", "server_label": "fabric", "server_url": MCP,
                                          "project_connection_id": FABRIC_CONNECTION, "require_approval": "never"})

    def test_v2_is_v1_plus_only_the_knowledge_base_mcp_tool(self):
        fake = FakeArm()
        upsert_connection(arm(fake), FABRIC_CONNECTION, fabric_connection_properties(MCP))
        kb = "https://srch.search.windows.net/knowledgebases/kb/mcp?api-version=2026-08-01-preview"
        self.assertEqual(upsert_connection(arm(fake), KB_CONNECTION, kb_connection_properties(kb)), "created")
        self.assertEqual(upsert_connection(arm(fake), KB_CONNECTION, kb_connection_properties(kb)), "unchanged")
        p = kb_connection_properties(kb)
        self.assertEqual((p["authType"], p["audience"], p["category"]),
                         ("ProjectManagedIdentity", "https://search.azure.com/", "RemoteTool"))
        s = Settings(chat_model="gpt-5.5")
        specs = tool_specs(["v1", "v2"], lambda: arm(fake))
        v1, v2 = build_agent_definition("v1", s, specs), build_agent_definition("v2", s, specs)
        self.assertEqual({k: v for k, v in v2.items() if k != "tools"}, {k: v for k, v in v1.items() if k != "tools"})
        self.assertEqual(v2["tools"], v1["tools"] + [kb_tool(kb)])
        # The service stores allowed_tools in this canonical shape; any other shape re-versions the agent every run.
        self.assertEqual(v2["tools"][1]["allowed_tools"], {"tool_names": ["knowledge_base_retrieve"]})

    def test_v0_needs_no_connection_lookup(self):
        def boom():
            raise AssertionError("v0 must not read connections")
        self.assertEqual(tool_specs(["v0"], boom), {})


KEY = "test-key-not-a-secret"


class WebIqConnectionTest(unittest.TestCase):
    def test_connection_is_a_custom_keys_remote_mcp_tool_with_the_x_apikey_header(self):
        p = webiq_connection_properties(KEY)
        self.assertEqual((p["authType"], p["category"], p["group"], p["target"], p["metadata"]),
                         ("CustomKeys", "RemoteTool", "GenericProtocol", "https://api.microsoft.ai/v3/mcp",
                          {"type": "custom_MCP"}))
        self.assertEqual(p["credentials"], {"keys": {"x-apikey": KEY}})

    def test_connection_is_wanted_only_when_the_key_is_in_the_env(self):
        self.assertIsNone(wanted_web_connection({}))
        self.assertIsNone(wanted_web_connection({"WEBIQ_API_KEY": "  "}))
        name, props = wanted_web_connection({"WEBIQ_API_KEY": KEY})
        self.assertEqual((name, props["target"]), (WEBIQ_CONNECTION, WEBIQ_MCP))

    def test_rerun_without_a_key_change_writes_nothing_even_though_arm_masks_the_key(self):
        fake = FakeArm()
        self.assertEqual(upsert_connection(arm(fake), WEBIQ_CONNECTION, webiq_connection_properties(KEY)), "created")
        stored = fake.connections[WEBIQ_CONNECTION]
        stored.pop("credentials")  # ARM GET never returns secrets
        self.assertEqual(upsert_connection(arm(fake), WEBIQ_CONNECTION, webiq_connection_properties(KEY)), "unchanged")
        self.assertEqual(fake.writes, [WEBIQ_CONNECTION])


def v3_specs(fake, provider):
    kb = "https://srch.search.windows.net/knowledgebases/kb/mcp?api-version=2026-08-01-preview"
    upsert_connection(arm(fake), FABRIC_CONNECTION, fabric_connection_properties(MCP))
    upsert_connection(arm(fake), KB_CONNECTION, kb_connection_properties(kb))
    s = Settings(chat_model="gpt-5.5", web_provider=provider)
    return s, tool_specs(["v2", "v3"], lambda: arm(fake), provider)


class KarelV3DefinitionTest(unittest.TestCase):
    def test_v3_is_v2_plus_only_the_built_in_web_search_tool_by_default(self):
        s, specs = v3_specs(FakeArm(), "bing")
        v2, v3 = build_agent_definition("v2", s, specs), build_agent_definition("v3", s, specs)
        self.assertEqual({k: v for k, v in v3.items() if k != "tools"}, {k: v for k, v in v2.items() if k != "tools"})
        self.assertEqual(v3["tools"][:-1], v2["tools"])
        self.assertEqual(v3["tools"][-1]["type"], "web_search")
        self.assertEqual(v3["tools"][-1]["search_context_size"], "low")  # 50k TPM gpt-5.5 deployment
        self.assertNotIn("project_connection_id", v3["tools"][-1])

    def test_web_iq_provider_uses_the_deployed_web_iq_connection(self):
        fake = FakeArm()
        upsert_connection(arm(fake), WEBIQ_CONNECTION, webiq_connection_properties(KEY))
        s, specs = v3_specs(fake, "webiq")
        web = build_agent_definition("v3", s, specs)["tools"][-1]
        self.assertEqual(web, {"type": "mcp", "server_label": "web", "server_url": "https://api.microsoft.ai/v3/mcp",
                               "project_connection_id": "web-iq", "require_approval": "never"})
        self.assertNotIn(KEY, json.dumps(web))

    def test_switching_the_provider_changes_only_the_web_tool(self):
        fake = FakeArm()
        upsert_connection(arm(fake), WEBIQ_CONNECTION, webiq_connection_properties(KEY))
        sb, bing = v3_specs(fake, "bing")
        sw, webiq = v3_specs(fake, "webiq")
        for v in ("v0", "v1", "v2"):
            self.assertEqual(build_agent_definition(v, sb, bing), build_agent_definition(v, sw, webiq), v)
        a, b = build_agent_definition("v3", sb, bing), build_agent_definition("v3", sw, webiq)
        self.assertEqual({k: v for k, v in a.items() if k != "tools"}, {k: v for k, v in b.items() if k != "tools"})
        self.assertEqual(a["tools"][:-1], b["tools"][:-1])
        self.assertNotEqual(a["tools"][-1], b["tools"][-1])

    def test_web_iq_without_its_connection_refuses_and_names_the_manual_step(self):
        s, _ = v3_specs(FakeArm(), "bing")
        fake = FakeArm()
        with self.assertRaises(ConfigError) as ctx:
            v3_specs(fake, "webiq")
        self.assertIn("WEBIQ_API_KEY", str(ctx.exception))
        self.assertIn("#16", str(ctx.exception))

    def test_bing_needs_no_web_iq_connection_lookup(self):
        s, specs = v3_specs(FakeArm(), "bing")
        self.assertEqual(specs["web"]["type"], "web_search")


class WarmUpTest(unittest.TestCase):
    def test_one_answer_is_success(self):
        calls = []
        r = warm_up(MCP, "tok", ask=lambda u, t, q: calls.append((u, t)) or "Ohrožených objednávek je 6.")
        self.assertTrue(r["ok"])
        self.assertEqual(calls, [(MCP, "tok")])

    def test_error_is_reported_once_without_retry(self):
        calls = []

        def ask(u, t, q):
            calls.append(u)
            raise FabricError(500, "MCP", u, "boom")
        r = warm_up(MCP, "tok", ask=ask)
        self.assertFalse(r["ok"])
        self.assertIn("boom", r["error"])
        self.assertEqual(len(calls), 1)

    def test_empty_answer_fails(self):
        self.assertFalse(warm_up(MCP, "tok", ask=lambda u, t, q: "  ")["ok"])


if __name__ == "__main__":
    unittest.main()


class WorkIqConnectionTest(unittest.TestCase):
    def test_connection_is_user_entra_token_for_the_work_iq_audience_from_spike_5(self):
        from miq_demo.connections import WORKIQ_CONNECTION, workiq_connection_properties
        p = workiq_connection_properties()
        self.assertEqual(WORKIQ_CONNECTION, "work-iq")
        self.assertEqual((p["authType"], p["audience"], p["category"], p["group"], p["target"], p["metadata"]),
                         ("UserEntraToken", "fdcc1f02-fc51-4226-8753-f668596af7f7", "RemoteTool", "GenericProtocol",
                          "https://workiq.svc.cloud.microsoft/mcp", {"type": "custom_MCP"}))
        self.assertNotIn("credentials", p)

    def test_tool_allows_only_do_action_get_schema_fetch_and_gates_do_action_behind_approval(self):
        from miq_demo.connections import WORKIQ_TOOLS, workiq_tool
        t = workiq_tool("https://workiq.svc.cloud.microsoft/mcp")
        self.assertEqual(WORKIQ_TOOLS, ("do_action", "get_schema", "fetch"))
        self.assertEqual(t["server_label"], "work_iq")
        self.assertEqual(t["project_connection_id"], "work-iq")
        self.assertEqual(t["allowed_tools"], {"tool_names": ["do_action", "get_schema", "fetch"]})
        # do_action can send mail/invitations or post messages: every call needs an explicit approval response.
        self.assertEqual(t["require_approval"], {"always": {"tool_names": ["do_action"]},
                                                 "never": {"tool_names": ["get_schema", "fetch"]}})


class KarelV4DefinitionTest(unittest.TestCase):
    def test_v4_is_v3_plus_only_the_work_iq_tool_from_the_deployed_connection(self):
        from miq_demo.connections import WORKIQ_CONNECTION, workiq_connection_properties, workiq_tool
        fake = FakeArm()
        self.assertEqual(upsert_connection(arm(fake), WORKIQ_CONNECTION, workiq_connection_properties()), "created")
        self.assertEqual(upsert_connection(arm(fake), WORKIQ_CONNECTION, workiq_connection_properties()), "unchanged")
        kb = "https://srch.search.windows.net/knowledgebases/kb/mcp?api-version=2026-08-01-preview"
        upsert_connection(arm(fake), FABRIC_CONNECTION, fabric_connection_properties(MCP))
        upsert_connection(arm(fake), KB_CONNECTION, kb_connection_properties(kb))
        s = Settings(chat_model="gpt-5.5", web_provider="bing")
        specs = tool_specs(["v3", "v4"], lambda: arm(fake), "bing")
        v3, v4 = build_agent_definition("v3", s, specs), build_agent_definition("v4", s, specs)
        self.assertEqual({k: v for k, v in v4.items() if k != "tools"}, {k: v for k, v in v3.items() if k != "tools"})
        self.assertEqual(v4["tools"], v3["tools"] + [workiq_tool("https://workiq.svc.cloud.microsoft/mcp")])

    def test_v4_without_the_work_iq_connection_refuses(self):
        fake = FakeArm()
        upsert_connection(arm(fake), FABRIC_CONNECTION, fabric_connection_properties(MCP))
        upsert_connection(arm(fake), KB_CONNECTION, kb_connection_properties("https://k/mcp"))
        with self.assertRaisesRegex(ConfigError, "work-iq"):
            tool_specs(["v4"], lambda: arm(fake), "bing")
