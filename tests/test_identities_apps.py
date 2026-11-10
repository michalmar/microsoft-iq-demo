import unittest

from miq_demo.identities import KB_READER, SEEDER, ensure_app
from tests.fake_tenant import GRAPH_APP, FakeTenant

SEEDER_ROLES = ["Calendars.ReadWrite", "Group.ReadWrite.All", "Mail.ReadWrite", "MailboxSettings.ReadWrite",
                "Sites.ReadWrite.All", "User.ReadWrite.All"]


def consented_roles(tenant, name):
    sp = tenant.sp_for(tenant.app(name)["appId"])
    graph = tenant.sp_for(GRAPH_APP)
    by_id = {r["id"]: r["value"] for r in graph["appRoles"]}
    return sorted(by_id[a["appRoleId"]] for a in tenant.role_assignments
                  if a["principalId"] == sp["id"] and a["resourceId"] == graph["id"])


def delegated_grants(tenant, name):
    sp = tenant.sp_for(tenant.app(name)["appId"])
    return [g for g in tenant.grants.values() if g["clientId"] == sp["id"]]


class EnsureAppTest(unittest.TestCase):
    def test_seeder_gets_exact_permissions_with_admin_consent(self):
        tenant = FakeTenant()
        ensure_app(tenant, SEEDER, {})
        app = tenant.app("miq-demo-seeder")
        graph_access = [r for r in app["requiredResourceAccess"] if r["resourceAppId"] == GRAPH_APP]
        self.assertEqual(len(app["requiredResourceAccess"]), 1)
        self.assertEqual(sorted(a["id"] for a in graph_access[0]["resourceAccess"] if a["type"] == "Role"),
                         sorted(f"role-{r}" for r in SEEDER_ROLES))
        self.assertEqual(sorted(a["id"] for a in graph_access[0]["resourceAccess"] if a["type"] == "Scope"),
                         ["scope-Chat.ReadWrite", "scope-ChatMessage.Send"])
        self.assertTrue(app["isFallbackPublicClient"])
        self.assertEqual(app["signInAudience"], "AzureADMyOrg")
        self.assertEqual(consented_roles(tenant, "miq-demo-seeder"), SEEDER_ROLES)
        grants = delegated_grants(tenant, "miq-demo-seeder")
        self.assertEqual([(g["consentType"], g["scope"]) for g in grants],
                         [("AllPrincipals", "Chat.ReadWrite ChatMessage.Send")])

    def test_kb_reader_is_read_only_and_confidential(self):
        tenant = FakeTenant()
        ensure_app(tenant, KB_READER, {})
        self.assertEqual(consented_roles(tenant, "miq-demo-kb-reader"), ["Files.Read.All", "Sites.Read.All"])
        self.assertEqual(delegated_grants(tenant, "miq-demo-kb-reader"), [])
        self.assertFalse(tenant.app("miq-demo-kb-reader")["isFallbackPublicClient"])

    def test_client_secret_is_kept_only_in_the_secret_store(self):
        tenant, secrets = FakeTenant(), {}
        result = ensure_app(tenant, SEEDER, secrets)
        cred = tenant.app("miq-demo-seeder")["passwordCredentials"]
        self.assertEqual(len(cred), 1)
        self.assertEqual(secrets["MIQ_SEEDER_CLIENT_SECRET"], f"s3cr3t-{cred[0]['keyId']}")
        self.assertEqual(result["appId"], tenant.app("miq-demo-seeder")["appId"])
        self.assertNotIn("s3cr3t", repr(result))

    def test_rerun_writes_nothing_and_duplicates_nothing(self):
        tenant, secrets = FakeTenant(), {}
        ensure_app(tenant, SEEDER, secrets)
        ensure_app(tenant, KB_READER, secrets)
        before, kept = len(tenant.writes), dict(secrets)
        ensure_app(tenant, SEEDER, secrets)
        ensure_app(tenant, KB_READER, secrets)
        self.assertEqual(tenant.writes[before:], [])
        self.assertEqual(secrets, kept)
        self.assertEqual(sorted(a["displayName"] for a in tenant.apps.values()),
                         ["miq-demo-kb-reader", "miq-demo-seeder"])

    def test_lost_local_secret_is_rotated_without_leaving_the_old_one(self):
        tenant, secrets = FakeTenant(), {}
        ensure_app(tenant, SEEDER, secrets)
        old = secrets.pop("MIQ_SEEDER_CLIENT_SECRET")
        ensure_app(tenant, SEEDER, secrets)
        cred = tenant.app("miq-demo-seeder")["passwordCredentials"]
        self.assertEqual(len(cred), 1)
        self.assertNotEqual(secrets["MIQ_SEEDER_CLIENT_SECRET"], old)

    def test_drifted_permissions_are_restored(self):
        tenant = FakeTenant()
        ensure_app(tenant, KB_READER, {})
        tenant.app("miq-demo-kb-reader")["requiredResourceAccess"] = []
        ensure_app(tenant, KB_READER, {"MIQ_KB_READER_CLIENT_SECRET": "x",
                                       "MIQ_KB_READER_CLIENT_SECRET_ID":
                                           tenant.app("miq-demo-kb-reader")["passwordCredentials"][0]["keyId"]})
        self.assertEqual(len(tenant.app("miq-demo-kb-reader")["requiredResourceAccess"][0]["resourceAccess"]), 2)


if __name__ == "__main__":
    unittest.main()
