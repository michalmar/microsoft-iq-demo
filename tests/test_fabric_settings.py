import unittest

from miq_demo.fabric_client import FabricError
from miq_demo.fabric_settings import REQUIRED, apply_settings, data_agent_evidence, render_checklist


class FakeAdmin:
    """Fake Fabric admin tenant-settings API."""

    def __init__(self, settings, refuse=()):
        self.settings = {s["settingName"]: dict(s) for s in settings}
        self.refuse, self.updates = set(refuse), []

    def get(self, path):
        assert path == "/admin/tenantsettings"
        return {"tenantSettings": list(self.settings.values())}

    def post(self, path, body=None):
        name = path.split("/")[3]
        self.updates.append((name, body))
        if name in self.refuse:
            raise FabricError(403, "POST", path, '{"errorCode":"Forbidden"}')
        self.settings[name]["enabled"] = body["enabled"]
        return {}


def tenant(**enabled):
    return [{"settingName": n, "title": n, "enabled": e, "canSpecifySecurityGroups": True} for n, e in enabled.items()]


ALL_OFF = dict(EnableAOAI=False, OntologyPreview=False, AllowSendAOAIDataToOtherRegions=False,
               PowerBIMCP=False, AISkillArtifactTenantSwitch=False)


def by_key(results):
    return {r["key"]: r for r in results}


class SettingsTest(unittest.TestCase):
    def test_five_required_settings_are_declared(self):
        self.assertEqual([r.key for r in REQUIRED], ["copilot", "data_agent", "ontology", "cross_geo", "mcp_api"])

    def test_disabled_settings_are_enabled_and_verified(self):
        api = FakeAdmin(tenant(**ALL_OFF))
        res = by_key(apply_settings(api))
        self.assertTrue(all(r["status"] == "enabled_by_script" for r in res.values()), res)
        self.assertEqual({n for n, _ in api.updates}, set(ALL_OFF))
        self.assertTrue(all(s["enabled"] for s in api.settings.values()))

    def test_already_enabled_is_a_no_op(self):
        api = FakeAdmin(tenant(**{**ALL_OFF, "EnableAOAI": True}))
        res = by_key(apply_settings(api))
        self.assertEqual(res["copilot"]["status"], "enabled")
        self.assertNotIn("EnableAOAI", {n for n, _ in api.updates})
        again = by_key(apply_settings(api))
        self.assertEqual({r["status"] for r in again.values()}, {"enabled"})

    def test_setting_missing_from_api_is_a_manual_step_with_reason(self):
        t = tenant(**{k: v for k, v in ALL_OFF.items() if k != "AISkillArtifactTenantSwitch"})
        res = by_key(apply_settings(FakeAdmin(t)))
        self.assertEqual(res["data_agent"]["status"], "manual")
        self.assertIn("not exposed", res["data_agent"]["reason"])

    def test_refused_update_is_manual_with_http_reason_and_never_reported_enabled(self):
        api = FakeAdmin(tenant(**ALL_OFF), refuse={"OntologyPreview"})
        res = by_key(apply_settings(api))
        self.assertEqual(res["ontology"]["status"], "manual")
        self.assertIn("403", res["ontology"]["reason"])

    def test_check_only_never_writes(self):
        api = FakeAdmin(tenant(**ALL_OFF))
        res = apply_settings(api, write=False)
        self.assertEqual(api.updates, [])
        self.assertTrue(all(r["status"] == "disabled" for r in res if r["key"] != "data_agent" or True))

    def test_checklist_lists_only_manual_items(self):
        res = apply_settings(FakeAdmin(tenant(**{k: v for k, v in ALL_OFF.items() if k != "AISkillArtifactTenantSwitch"})))
        text = render_checklist(res)
        self.assertIn("M3", text)
        self.assertIn("AISkillArtifactTenantSwitch", text)
        self.assertNotIn("PowerBIMCP", text.split("## Resolved")[0])

    def test_unexposed_toggle_with_working_data_agent_is_unreadable_not_enabled_and_not_manual(self):
        t = tenant(**{k: v for k, v in ALL_OFF.items() if k != "AISkillArtifactTenantSwitch"})
        api = FakeAdmin(t)
        res = by_key(apply_settings(api, evidence={"data_agent": "data agent da_x (id 1) exists in ws"}))
        da = res["data_agent"]
        self.assertEqual(da["status"], "unreadable_functional")
        self.assertIn("da_x", da["reason"])
        self.assertNotIn("AISkillArtifactTenantSwitch", {n for n, _ in api.updates})
        text = render_checklist(list(res.values()))
        self.assertNotIn("AISkillArtifactTenantSwitch", text.split("## Resolved")[0])
        self.assertNotIn("Data agent: enabled", text)
        self.assertIn("Data agent: unreadable_functional", text)
        self.assertNotIn("every required setting is enabled", text)

    def test_evidence_does_not_override_a_readable_disabled_setting(self):
        res = by_key(apply_settings(FakeAdmin(tenant(**ALL_OFF)), write=False,
                                    evidence={"data_agent": "da exists"}))
        self.assertEqual(res["data_agent"]["status"], "disabled")


class FakeItems:
    def __init__(self, items):
        self.items = items

    def list(self, path):
        return self.items.get(path, [])


class DataAgentEvidenceTest(unittest.TestCase):
    def test_existing_data_agent_in_demo_workspace_is_evidence(self):
        from miq_demo.fabric_iq import AGENT_NAME, WORKSPACE_NAME
        api = FakeItems({"/workspaces": [{"id": "w1", "displayName": WORKSPACE_NAME}],
                         "/workspaces/w1/dataAgents": [{"id": "a1", "displayName": AGENT_NAME}]})
        ev = data_agent_evidence(api)
        self.assertIn("a1", ev)
        self.assertIn(AGENT_NAME, ev)

    def test_no_workspace_or_agent_gives_no_evidence(self):
        from miq_demo.fabric_iq import WORKSPACE_NAME
        self.assertIsNone(data_agent_evidence(FakeItems({})))
        self.assertIsNone(data_agent_evidence(FakeItems({"/workspaces": [{"id": "w1", "displayName": WORKSPACE_NAME}]})))


if __name__ == "__main__":
    unittest.main()
