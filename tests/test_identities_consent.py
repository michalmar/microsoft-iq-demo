import unittest

from miq_demo.identities import attempt_tenant_consent, check_tenant_consent
from tests.fake_tenant import FOUNDRY_APP, POWERBI_APP, WORKIQ_APP, FakeTenant


def foundry_grants(tenant):
    foundry = tenant.sp_for(FOUNDRY_APP)["id"]
    names = {s["id"]: s["appId"] for s in tenant.sps.values()}
    return {names[g["resourceId"]]: g["scope"] for g in tenant.grants.values()
            if g["clientId"] == foundry and g["consentType"] == "AllPrincipals"}


class TenantConsentTest(unittest.TestCase):
    def test_read_only_consent_check_accepts_janas_grants_but_not_another_users(self):
        tenant = FakeTenant()
        attempt_tenant_consent(tenant)
        for grant in tenant.grants.values():
            grant.update(consentType="Principal", principalId="jana")
        before = len(tenant.writes)
        self.assertFalse(check_tenant_consent(tenant, "jana")["m2Required"])
        self.assertTrue(check_tenant_consent(tenant, "someone-else")["m2Required"])
        self.assertEqual(len(tenant.writes), before)

    def test_provisions_work_iq_and_grants_foundry_tenant_wide_consent(self):
        tenant = FakeTenant()
        result = attempt_tenant_consent(tenant)
        self.assertEqual(foundry_grants(tenant), {WORKIQ_APP: "WorkIQAgent.Ask",
                                                  POWERBI_APP: "DataAgent.Execute.All DataAgent.Read.All"})
        self.assertEqual([(r["audience"], r["status"]) for r in result["audiences"]],
                         [("workiq", "granted"), ("fabric", "granted")])
        self.assertFalse(result["m2Required"])

    def test_rerun_is_a_no_op(self):
        tenant = FakeTenant()
        attempt_tenant_consent(tenant)
        before = len(tenant.writes)
        attempt_tenant_consent(tenant)
        self.assertEqual(tenant.writes[before:], [])
        self.assertEqual(len(tenant.grants), 2)

    def test_failure_is_recorded_and_states_that_m2_is_needed(self):
        tenant = FakeTenant(grant_forbidden=True)
        result = attempt_tenant_consent(tenant)
        self.assertEqual([r["status"] for r in result["audiences"]], ["failed", "failed"])
        self.assertTrue(result["m2Required"])
        self.assertIn("M2", result["message"])
        self.assertIn("Jana", result["message"])

    def test_missing_work_iq_service_principal_fails_only_that_audience(self):
        tenant = FakeTenant(workiq_creatable=False)
        result = attempt_tenant_consent(tenant)
        self.assertEqual([(r["audience"], r["status"]) for r in result["audiences"]],
                         [("workiq", "failed"), ("fabric", "granted")])
        self.assertIn("Authorization_RequestDenied", result["audiences"][0]["detail"])
        self.assertTrue(result["m2Required"])


if __name__ == "__main__":
    unittest.main()
