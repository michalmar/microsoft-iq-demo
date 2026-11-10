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
