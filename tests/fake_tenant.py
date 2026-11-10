"""In-memory fake of the Graph/ARM HTTP boundary used by the identities stage."""
from __future__ import annotations

import itertools
import re
import urllib.parse

from miq_demo.identities import ApiError

GRAPH_APP = "00000003-0000-0000-c000-000000000000"
WORKIQ_APP = "fdcc1f02-fc51-4226-8753-f668596af7f7"
POWERBI_APP = "00000009-0000-0000-c000-000000000000"
FOUNDRY_APP = "18a66f5f-dbdf-4c17-9dd7-1634712a9cbe"

SKUS = {
    "Microsoft_365_E5_(no_Teams)": "18a4bd3f-0b5b-4887-b04f-61dd0ee15f5e",
    "Microsoft_Teams_Enterprise_New": "7e31c0d9-9551-471d-836f-32ee72be4a01",
    "Microsoft_365_Copilot": "639dec6b-bb19-468b-871c-c5c441c4b0cb",
}
PLANS = {
    "Microsoft_365_E5_(no_Teams)": ["EXCHANGE_S_ENTERPRISE", "SHAREPOINTENTERPRISE"],
    "Microsoft_Teams_Enterprise_New": ["TEAMS1"],
    "Microsoft_365_Copilot": ["M365_COPILOT_APPS"],
}
GRAPH_ROLES = ["User.ReadWrite.All", "Mail.ReadWrite", "Calendars.ReadWrite", "MailboxSettings.ReadWrite",
               "Sites.ReadWrite.All", "Group.ReadWrite.All", "Sites.Read.All", "Files.Read.All"]
GRAPH_SCOPES = ["Chat.ReadWrite", "ChatMessage.Send", "User.Read"]


class FakeTenant:
    """Tracks directory objects like Graph does; every non-GET call is recorded in ``writes``."""

    def __init__(self, provisioning_polls: int = 0, workiq_creatable: bool = True,
                 grant_forbidden: bool = False):
        self.ids = (f"00000000-0000-0000-0000-{n:012d}" for n in itertools.count(1))
        self.users: dict[str, dict] = {}
        self.apps: dict[str, dict] = {}
        self.sps: dict[str, dict] = {}
        self.role_assignments: list[dict] = []
        self.grants: dict[str, dict] = {}
        self.arm: dict[str, dict] = {}
        self.writes: list[tuple[str, str]] = []
        self.provisioning_polls = provisioning_polls
        self.polls: dict[str, int] = {}
        self.workiq_creatable = workiq_creatable
        self.grant_forbidden = grant_forbidden
        self._sp(GRAPH_APP, "Microsoft Graph", roles=GRAPH_ROLES, scopes=GRAPH_SCOPES)
        self._sp(POWERBI_APP, "Power BI Service", scopes=["DataAgent.Execute.All", "DataAgent.Read.All",
                                                          "Item.Read.All"])
        self._sp(FOUNDRY_APP, "Azure Machine Learning Services")

    # -- helpers ---------------------------------------------------------
    def _sp(self, app_id, name, roles=(), scopes=()):
        sp = {"id": next(self.ids), "appId": app_id, "displayName": name,
              "appRoles": [{"id": f"role-{r}", "value": r} for r in roles],
              "oauth2PermissionScopes": [{"id": f"scope-{s}", "value": s} for s in scopes]}
        self.sps[sp["id"]] = sp
        return sp

    def user(self, alias):
        return next(u for u in self.users.values() if u["userPrincipalName"].startswith(alias + "@"))

    def app(self, name):
        return next(a for a in self.apps.values() if a["displayName"] == name)

    def sp_for(self, app_id):
        return next(s for s in self.sps.values() if s["appId"] == app_id)

    # -- the HTTP boundary -----------------------------------------------
    def __call__(self, method, url, body=None, token="graph"):
        url = urllib.parse.unquote(url)
        if method != "GET":
            self.writes.append((method, url.split("?")[0]))
        if url.startswith("https://management.azure.com"):
            return self._arm(method, url, body)
        assert url.startswith("https://graph.microsoft.com/v1.0/"), url
        path = url[len("https://graph.microsoft.com/v1.0"):]
        for pattern, handler in self.routes:
            m = re.fullmatch(pattern, path)
            if m and handler.__name__.startswith(method.lower() + "_"):
                return handler(self, body, token, *m.groups())
        raise AssertionError(f"unrouted {method} {path}")

    # users
    def get_user(self, body, token, key):
        for u in self.users.values():
            if key.lower() in (u["id"], u["userPrincipalName"].lower()):
                return dict(u, assignedLicenses=[{"skuId": SKUS[p]} for p in u["licenses"]])
        raise ApiError(404, "Request_ResourceNotFound", "no user")

    def post_users(self, body, token):
        u = dict(body, id=next(self.ids), licenses=[])
        u["userPrincipalName"] = u["userPrincipalName"].lower()
        self.users[u["id"]] = u
        return dict(u)

    def patch_user(self, body, token, key):
        self.get_user(body, token, key)
        self.users[key].update(body)
        return {}

    def get_skus(self, body, token):
        return {"value": [{"skuId": i, "skuPartNumber": p} for p, i in SKUS.items()]}

    def post_assign(self, body, token, uid):
        part = {i: p for p, i in SKUS.items()}
        for add in body["addLicenses"]:
            self.users[uid]["licenses"].append(part[add["skuId"]])
        return {}

    def get_license_details(self, body, token, uid):
        self.polls[uid] = self.polls.get(uid, 0) + 1
        status = "Success" if self.polls[uid] > self.provisioning_polls else "PendingProvisioning"
        return {"value": [{"skuPartNumber": p, "servicePlans": [
            {"servicePlanName": n, "provisioningStatus": status} for n in PLANS[p]]}
            for p in self.users[uid]["licenses"]]}

    def get_mailbox(self, body, token, uid):
        assert token == "app", "mailboxes must be checked with the seeder app token"
        if self.polls.get(uid, 0) <= self.provisioning_polls:
            raise ApiError(404, "MailboxNotEnabledForRESTAPI", "not yet")
        return {"timeZone": "UTC"}

    # applications
    def get_apps(self, body, token, name):
        return {"value": [dict(a) for a in self.apps.values() if a["displayName"] == name]}

    def post_apps(self, body, token):
        a = dict(body, id=next(self.ids), appId=next(self.ids), passwordCredentials=[])
        self.apps[a["id"]] = a
        return dict(a)

    def patch_app(self, body, token, oid):
        self.apps[oid].update(body)
        return {}

    def post_add_password(self, body, token, oid):
        key_id = next(self.ids)
        self.apps[oid]["passwordCredentials"].append(
            {"keyId": key_id, "displayName": body["passwordCredential"]["displayName"]})
        return {"keyId": key_id, "secretText": f"s3cr3t-{key_id}"}

    def post_remove_password(self, body, token, oid):
        creds = self.apps[oid]["passwordCredentials"]
        creds[:] = [c for c in creds if c["keyId"] != body["keyId"]]
        return {}

    # service principals
    def get_sps(self, body, token, app_id):
        return {"value": [dict(s) for s in self.sps.values() if s["appId"] == app_id]}

    def post_sps(self, body, token):
        if body["appId"] == WORKIQ_APP:
            if not self.workiq_creatable:
                raise ApiError(403, "Authorization_RequestDenied", "Insufficient privileges")
            return dict(self._sp(WORKIQ_APP, "Work IQ", scopes=["WorkIQAgent.Ask"]))
        app = next(a for a in self.apps.values() if a["appId"] == body["appId"])
        return dict(self._sp(app["appId"], app["displayName"]))

    def get_role_assignments(self, body, token, sp_id):
        return {"value": [r for r in self.role_assignments if r["principalId"] == sp_id]}

    def post_role_assignments(self, body, token, sp_id):
        r = dict(body, id=next(self.ids))
        self.role_assignments.append(r)
        return r

    def get_grants(self, body, token, client, resource):
        return {"value": [g for g in self.grants.values()
                          if g["clientId"] == client and g["resourceId"] == resource]}

    def post_grants(self, body, token):
        if self.grant_forbidden:
            raise ApiError(403, "Authorization_RequestDenied", "Insufficient privileges")
        g = dict(body, id=next(self.ids))
        self.grants[g["id"]] = g
        return g

    def patch_grant(self, body, token, gid):
        self.grants[gid].update(body)
        return {}

    routes = [
        (r"/users/([^/?]+)\?\$select=.*", get_user),
        (r"/users/([^/?]+)", get_user),
        (r"/users", post_users),
        (r"/users/([^/?]+)", patch_user),
        (r"/subscribedSkus", get_skus),
        (r"/users/([^/]+)/assignLicense", post_assign),
        (r"/users/([^/]+)/licenseDetails", get_license_details),
        (r"/users/([^/]+)/mailboxSettings", get_mailbox),
        (r"/applications\?\$filter=displayName eq '([^']+)'", get_apps),
        (r"/applications", post_apps),
        (r"/applications/([^/]+)", patch_app),
        (r"/applications/([^/]+)/addPassword", post_add_password),
        (r"/applications/([^/]+)/removePassword", post_remove_password),
        (r"/servicePrincipals\?\$filter=appId eq '([^']+)'", get_sps),
        (r"/servicePrincipals", post_sps),
        (r"/servicePrincipals/([^/]+)/appRoleAssignments", get_role_assignments),
        (r"/servicePrincipals/([^/]+)/appRoleAssignments", post_role_assignments),
        (r"/oauth2PermissionGrants\?\$filter=clientId eq '([^']+)' and resourceId eq '([^']+)'", get_grants),
        (r"/oauth2PermissionGrants", post_grants),
        (r"/oauth2PermissionGrants/([^/]+)", patch_grant),
    ]

    # -- ARM ---------------------------------------------------------------
    def _arm(self, method, url, body):
        path = url[len("https://management.azure.com"):].split("?")[0]
        if path.endswith("/providers/Microsoft.Authorization/roleAssignments") and method == "GET":
            principal = re.search(r"principalId eq '([^']+)'", url).group(1)
            scope = path[: -len("/providers/Microsoft.Authorization/roleAssignments")]
            return {"value": [{"name": k.rsplit("/", 1)[1], "properties": dict(v["properties"], scope=scope)}
                              for k, v in self.arm.items()
                              if k.startswith(scope + "/providers/Microsoft.Authorization/roleAssignments/")
                              and v["properties"]["principalId"] == principal]}
        if "/roleAssignments/" in path:
            if method == "PUT":
                if path in self.arm:
                    raise ApiError(409, "RoleAssignmentExists", "exists")
                self.arm[path] = body
            return self.arm[path]
        if "/providers/Microsoft.Fabric/capacities/" in path:
            cap = self.arm.setdefault(path, {"properties": {"administration": {
                "members": ["admin@MngEnvMCAP372348.onmicrosoft.com"]}}})
            if method == "PATCH":
                cap["properties"]["administration"] = body["properties"]["administration"]
            return cap
        raise AssertionError(f"unrouted ARM {method} {path}")
