import unittest

from miq_demo.identities import ensure_users
from tests.fake_tenant import FakeTenant

DOMAIN = "MngEnvMCAP372348.onmicrosoft.com"


class MemorySecrets(dict):
    """Stand-in for the gitignored .env.users store."""


class EnsureUsersTest(unittest.TestCase):
    def test_creates_four_czech_member_users_with_their_licenses(self):
        tenant, secrets = FakeTenant(), MemorySecrets()
        ensure_users(tenant, DOMAIN, secrets)
        self.assertEqual(sorted(u["userPrincipalName"] for u in tenant.users.values()), [
            "jana.kralova@" + DOMAIN.lower(), "lukas.novak@" + DOMAIN.lower(),
            "martina.horakova@" + DOMAIN.lower(), "pavel.dvorak@" + DOMAIN.lower()])
        for u in tenant.users.values():
            self.assertEqual((u["usageLocation"], u["userType"], u["accountEnabled"]), ("CZ", "Member", True))
        self.assertEqual(sorted(tenant.user("jana.kralova")["licenses"]), [
            "Microsoft_365_Copilot", "Microsoft_365_E5_(no_Teams)", "Microsoft_Teams_Enterprise_New"])
        for alias in ("lukas.novak", "martina.horakova", "pavel.dvorak"):
            self.assertEqual(sorted(tenant.user(alias)["licenses"]),
                             ["Microsoft_365_E5_(no_Teams)", "Microsoft_Teams_Enterprise_New"])
        self.assertEqual(tenant.user("jana.kralova")["displayName"], "Jana Králová")

    def test_passwords_are_generated_and_kept_only_in_the_secret_store(self):
        tenant, secrets = FakeTenant(), MemorySecrets()
        result = ensure_users(tenant, DOMAIN, secrets)
        self.assertEqual(sorted(secrets), ["MIQ_JANA_PASSWORD", "MIQ_LUKAS_PASSWORD",
                                           "MIQ_MARTINA_PASSWORD", "MIQ_PAVEL_PASSWORD"])
        jana = tenant.user("jana.kralova")
        self.assertEqual(jana["passwordProfile"]["password"], secrets["MIQ_JANA_PASSWORD"])
        self.assertFalse(jana["passwordProfile"]["forceChangePasswordNextSignIn"])
        self.assertGreaterEqual(len(secrets["MIQ_JANA_PASSWORD"]), 16)
        self.assertNotIn(secrets["MIQ_JANA_PASSWORD"], repr(result))

    def test_rerun_creates_and_assigns_nothing(self):
        tenant, secrets = FakeTenant(), MemorySecrets()
        ensure_users(tenant, DOMAIN, secrets)
        before, passwords = len(tenant.writes), dict(secrets)
        result = ensure_users(tenant, DOMAIN, secrets)
        self.assertEqual(tenant.writes[before:], [])
        self.assertEqual(len(tenant.users), 4)
        self.assertEqual(dict(secrets), passwords)
        self.assertTrue(all(r["status"] == "exists" for r in result))

    def test_existing_user_without_a_local_password_gets_a_fresh_one(self):
        tenant, secrets = FakeTenant(), MemorySecrets()
        ensure_users(tenant, DOMAIN, secrets)
        del secrets["MIQ_PAVEL_PASSWORD"]
        before = len(tenant.writes)
        ensure_users(tenant, DOMAIN, secrets)
        pavel = tenant.user("pavel.dvorak")
        self.assertEqual(tenant.writes[before:], [("PATCH", "https://graph.microsoft.com/v1.0/users/" + pavel["id"])])
        self.assertEqual(pavel["passwordProfile"]["password"], secrets["MIQ_PAVEL_PASSWORD"])
        self.assertEqual(len(tenant.users), 4)

    def test_missing_license_is_added_without_touching_existing_ones(self):
        tenant, secrets = FakeTenant(), MemorySecrets()
        ensure_users(tenant, DOMAIN, secrets)
        tenant.user("jana.kralova")["licenses"].remove("Microsoft_365_Copilot")
        ensure_users(tenant, DOMAIN, secrets)
        self.assertEqual(tenant.user("jana.kralova")["licenses"].count("Microsoft_365_Copilot"), 1)
        self.assertEqual(len(tenant.user("jana.kralova")["licenses"]), 3)


if __name__ == "__main__":
    unittest.main()
