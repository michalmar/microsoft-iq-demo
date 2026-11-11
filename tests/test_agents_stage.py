import json
import unittest

from miq_demo.agents import upsert_agent
from miq_demo.foundry import FoundryClient

EP = "https://acct.services.ai.azure.com/api/projects/proj"


class FakeFoundry:
    """In-memory stand-in for the Foundry agents REST surface (HTTP boundary only)."""

    def __init__(self):
        self.agents = {}
        self.writes = []

    def __call__(self, method, url, headers, body):
        assert url.startswith(EP + "/agents"), url
        assert headers["Authorization"] == "Bearer t"
        path, _, query = url[len(EP):].partition("?")
        assert query == "api-version=v1", query
        parts = path.strip("/").split("/")
        data = json.loads(body) if body else None
        if method == "GET" and len(parts) == 2:
            a = self.agents.get(parts[1])
            if a is None:
                return 404, {"error": {"code": "not_found"}}
            return 200, {"object": "agent", "name": parts[1],
                         "versions": {"latest": {"version": str(len(a)), "definition": a[-1]}}}
        if method == "POST" and parts == ["agents"]:
            self.writes.append(("create", data["name"]))
            self.agents[data["name"]] = [data["definition"]]
            return 200, {"name": data["name"], "versions": {"latest": {"version": "1"}}}
        if method == "POST" and len(parts) == 3 and parts[2] == "versions":
            self.writes.append(("version", parts[1]))
            self.agents[parts[1]].append(data["definition"])
            return 200, {"name": parts[1], "version": str(len(self.agents[parts[1]]))}
        raise AssertionError(f"unexpected {method} {url}")


DEF = {"kind": "prompt", "model": "gpt-5.5", "instructions": "Jsi Karel.", "tools": []}


class UpsertAgentTest(unittest.TestCase):
    def setUp(self):
        self.fake = FakeFoundry()
        self.client = FoundryClient(EP, token=lambda: "t", transport=self.fake)

    def test_missing_agent_is_created(self):
        self.assertEqual(upsert_agent(self.client, "karel-v0", DEF), "created")
        self.assertEqual(self.fake.agents["karel-v0"], [DEF])

    def test_rerun_with_same_definition_writes_nothing(self):
        upsert_agent(self.client, "karel-v0", DEF)
        self.assertEqual(upsert_agent(self.client, "karel-v0", DEF), "unchanged")
        self.assertEqual(self.fake.writes, [("create", "karel-v0")])

    def test_changed_instructions_create_a_new_version(self):
        upsert_agent(self.client, "karel-v0", DEF)
        changed = dict(DEF, instructions="Jsi Karel. Odpovídej česky.")
        self.assertEqual(upsert_agent(self.client, "karel-v0", changed), "updated")
        self.assertEqual(self.fake.agents["karel-v0"][-1], changed)

    def test_server_side_defaults_do_not_count_as_drift(self):
        upsert_agent(self.client, "karel-v0", DEF)
        self.fake.agents["karel-v0"][-1] = dict(DEF, temperature=None, rai_config=None)
        self.assertEqual(upsert_agent(self.client, "karel-v0", DEF), "unchanged")


if __name__ == "__main__":
    unittest.main()


class VersionSelectionCliTest(unittest.TestCase):
    """`python3 -m miq_demo.agents --versions v4` reads and writes karel-v4 only; stored karel-v0..v3 stay as they
    are (a diagnostic v4 deployment does not redefine accepted earlier versions)."""

    def test_v4_only_upsert_leaves_the_stored_earlier_versions_untouched(self):
        import contextlib
        import copy
        import io
        from unittest.mock import patch

        from miq_demo import agents
        from miq_demo.config import load_settings

        settings = load_settings({"AZURE_AI_PROJECT_ENDPOINT": EP})
        tools = {name: {"type": "mcp", "server_label": name} for name in ("fabric", "foundry_iq", "web", "work_iq")}

        class Client:
            def __init__(self):
                self.agents = {f"karel-v{n}": {"kind": "prompt", "instructions": f"stored v{n}"} for n in range(4)}
                self.reads, self.writes = [], []

            def get_agent(self, name):
                self.reads.append(name)
                a = self.agents.get(name)
                return a and {"versions": {"latest": {"definition": a}}}

            def create_agent(self, name, definition):
                self.writes.append(("create", name))
                self.agents[name] = definition

            def create_agent_version(self, name, definition):
                self.writes.append(("version", name))
                self.agents[name] = definition

        client = Client()
        before = copy.deepcopy(client.agents)
        with patch.object(agents, "load_environment", return_value={}), \
                patch.object(agents, "load_settings", return_value=settings), \
                patch.object(agents, "current_account", return_value={}), \
                patch.object(agents, "verify_target"), \
                patch.object(agents, "az_cli_token", return_value=lambda: "offline"), \
                patch.object(agents, "FoundryClient", return_value=client), \
                patch.object(agents, "tool_specs", return_value=tools) as specs, \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(agents.main(["--versions", "v4"]), 0)
            self.assertEqual(agents.main(["--versions", "v4"]), 0)
        self.assertEqual(client.writes, [("create", "karel-v4")])
        self.assertEqual(client.reads, ["karel-v4", "karel-v4"])
        self.assertEqual({k: v for k, v in client.agents.items() if k != "karel-v4"}, before)
        self.assertEqual([c.args[0] for c in specs.call_args_list], [["v4"], ["v4"]])
