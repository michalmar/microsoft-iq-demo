import unittest

from miq_demo.identities import ensure_jana_roles
from tests.fake_tenant import FakeTenant

RG = "/subscriptions/7bc68c68-f434-49ad-ab3e-b883ec39da86/resourceGroups/rg-microsoft-iq-demo"
PROJECT = RG + "/providers/Microsoft.CognitiveServices/accounts/ais-miq/projects/miq-demo"
CAPACITY = RG + "/providers/Microsoft.Fabric/capacities/fabmiq"
AZURE_AI_USER = "53ca6127-db72-4b80-b1b0-d745d6d5456d"
READER = "acdd72a7-3385-48ef-bd42-f606fba81ae7"
JANA = ("11111111-2222-3333-4444-555555555555", "jana.kralova@mngenvmcap372348.onmicrosoft.com")


def assignments(tenant):
    return sorted((path.split("/providers/Microsoft.Authorization/")[0], v["properties"]["roleDefinitionId"]
                   .rsplit("/", 1)[1], v["properties"]["principalId"])
                  for path, v in tenant.arm.items() if "/roleAssignments/" in path)


class JanaRolesTest(unittest.TestCase):
    def run_roles(self, tenant):
        return ensure_jana_roles(tenant, *JANA, account="ais-miq", project="miq-demo", capacity="fabmiq")

    def test_jana_gets_ai_user_on_project_reader_on_rg_and_capacity_admin(self):
        tenant = FakeTenant()
        self.run_roles(tenant)
        self.assertEqual(assignments(tenant), sorted([(PROJECT, AZURE_AI_USER, JANA[0]), (RG, READER, JANA[0])]))
        members = tenant.arm[CAPACITY]["properties"]["administration"]["members"]
        self.assertEqual(members, ["admin@MngEnvMCAP372348.onmicrosoft.com", JANA[1]])

    def test_rerun_writes_nothing(self):
        tenant = FakeTenant()
        self.run_roles(tenant)
        before = len(tenant.writes)
        result = self.run_roles(tenant)
        self.assertEqual(tenant.writes[before:], [])
        self.assertTrue(all(r["status"] == "exists" for r in result), result)

    def test_role_writes_stay_inside_the_demo_resource_group(self):
        tenant = FakeTenant()
        self.run_roles(tenant)
        for method, url in tenant.writes:
            self.assertIn(RG + "/", url)


if __name__ == "__main__":
    unittest.main()
