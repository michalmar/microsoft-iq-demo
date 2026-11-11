"""Offline tests for the #8 Fabric connection, karel-v1 tool wiring and warm-up (HTTP boundary faked).

They validate code paths only; live evidence is recorded in docs/fabric.md and issue #8.
"""
import json
import unittest

from miq_demo.agent_definition import build_agent_definition
from miq_demo.agents import tool_specs
from miq_demo.config import ConfigError, Settings
from miq_demo.connections import (FABRIC_CONNECTION, KB_CONNECTION, POWERBI_AUDIENCE, connection_target,
                                  fabric_connection_properties, fabric_tool, kb_connection_properties, kb_tool,
                                  resolve_fabric_mcp, upsert_connection)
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
