import unittest

from miq_demo.identities import ensure_users, wait_until_provisioned
from tests.fake_tenant import FakeTenant
from tests.test_identities_users import DOMAIN


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def time(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class ProvisioningTest(unittest.TestCase):
    def test_waits_until_every_mailbox_and_teams_account_is_provisioned(self):
        tenant, clock = FakeTenant(provisioning_polls=3), FakeClock()
        users = ensure_users(tenant, DOMAIN, {})
        result = wait_until_provisioned(tenant, users, timeout=3600, poll=30, clock=clock)
        self.assertTrue(all(r["mailbox"] and r["teams"] for r in result), result)
        self.assertGreaterEqual(clock.now, 90)

    def test_reports_unprovisioned_users_after_the_timeout(self):
        tenant, clock = FakeTenant(provisioning_polls=10_000), FakeClock()
        users = ensure_users(tenant, DOMAIN, {})
        result = wait_until_provisioned(tenant, users, timeout=300, poll=60, clock=clock)
        self.assertEqual([r["mailbox"] for r in result], [False] * 4)
        self.assertEqual([r["teams"] for r in result], [False] * 4)
        self.assertLessEqual(clock.now, 360)

    def test_already_provisioned_users_need_no_waiting(self):
        tenant, clock = FakeTenant(), FakeClock()
        users = ensure_users(tenant, DOMAIN, {})
        wait_until_provisioned(tenant, users, timeout=600, poll=30, clock=clock)
        self.assertEqual(clock.now, 0)


if __name__ == "__main__":
    unittest.main()
