"""Infra contract: the compiled Bicep can only target the demo RG and deploys the agreed resources."""
import json
import os
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = ROOT / "infra" / "main.bicep"


def _compile():
    env = dict(os.environ, AZURE_CONFIG_DIR=os.environ.get("AZURE_CONFIG_DIR", str(Path.home() / ".azure-365")))
    if shutil.which("bicep"):
        cmd = ["bicep", "build", str(MAIN), "--stdout"]
    else:
        cmd = ["az", "bicep", "build", "--file", str(MAIN), "--stdout"]
    return json.loads(subprocess.run(cmd, check=True, capture_output=True, text=True, env=env).stdout)


def _resources(template):
    res = template.get("resources", [])
    for r in res.values() if isinstance(res, dict) else res:
        yield r
        inner = r.get("properties", {}).get("template")
        if inner:
            yield from _resources(inner)


def _of_type(template, rtype):
    return [r for r in _resources(template) if r["type"].lower() == rtype.lower()]


@unittest.skipUnless(shutil.which("bicep") or shutil.which("az"), "bicep or az CLI required")
class InfraTemplateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = _compile()

    def test_subscription_scope_pinned_to_demo_rg_and_region(self):
        self.assertIn("subscriptionDeploymentTemplate", self.t["$schema"])
        p = self.t["parameters"]
        self.assertEqual(p["resourceGroupName"]["allowedValues"], ["rg-microsoft-iq-demo"])
        self.assertEqual(p["location"]["allowedValues"], ["swedencentral"])
        rgs = _of_type(self.t, "Microsoft.Resources/resourceGroups")
        self.assertEqual(len(rgs), 1)

    def test_chat_model_is_configurable_between_primary_and_fallback(self):
        p = self.t["parameters"]
        self.assertEqual(p["chatModelName"]["defaultValue"], "gpt-5.5")
        self.assertEqual(sorted(p["chatModelName"]["allowedValues"]), ["gpt-5.4-mini", "gpt-5.5", "gpt-6.1-sol"])

    def test_chat_model_versions_are_pinned_per_model(self):
        text = json.dumps(self.t)
        for model, version in (("gpt-6.1-sol", "2026-09-29"), ("gpt-5.5", "2026-04-24"), ("gpt-5.4-mini", "2026-03-17")):
            self.assertIn(f'"{model}": "{version}"', text)

    def test_both_chat_models_stay_deployed_whichever_is_selected(self):
        # gpt-5.5 (default) and gpt-6.1-sol (opt-in) both exist live at 500; selecting either must keep the other
        # at its own capacity, so an infra stage never drops or resizes the one not selected.
        self.assertEqual(self.t["parameters"]["retainedChatModelCapacity"]["defaultValue"], 500)
        self.assertNotIn("rollbackChatModelCapacity", self.t["parameters"])
        deps = _of_type(self.t, "Microsoft.CognitiveServices/accounts/deployments")
        for model in ("gpt-5.5", "gpt-6.1-sol"):
            kept = [d for d in deps if json.dumps(d.get("name")).count(f"'{model}'") or f'/{model}' in json.dumps(d.get("name"))]
            kept = [d for d in kept if "condition" in d]
            self.assertEqual(len(kept), 1, (model, [d["name"] for d in deps]))
            self.assertIn(f"'{model}'", kept[0]["condition"])
            self.assertIn("retainedChatModelCapacity", json.dumps(kept[0]["sku"]))
            self.assertIn(f"chatModelVersions')['{model}']", json.dumps(kept[0]["properties"]))

    def test_model_deployments_cover_chat_fallback_kb_and_embedding(self):
        text = json.dumps(self.t)
        for model in ("gpt-5.4-mini", "gpt-4.1", "text-embedding-3-large"):
            self.assertIn(f'"{model}"', text)
        deps = _of_type(self.t, "Microsoft.CognitiveServices/accounts/deployments")
        self.assertGreaterEqual(len(deps), 4)
        for d in deps:
            self.assertEqual(d["sku"]["name"], "GlobalStandard")

    def test_chat_deployment_has_its_own_capacity_for_web_grounded_turns(self):
        # karel-v3's fast web-search turns exceeded 50k TPM (approved 200k); karel-v4's Work IQ run then hit the
        # 200k limit, and the user approved 500k for the chat deployment only.
        p = self.t["parameters"]
        self.assertEqual(p["chatModelCapacity"]["defaultValue"], 500)
        self.assertEqual(p["modelCapacity"]["defaultValue"], 50)
        caps = {d["name"]: d["sku"]["capacity"] for d in _of_type(self.t, "Microsoft.CognitiveServices/accounts/deployments")}
        chat = [n for n in caps if "chatModelName" in n]
        self.assertEqual(len(chat), 1, caps)
        self.assertIn("chatModelCapacity", caps[chat[0]])
        self.assertTrue(all("chatModelCapacity" not in c.replace("retainedChatModelCapacity", "")
                            for n, c in caps.items() if n not in chat), caps)

    def test_foundry_account_project_and_trace_connection(self):
        acct = _of_type(self.t, "Microsoft.CognitiveServices/accounts")[0]
        self.assertEqual(acct["kind"], "AIServices")
        self.assertTrue(acct["properties"]["allowProjectManagement"])
        self.assertEqual(acct["properties"]["disableLocalAuth"], True)
        self.assertEqual(len(_of_type(self.t, "Microsoft.CognitiveServices/accounts/projects")), 1)
        conns = _of_type(self.t, "Microsoft.CognitiveServices/accounts/projects/connections")
        self.assertIn("AppInsights", [c["properties"]["category"] for c in conns])

    def test_search_supports_agentic_retrieval_tier(self):
        p = self.t["parameters"]["searchSku"]
        self.assertNotIn("free", p["allowedValues"])
        self.assertEqual(p["defaultValue"], "basic")
        self.assertEqual(len(_of_type(self.t, "Microsoft.Search/searchServices")), 1)

    def test_fabric_capacity_f2_with_admin_members(self):
        caps = _of_type(self.t, "Microsoft.Fabric/capacities")
        self.assertEqual(len(caps), 1)
        self.assertEqual(self.t["parameters"]["fabricSku"]["defaultValue"], "F2")
        self.assertIn("administration", caps[0]["properties"])

    def test_admin_and_jana_are_capacity_admins_and_unset_entries_are_dropped(self):
        params = json.loads((ROOT / "infra" / "main.parameters.json").read_text())["parameters"]
        self.assertEqual(params["fabricAdmins"]["value"], ["${MIQ_FABRIC_ADMIN}", "${MIQ_JANA_UPN}"])
        members = _of_type(self.t, "Microsoft.Fabric/capacities")[0]["properties"]["administration"]["members"]
        self.assertIn("filter(", members)

    def test_monitoring_and_storage_exist_without_shared_keys(self):
        self.assertEqual(len(_of_type(self.t, "Microsoft.OperationalInsights/workspaces")), 1)
        self.assertEqual(len(_of_type(self.t, "Microsoft.Insights/components")), 1)
        st = _of_type(self.t, "Microsoft.Storage/storageAccounts")
        self.assertEqual(len(st), 1)
        self.assertFalse(st[0]["properties"]["allowSharedKeyAccess"])
        self.assertFalse(st[0]["properties"]["allowBlobPublicAccess"])

    def test_no_role_assignment_at_subscription_scope(self):
        top = self.t["resources"]
        top = top.values() if isinstance(top, dict) else top
        self.assertFalse([r for r in top if r["type"].lower() == "microsoft.authorization/roleassignments"])

    def test_outputs_feed_the_operational_stages(self):
        for key in ("AZURE_AI_PROJECT_ENDPOINT", "FABRIC_CAPACITY_NAME", "AZURE_RESOURCE_GROUP",
                    "CHAT_MODEL_DEPLOYMENT", "KB_MODEL_DEPLOYMENT", "EMBEDDING_MODEL_DEPLOYMENT",
                    "AZURE_AI_SEARCH_ENDPOINT"):
            self.assertIn(key, self.t["outputs"])


class AzdProjectTest(unittest.TestCase):
    def test_preprovision_hook_guards_tenant_and_subscription(self):
        text = (ROOT / "azure.yaml").read_text(encoding="utf-8")
        self.assertIn("preprovision", text)
        self.assertIn("miq_demo.preflight", text)

    def test_parameters_never_hardcode_other_subscriptions(self):
        params = json.loads((ROOT / "infra" / "main.parameters.json").read_text(encoding="utf-8"))["parameters"]
        self.assertEqual(params["resourceGroupName"]["value"], "rg-microsoft-iq-demo")
        self.assertEqual(params["chatModelName"]["value"], "${MIQ_CHAT_MODEL=gpt-5.5}")


if __name__ == "__main__":
    unittest.main()
