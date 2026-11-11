import unittest
from datetime import date

from miq_demo.config import ConfigError, load_settings
from miq_demo.fabric_data import TABLES
from miq_demo.fabric_provision import LAKEHOUSE_NAME, WORKSPACE_NAME, provision
from miq_demo.scenario import load_scenario

CAP = {"id": "cap-1", "displayName": "fcmiq", "state": "Active",
       "azureResourceId": "/subscriptions/x/resourceGroups/rg-microsoft-iq-demo/providers/Microsoft.Fabric/capacities/fcmiq"}
ADMIN = "admin@MngEnvMCAP372348.onmicrosoft.com"


class FakeFabric:
    """In-memory Fabric: workspaces, role assignments, one lakehouse, Delta tables from loads."""

    def __init__(self, cap=CAP):
        self.caps, self.workspaces, self.roles, self.lakehouses, self.tables, self.calls = [cap], [], {}, [], set(), []

    def list(self, path, key="value"):
        if path == "/capacities":
            return self.caps
        if path == "/workspaces":
            return self.workspaces
        if path.endswith("/roleAssignments"):
            return self.roles.get(path.split("/")[2], [])
        if path.endswith("/lakehouses"):
            return self.lakehouses
        if path.endswith("/tables"):
            return [{"name": t} for t in sorted(self.tables)]
        raise AssertionError(path)

    def get(self, path):
        return {**self.lakehouses[0], "properties": {"sqlEndpointProperties": {
            "connectionString": "x.datawarehouse.fabric.microsoft.com", "provisioningStatus": "Success"}}}

    def post(self, path, body=None):
        self.calls.append(path)
        if path == "/workspaces":
            ws = {"id": "ws-1", "displayName": body["displayName"], "capacityId": body["capacityId"]}
            self.workspaces.append(ws)
            self.roles["ws-1"] = [{"principal": {"id": "adm", "type": "User",
                                                 "userDetails": {"userPrincipalName": ADMIN}}, "role": "Admin"}]
            return ws
        if path.endswith("/roleAssignments"):
            self.roles["ws-1"].append({"principal": body["principal"], "role": body["role"]})
            return {}
        if path.endswith("/lakehouses"):
            self.lakehouses.append({"id": "lh-1", "displayName": body["displayName"]})
            return self.lakehouses[0]
        if path.endswith("/load"):
            self.tables.add(path.split("/")[-2])
            return {}
        raise AssertionError(path)


SETTINGS = load_settings({"FABRIC_CAPACITY_NAME": "fcmiq"})
S = load_scenario(date(2026, 11, 26))


def run(fab, jana="", sql=lambda *a: [["6", "21620000"]], uploads=None):
    up = uploads if uploads is not None else []
    return provision(fab, SETTINGS, S, lambda ws, lh, path, data: up.append(path), sql, ADMIN, jana)


class ProvisionTest(unittest.TestCase):
    def test_first_run_builds_workspace_on_capacity_with_seven_tables_and_checks_sql(self):
        fab, uploads = FakeFabric(), []
        r = run(fab, jana="jana-oid", uploads=uploads)
        self.assertEqual(fab.workspaces[0]["capacityId"], "cap-1")
        self.assertEqual(fab.workspaces[0]["displayName"], WORKSPACE_NAME)
        self.assertEqual(fab.lakehouses[0]["displayName"], LAKEHOUSE_NAME)
        self.assertEqual(fab.tables, set(TABLES))
        self.assertEqual(len(uploads), 7)
        self.assertEqual(r.steps["access-jana"], "added (Member)")
        self.assertEqual(r.steps["access-admin"], "verified (Admin)")
        self.assertTrue(r.sql_result["matches"])
        self.assertEqual(r.pending, [])

    def test_second_run_creates_nothing_new(self):
        fab = FakeFabric()
        run(fab, jana="jana-oid")
        before = (list(fab.workspaces), {k: list(v) for k, v in fab.roles.items()}, list(fab.lakehouses), set(fab.tables))
        r = run(fab, jana="jana-oid")
        after = (list(fab.workspaces), {k: list(v) for k, v in fab.roles.items()}, list(fab.lakehouses), set(fab.tables))
        self.assertEqual(before, after)
        self.assertEqual((r.steps["workspace"], r.steps["lakehouse"]), ("reused", "reused"))
        self.assertEqual(r.steps["access-jana"], "reused (Member)")

    def test_missing_jana_identity_is_reported_pending_not_guessed(self):
        fab = FakeFabric()
        r = run(fab)
        self.assertEqual(r.steps["access-jana"], "pending")
        self.assertTrue(any("JANA_OBJECT_ID" in p for p in r.pending))
        self.assertEqual(len(fab.roles["ws-1"]), 1)

    def test_sql_mismatch_is_not_reported_as_success(self):
        r = run(FakeFabric(), jana="j", sql=lambda *a: [["6", "21000000"]])
        self.assertFalse(r.sql_result["matches"])
        self.assertTrue(r.pending)

    def test_paused_capacity_is_refused_before_any_write(self):
        fab = FakeFabric({**CAP, "state": "Paused"})
        with self.assertRaises(ConfigError):
            run(fab)
        self.assertEqual(fab.calls, [])

    def test_capacity_in_other_resource_group_is_not_used(self):
        other = {**CAP, "azureResourceId": CAP["azureResourceId"].replace("rg-microsoft-iq-demo", "rg-other")}
        with self.assertRaises(ConfigError):
            run(FakeFabric(other))


if __name__ == "__main__":
    unittest.main()
