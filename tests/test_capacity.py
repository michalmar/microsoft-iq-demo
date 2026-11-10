import json
import unittest

from miq_demo.capacity import control
from miq_demo.config import ConfigError, load_settings

ARM = ("https://management.azure.com/subscriptions/7bc68c68-f434-49ad-ab3e-b883ec39da86"
       "/resourceGroups/rg-microsoft-iq-demo/providers/Microsoft.Fabric/capacities/fcmiq")
ACCOUNT = {"tenantId": "a7b1484c-f66a-496a-b1cf-35631a50396c", "id": "7bc68c68-f434-49ad-ab3e-b883ec39da86",
           "user": {"name": "admin@MngEnvMCAP372348.onmicrosoft.com"}}


class FakeAz:
    """Fake of the az CLI process boundary; tracks capacity state like ARM does."""

    def __init__(self, state="Active", sku="F2", account=ACCOUNT):
        self.state, self.sku, self.account, self.writes = state, sku, account, []

    def __call__(self, argv):
        if argv[:3] == ["az", "account", "show"]:
            return json.dumps(self.account)
        assert argv[:2] == ["az", "rest"], argv
        method = argv[argv.index("--method") + 1]
        url = argv[argv.index("--url") + 1]
        assert url.startswith(ARM), url
        if method == "get":
            return json.dumps({"sku": {"name": self.sku}, "properties": {"state": self.state}})
        self.writes.append((method, url[len(ARM):].split("?")[0]))
        if url.startswith(ARM + "/suspend"):
            self.state = "Paused"
        elif url.startswith(ARM + "/resume"):
            self.state = "Active"
        elif method == "patch":
            self.sku = json.loads(argv[argv.index("--body") + 1])["sku"]["name"]
        return ""


SETTINGS = load_settings({"FABRIC_CAPACITY_NAME": "fcmiq"})


class CapacityControlTest(unittest.TestCase):
    def test_suspend_pauses_an_active_capacity(self):
        az = FakeAz()
        self.assertEqual(control("suspend", SETTINGS, az)["state"], "Paused")
        self.assertEqual(az.writes, [("post", "/suspend")])

    def test_suspend_is_a_no_op_when_already_paused(self):
        az = FakeAz(state="Paused")
        control("suspend", SETTINGS, az)
        self.assertEqual(az.writes, [])

    def test_resume_activates_a_paused_capacity(self):
        az = FakeAz(state="Paused")
        self.assertEqual(control("resume", SETTINGS, az)["state"], "Active")
        self.assertEqual(az.writes, [("post", "/resume")])

    def test_scale_to_f8_for_demo_day(self):
        az = FakeAz()
        self.assertEqual(control("scale", SETTINGS, az, sku="F8")["sku"], "F8")

    def test_scale_outside_f2_f4_f8_is_refused_without_writing(self):
        az = FakeAz()
        with self.assertRaisesRegex(ConfigError, "F16"):
            control("scale", SETTINGS, az, sku="F16")
        self.assertEqual(az.writes, [])

    def test_wrong_signed_in_tenant_refuses_before_any_call(self):
        az = FakeAz(account=dict(ACCOUNT, tenantId="72f988bf-86f1-41af-91ab-2d7cd011db47"))
        with self.assertRaisesRegex(ConfigError, "tenant"):
            control("resume", SETTINGS, az)
        self.assertEqual(az.writes, [])

    def test_missing_capacity_name_is_explained(self):
        with self.assertRaisesRegex(ConfigError, "FABRIC_CAPACITY_NAME"):
            control("status", load_settings({}), FakeAz())


if __name__ == "__main__":
    unittest.main()
