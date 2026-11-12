"""M365 identities stage (#4): demo users and licenses, app registrations, consent, Jana's roles.

Idempotent and safe to re-run as Global Admin. Passwords and client secrets are written only to
gitignored local files (``.env.users``, ``.env.apps``); non-secret IDs go to the azd env.

    python3 -m miq_demo.identities [--skip-wait]
"""
from __future__ import annotations

import argparse
import json
import os
import secrets as _secrets
import string
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from collections.abc import Callable, Mapping, MutableMapping
from dataclasses import dataclass
from pathlib import Path

from miq_demo.config import RESOURCE_GROUP, SUBSCRIPTION_ID

GRAPH = "https://graph.microsoft.com/v1.0"
ARM = "https://management.azure.com"

GRAPH_APP_ID = "00000003-0000-0000-c000-000000000000"
WORKIQ_APP_ID = "fdcc1f02-fc51-4226-8753-f668596af7f7"
POWERBI_APP_ID = "00000009-0000-0000-c000-000000000000"
# "Azure Machine Learning Services": the app behind the https://ai.azure.com audience (Foundry).
FOUNDRY_APP_ID = "18a66f5f-dbdf-4c17-9dd7-1634712a9cbe"

E5_NO_TEAMS = "Microsoft_365_E5_(no_Teams)"
TEAMS_ENTERPRISE = "Microsoft_Teams_Enterprise_New"
M365_COPILOT = "Microsoft_365_Copilot"


class ApiError(RuntimeError):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(f"{status} {code}: {message}")
        self.status, self.code, self.message = status, code, message


# (method, url, body, token kind: "graph" | "arm" | "app") -> parsed JSON ({} when empty)
Transport = Callable[..., dict]


@dataclass(frozen=True)
class Persona:
    alias: str
    given_name: str
    surname: str
    job_title: str
    licenses: tuple[str, ...]

    @property
    def secret_key(self) -> str:
        return f"MIQ_{self.alias.split('.')[0].upper()}_PASSWORD"


PERSONAS = (
    Persona("jana.kralova", "Jana", "Králová", "Ředitelka provozu", (E5_NO_TEAMS, TEAMS_ENTERPRISE, M365_COPILOT)),
    Persona("lukas.novak", "Lukáš", "Novák", "Vedoucí nákupu", (E5_NO_TEAMS, TEAMS_ENTERPRISE)),
    Persona("martina.horakova", "Martina", "Horáková", "Vedoucí plánování výroby", (E5_NO_TEAMS, TEAMS_ENTERPRISE)),
    Persona("pavel.dvorak", "Pavel", "Dvořák", "Obchodní ředitel", (E5_NO_TEAMS, TEAMS_ENTERPRISE)),
)
JANA = PERSONAS[0]


def _q(value: str) -> str:
    return urllib.parse.quote(value, safe="")


def _g(path: str) -> str:
    return GRAPH + path


def _password() -> str:
    alphabet = string.ascii_letters + string.digits
    core = "".join(_secrets.choice(alphabet) for _ in range(20))
    return f"Miq-{core}-9a"


def _get_or_none(http: Transport, url: str) -> dict | None:
    try:
        return http("GET", url, None, "graph")
    except ApiError as e:
        if e.status == 404:
            return None
        raise


# -- users and licenses -------------------------------------------------------

def ensure_users(http: Transport, domain: str, secrets: MutableMapping[str, str]) -> list[dict]:
    """Create the four personas (member users, usageLocation CZ) and assign their licenses."""
    sku_ids = {s["skuPartNumber"]: s["skuId"] for s in http("GET", _g("/subscribedSkus"), None, "graph")["value"]}
    results = []
    for p in PERSONAS:
        upn = f"{p.alias}@{domain}".lower()
        user = _get_or_none(http, _g(f"/users/{_q(upn)}?$select=id,userPrincipalName,usageLocation,assignedLicenses"))
        status = "exists"
        if user is None:
            secrets[p.secret_key] = _password()
            user = http("POST", _g("/users"), {
                "accountEnabled": True,
                "displayName": f"{p.given_name} {p.surname}",
                "givenName": p.given_name,
                "surname": p.surname,
                "jobTitle": p.job_title,
                "mailNickname": p.alias.replace(".", ""),
                "userPrincipalName": upn,
                "usageLocation": "CZ",
                "userType": "Member",
                "passwordProfile": {"password": secrets[p.secret_key], "forceChangePasswordNextSignIn": False},
            }, "graph")
            user["assignedLicenses"] = []
            status = "created"
        else:
            patch: dict = {}
            if user.get("usageLocation") != "CZ":
                patch["usageLocation"] = "CZ"
            if not secrets.get(p.secret_key):
                secrets[p.secret_key] = _password()
                patch["passwordProfile"] = {"password": secrets[p.secret_key],
                                            "forceChangePasswordNextSignIn": False}
                status = "password-reset"
            if patch:
                http("PATCH", _g(f"/users/{user['id']}"), patch, "graph")
        have = {lic["skuId"] for lic in user.get("assignedLicenses") or []}
        missing = []
        for part in p.licenses:
            if part not in sku_ids:
                raise ApiError(404, "SkuNotFound", f"license {part} is not subscribed in the tenant")
            if sku_ids[part] not in have:
                missing.append({"skuId": sku_ids[part], "disabledPlans": []})
        if missing:
            http("POST", _g(f"/users/{user['id']}/assignLicense"),
                 {"addLicenses": missing, "removeLicenses": []}, "graph")
        results.append({"upn": upn, "id": user["id"], "status": status,
                        "licenses": list(p.licenses), "licensesAdded": len(missing)})
    return results


# -- provisioning ------------------------------------------------------------

EXCHANGE_PLANS = {"EXCHANGE_S_ENTERPRISE"}
TEAMS_PLANS = {"TEAMS1"}


_Clock = type("_Clock", (), {"time": staticmethod(time.monotonic), "sleep": staticmethod(time.sleep)})


def _provisioned(http: Transport, user_id: str) -> dict:
    plans = {sp["servicePlanName"]: sp.get("provisioningStatus")
             for d in http("GET", _g(f"/users/{user_id}/licenseDetails"), None, "graph")["value"]
             for sp in d["servicePlans"]}
    teams = any(plans.get(n) == "Success" for n in TEAMS_PLANS)
    exchange = any(plans.get(n) == "Success" for n in EXCHANGE_PLANS)
    mailbox = False
    if exchange:
        try:
            http("GET", _g(f"/users/{user_id}/mailboxSettings"), None, "app")
            mailbox = True
        except ApiError as e:
            if e.status not in (403, 404):
                raise
    return {"mailbox": mailbox, "teams": teams}


def wait_until_provisioned(http: Transport, users: list[dict], timeout: float = 3600, poll: float = 60,
                           clock=_Clock) -> list[dict]:
    """Poll licenses' service plans and the mailbox (via the seeder app token) until all are ready."""
    deadline = clock.time() + timeout
    state = {u["id"]: {"upn": u["upn"], "mailbox": False, "teams": False} for u in users}
    while True:
        for uid, st in state.items():
            if not (st["mailbox"] and st["teams"]):
                st.update(_provisioned(http, uid))
        if all(s["mailbox"] and s["teams"] for s in state.values()) or clock.time() >= deadline:
            return list(state.values())
        clock.sleep(poll)


# -- app registrations and admin consent ----------------------------------------

@dataclass(frozen=True)
class AppSpec:
    name: str
    secret_prefix: str
    app_roles: tuple[str, ...]
    delegated: tuple[str, ...] = ()
    public_client: bool = False


SEEDER = AppSpec("miq-demo-seeder", "MIQ_SEEDER",
                 ("User.ReadWrite.All", "Mail.ReadWrite", "Calendars.ReadWrite", "MailboxSettings.ReadWrite",
                  "Sites.ReadWrite.All", "Group.ReadWrite.All"),
                 delegated=("Chat.ReadWrite", "ChatMessage.Send"), public_client=True)
KB_READER = AppSpec("miq-demo-kb-reader", "MIQ_KB_READER", ("Sites.Read.All", "Files.Read.All"))
SECRET_NAME = "miq-demo"


def _sp_by_app_id(http: Transport, app_id: str) -> dict | None:
    found = http("GET", _g(f"/servicePrincipals?$filter={_q(f'appId eq {chr(39)}{app_id}{chr(39)}')}"),
                 None, "graph")["value"]
    return found[0] if found else None


def _ensure_sp(http: Transport, app_id: str) -> tuple[dict, bool]:
    sp = _sp_by_app_id(http, app_id)
    if sp:
        return sp, False
    return http("POST", _g("/servicePrincipals"), {"appId": app_id}, "graph"), True


def _ids(sp: dict, kind: str, values) -> dict[str, str]:
    table = {x["value"]: x["id"] for x in sp.get(kind) or []}
    missing = [v for v in values if v not in table]
    if missing:
        raise ApiError(404, "PermissionNotFound", f"{sp.get('displayName')} does not publish {', '.join(missing)}")
    return {v: table[v] for v in values}


def _ensure_grant(http: Transport, client_sp: str, resource_sp: str, scopes) -> str:
    """Tenant-wide (AllPrincipals) delegated consent; returns created|updated|exists."""
    flt = _q(f"clientId eq '{client_sp}' and resourceId eq '{resource_sp}'")
    grants = [g for g in http("GET", _g(f"/oauth2PermissionGrants?$filter={flt}"), None, "graph")["value"]
              if g.get("consentType") == "AllPrincipals"]
    wanted = set(scopes)
    if not grants:
        http("POST", _g("/oauth2PermissionGrants"), {"clientId": client_sp, "consentType": "AllPrincipals",
                                                     "resourceId": resource_sp, "scope": " ".join(scopes)}, "graph")
        return "created"
    have = set((grants[0].get("scope") or "").split())
    if wanted <= have:
        return "exists"
    http("PATCH", _g(f"/oauth2PermissionGrants/{grants[0]['id']}"),
         {"scope": " ".join(sorted(have | wanted))}, "graph")
    return "updated"


def ensure_app(http: Transport, spec: AppSpec, secrets: MutableMapping[str, str]) -> dict:
    """Create/repair an app registration, its service principal, admin consent and a client secret."""
    graph_sp = _sp_by_app_id(http, GRAPH_APP_ID)
    roles = _ids(graph_sp, "appRoles", spec.app_roles)
    scopes = _ids(graph_sp, "oauth2PermissionScopes", spec.delegated)
    access = [{"id": roles[r], "type": "Role"} for r in spec.app_roles] + \
             [{"id": scopes[s], "type": "Scope"} for s in spec.delegated]
    desired = {"requiredResourceAccess": [{"resourceAppId": GRAPH_APP_ID, "resourceAccess": access}],
               "isFallbackPublicClient": spec.public_client}
    flt = _q(f"displayName eq '{spec.name}'")
    found = http("GET", _g(f"/applications?$filter={flt}"), None, "graph")["value"]
    if len(found) > 1:
        raise ApiError(409, "DuplicateApplication", f"{len(found)} applications named {spec.name}; remove extras")
    status = "exists"
    if not found:
        app = http("POST", _g("/applications"), dict(desired, displayName=spec.name,
                                                      signInAudience="AzureADMyOrg"), "graph")
        status = "created"
    else:
        app = found[0]
        current = {"requiredResourceAccess": app.get("requiredResourceAccess") or [],
                   "isFallbackPublicClient": bool(app.get("isFallbackPublicClient"))}

        def norm(d):
            return (sorted((r["resourceAppId"], sorted((a["id"], a["type"]) for a in r["resourceAccess"]))
                           for r in d["requiredResourceAccess"]), d["isFallbackPublicClient"])
        if norm(current) != norm(desired):
            http("PATCH", _g(f"/applications/{app['id']}"), desired, "graph")
            status = "updated"
    sp, _ = _ensure_sp(http, app["appId"])
    existing = {(a["resourceId"], a["appRoleId"])
                for a in http("GET", _g(f"/servicePrincipals/{sp['id']}/appRoleAssignments"), None, "graph")["value"]}
    granted = 0
    for role in spec.app_roles:
        if (graph_sp["id"], roles[role]) not in existing:
            http("POST", _g(f"/servicePrincipals/{sp['id']}/appRoleAssignments"),
                 {"principalId": sp["id"], "resourceId": graph_sp["id"], "appRoleId": roles[role]}, "graph")
            granted += 1
    delegated = _ensure_grant(http, sp["id"], graph_sp["id"], spec.delegated) if spec.delegated else "n/a"
    secret_status = _ensure_secret(http, app, spec, secrets)
    return {"name": spec.name, "appId": app["appId"], "status": status, "servicePrincipalId": sp["id"],
            "appRolesConsented": len(spec.app_roles), "appRolesGrantedNow": granted,
            "delegatedConsent": delegated, "secret": secret_status}


def _ensure_secret(http: Transport, app: dict, spec: AppSpec, secrets: MutableMapping[str, str]) -> str:
    key, key_id = f"{spec.secret_prefix}_CLIENT_SECRET", f"{spec.secret_prefix}_CLIENT_SECRET_ID"
    creds = [c for c in app.get("passwordCredentials") or [] if c.get("displayName") == SECRET_NAME]
    if secrets.get(key) and any(c["keyId"] == secrets.get(key_id) for c in creds):
        return "kept"
    new = http("POST", _g(f"/applications/{app['id']}/addPassword"),
               {"passwordCredential": {"displayName": SECRET_NAME}}, "graph")
    for stale in creds:
        http("POST", _g(f"/applications/{app['id']}/removePassword"), {"keyId": stale["keyId"]}, "graph")
    secrets[key], secrets[key_id] = new["secretText"], new["keyId"]
    return "rotated" if creds else "created"


# -- tenant-wide consent for the audiences Jana uses from Foundry -----------------

CONSENT_AUDIENCES = (
    ("workiq", WORKIQ_APP_ID, ("WorkIQAgent.Ask",)),
    ("fabric", POWERBI_APP_ID, ("DataAgent.Execute.All", "DataAgent.Read.All")),
)
M2_MESSAGE = ("M2 needed: sign in to the Foundry portal as Jana and accept the consent prompt the first time "
              "karel uses {audiences}.")


def check_tenant_consent(http: Transport, principal_id: str) -> dict:
    """Read-only check of Foundry's current tenant-wide or per-user grants; never repairs consent."""
    foundry = _sp_by_app_id(http, FOUNDRY_APP_ID)
    results = []
    for audience, app_id, scopes in CONSENT_AUDIENCES:
        resource = _sp_by_app_id(http, app_id)
        granted: set[str] = set()
        if foundry and resource:
            flt = _q(f"clientId eq '{foundry['id']}' and resourceId eq '{resource['id']}'")
            for grant in http("GET", _g(f"/oauth2PermissionGrants?$filter={flt}"), None, "graph")["value"]:
                if (grant.get("consentType") == "AllPrincipals" or
                        grant.get("consentType") == "Principal" and grant.get("principalId") == principal_id):
                    granted.update((grant.get("scope") or "").split())
        results.append({"audience": audience, "status": "granted" if set(scopes) <= granted else "missing"})
    return {"audiences": results, "m2Required": any(r["status"] != "granted" for r in results)}


def attempt_tenant_consent(http: Transport) -> dict:
    """Provision the resource service principals and grant Foundry AllPrincipals delegated consent."""
    results = []
    foundry = None
    for audience, app_id, scopes in CONSENT_AUDIENCES:
        entry = {"audience": audience, "resourceAppId": app_id, "scopes": " ".join(scopes)}
        try:
            foundry = foundry or _sp_by_app_id(http, FOUNDRY_APP_ID)
            if foundry is None:
                raise ApiError(404, "FoundryServicePrincipalMissing",
                               f"no service principal for Foundry ({FOUNDRY_APP_ID}); open the Foundry portal once")
            resource, created = _ensure_sp(http, app_id)
            _ids(resource, "oauth2PermissionScopes", scopes)
            entry.update(status="granted", grant=_ensure_grant(http, foundry["id"], resource["id"], scopes),
                         servicePrincipal="created" if created else "exists")
        except ApiError as e:
            entry.update(status="failed", detail=f"{e.status} {e.code}: {e.message}"[:300])
        results.append(entry)
    failed = [r["audience"] for r in results if r["status"] != "granted"]
    message = (M2_MESSAGE.format(audiences=" and ".join(failed)) if failed else
               "Tenant-wide consent granted for Work IQ and Fabric; M2 only needs Jana's first sign-in.")
    return {"audiences": results, "m2Required": bool(failed), "message": message}


# -- Jana's Azure roles and Fabric capacity admin --------------------------------

AZURE_AI_USER_ROLE = "53ca6127-db72-4b80-b1b0-d745d6d5456d"
READER_ROLE = "acdd72a7-3385-48ef-bd42-f606fba81ae7"
ROLE_API = "2022-04-01"
FABRIC_API = "2023-11-01"


def _ensure_role(http: Transport, scope: str, role: str, principal: str, clock, retries: int) -> str:
    base = f"{ARM}{scope}/providers/Microsoft.Authorization/roleAssignments"
    flt = _q(f"principalId eq '{principal}'")
    existing = http("GET", f"{base}?api-version={ROLE_API}&$filter={flt}", None, "arm")["value"]
    if any(a["properties"]["roleDefinitionId"].lower().endswith(role)
           and a["properties"].get("scope", scope).lower() == scope.lower() for a in existing):
        return "exists"
    name = uuid.uuid5(uuid.NAMESPACE_URL, f"{scope}|{principal}|{role}".lower())
    body = {"properties": {"principalId": principal, "principalType": "User",
                           "roleDefinitionId": f"/subscriptions/{SUBSCRIPTION_ID}/providers/Microsoft.Authorization"
                                               f"/roleDefinitions/{role}"}}
    for attempt in range(retries + 1):
        try:
            http("PUT", f"{base}/{name}?api-version={ROLE_API}", body, "arm")
            return "created"
        except ApiError as e:
            if e.code == "RoleAssignmentExists":
                return "exists"
            if e.code != "PrincipalNotFound" or attempt == retries:
                raise
            clock.sleep(20)  # a brand-new user takes a moment to replicate to ARM
    raise AssertionError("unreachable")


def ensure_jana_roles(http: Transport, jana_id: str, jana_upn: str, *, account: str, project: str,
                      capacity: str, clock=_Clock, retries: int = 9) -> list[dict]:
    """Azure AI User on the Foundry project, Reader on the RG, and Fabric capacity admin for Jana."""
    rg = f"/subscriptions/{SUBSCRIPTION_ID}/resourceGroups/{RESOURCE_GROUP}"
    project_scope = f"{rg}/providers/Microsoft.CognitiveServices/accounts/{account}/projects/{project}"
    results = [
        {"role": "Azure AI User", "scope": project_scope,
         "status": _ensure_role(http, project_scope, AZURE_AI_USER_ROLE, jana_id, clock, retries)},
        {"role": "Reader", "scope": rg, "status": _ensure_role(http, rg, READER_ROLE, jana_id, clock, retries)},
    ]
    url = f"{ARM}{rg}/providers/Microsoft.Fabric/capacities/{capacity}?api-version={FABRIC_API}"
    members = list(http("GET", url, None, "arm")["properties"]["administration"]["members"])
    status = "exists"
    if jana_upn.lower() not in {m.lower() for m in members}:
        http("PATCH", url, {"properties": {"administration": {"members": members + [jana_upn]}}}, "arm")
        status = "created"
    results.append({"role": "Fabric capacity admin", "scope": capacity, "status": status})
    return results


# -- local secret storage ---------------------------------------------------------

def git_ignored(path: Path) -> bool:
    r = subprocess.run(["git", "check-ignore", "-q", path.name], cwd=path.parent, capture_output=True)
    return r.returncode == 0


class SecretFile(dict):
    """A gitignored dotenv file holding passwords/client secrets; never written if git would track it."""

    def __init__(self, path: Path, is_ignored: Callable[[Path], bool] = git_ignored):
        from miq_demo.config import parse_dotenv
        self.path, self.is_ignored = Path(path), is_ignored
        super().__init__(parse_dotenv(self.path.read_text(encoding="utf-8")) if self.path.is_file() else {})
        self._saved = dict(self)

    def save(self) -> None:
        if dict(self) == self._saved:
            return
        if not self.is_ignored(self.path):
            raise RuntimeError(f"{self.path.name} is not gitignored; refusing to write secrets there")
        text = "".join(f'{k}="{v}"\n' for k, v in sorted(self.items()))
        fd = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.chmod(self.path, 0o600)
        self._saved = dict(self)


# -- live wiring ----------------------------------------------------------------

class LiveTransport:
    """HTTPS to Graph/ARM with az CLI tokens pinned to the demo tenant; ``app`` uses the seeder's secret."""

    def __init__(self, tenant_id: str, config_dir: str, app_credentials: Callable[[], tuple[str, str]]):
        self.tenant_id, self.config_dir, self.app_credentials = tenant_id, config_dir, app_credentials
        self.tokens: dict[str, tuple[str, float]] = {}

    def _az_token(self, resource: str) -> str:
        from miq_demo.config import az_env
        return subprocess.run(["az", "account", "get-access-token", "--resource", resource, "--tenant",
                               self.tenant_id, "--query", "accessToken", "-o", "tsv"], check=True,
                              capture_output=True, text=True, env=az_env(self.config_dir)).stdout.strip()

    def _app_token(self) -> str:
        client_id, secret = self.app_credentials()
        data = urllib.parse.urlencode({"client_id": client_id, "client_secret": secret,
                                       "scope": "https://graph.microsoft.com/.default",
                                       "grant_type": "client_credentials"}).encode()
        url = f"https://login.microsoftonline.com/{self.tenant_id}/oauth2/v2.0/token"
        for attempt in range(12):  # a fresh client secret needs a short while to become usable
            try:
                with urllib.request.urlopen(urllib.request.Request(url, data=data), timeout=60) as r:
                    return json.load(r)["access_token"]
            except urllib.error.HTTPError as e:
                if attempt == 11:
                    raise ApiError(e.code, "AppTokenFailed", json.loads(e.read() or b"{}").get("error", ""))
                time.sleep(15)
        raise AssertionError("unreachable")

    def token(self, kind: str) -> str:
        cached = self.tokens.get(kind)
        if cached and cached[1] > time.monotonic():
            return cached[0]
        value = {"graph": lambda: self._az_token("https://graph.microsoft.com"),
                 "arm": lambda: self._az_token("https://management.azure.com"),
                 "app": self._app_token}[kind]()
        self.tokens[kind] = (value, time.monotonic() + 40 * 60)
        return value

    def __call__(self, method: str, url: str, body: dict | None = None, token: str = "graph") -> dict:
        assert url.startswith((GRAPH + "/", ARM + "/subscriptions/" + SUBSCRIPTION_ID + "/")), url
        req = urllib.request.Request(url, method=method, data=None if body is None else json.dumps(body).encode(),
                                     headers={"Authorization": f"Bearer {self.token(token)}",
                                              "Content-Type": "application/json"})
        for attempt in range(6):
            try:
                with urllib.request.urlopen(req, timeout=120) as r:
                    raw = r.read()
                    return json.loads(raw) if raw else {}
            except urllib.error.HTTPError as e:
                raw = e.read()
                try:
                    err = json.loads(raw).get("error", {})
                except ValueError:
                    err = {}
                if isinstance(err, str):
                    err = {"code": err}
                if e.code in (429, 502, 503, 504) and attempt < 5:
                    time.sleep(int(e.headers.get("Retry-After") or 10))
                    continue
                raise ApiError(e.code, err.get("code", "HttpError"), err.get("message", "")) from None
        raise AssertionError("unreachable")


def verify_graph_identity(http: Transport, tenant_id: str, domain: str) -> str:
    """Refuse to write unless the Graph token is for the demo tenant and a demo-domain user."""
    org = http("GET", _g("/organization?$select=id"), None, "graph")["value"]
    if [o["id"].lower() for o in org] != [tenant_id.lower()]:
        raise ApiError(403, "WrongTenant", f"Graph token is not for the demo tenant {tenant_id}")
    me = http("GET", _g("/me?$select=userPrincipalName"), None, "graph")["userPrincipalName"]
    if not me.lower().endswith("@" + domain.lower()):
        raise ApiError(403, "WrongIdentity", f"{me} is not from {domain}")
    return me


def _azd_set(root: Path, env: Mapping[str, str], values: Mapping[str, str]) -> list[str]:
    from miq_demo.config import az_env
    changed = []
    for key, value in values.items():
        if env.get(key) != value:
            subprocess.run(["azd", "env", "set", key, value], cwd=root, check=True, capture_output=True,
                           env=az_env())
            changed.append(key)
    return changed


def main(argv: list[str] | None = None) -> int:
    from miq_demo.config import (TENANT_DOMAIN, TENANT_ID, ConfigError, current_account, load_environment,
                                 load_settings, verify_target)
    p = argparse.ArgumentParser(description="Create demo users, licenses, app registrations, consent and roles.")
    p.add_argument("--root", type=Path, default=Path.cwd(), help="repo root holding the azd env and .env.* files")
    p.add_argument("--skip-wait", action="store_true", help="do not poll for mailbox/Teams provisioning")
    p.add_argument("--timeout", type=float, default=3600, help="provisioning wait in seconds")
    args = p.parse_args(argv)
    root = args.root.resolve()
    try:
        env = load_environment(root)
        settings = load_settings(env)
        missing = [k for k in ("AZURE_AI_ACCOUNT_NAME", "AZURE_AI_PROJECT_NAME", "FABRIC_CAPACITY_NAME")
                   if not env.get(k)]
        if missing:
            raise ConfigError(f"{', '.join(missing)} missing from the azd env: run `azd up` first")
        verify_target(current_account(settings.azure_config_dir))
    except (ConfigError, subprocess.CalledProcessError) as e:
        print(f"identities refused: {e}", file=sys.stderr)
        return 2
    users_file, apps_file = SecretFile(root / ".env.users"), SecretFile(root / ".env.apps")
    http = LiveTransport(TENANT_ID, settings.azure_config_dir,
                         lambda: (seeder["appId"], apps_file["MIQ_SEEDER_CLIENT_SECRET"]))
    report: dict = {}
    try:
        report["operator"] = verify_graph_identity(http, TENANT_ID, TENANT_DOMAIN)
        try:
            seeder = ensure_app(http, SEEDER, apps_file)
            report["apps"] = [seeder, ensure_app(http, KB_READER, apps_file)]
        finally:
            apps_file.save()
        try:
            users = ensure_users(http, TENANT_DOMAIN, users_file)
        finally:
            users_file.save()
        report["users"] = users
        report["tenantConsent"] = attempt_tenant_consent(http)
        jana = next(u for u in users if u["upn"].startswith(JANA.alias + "@"))
        report["janaRoles"] = ensure_jana_roles(http, jana["id"], jana["upn"], account=env["AZURE_AI_ACCOUNT_NAME"],
                                                project=env["AZURE_AI_PROJECT_NAME"],
                                                capacity=env["FABRIC_CAPACITY_NAME"])
        consent = {r["audience"]: r["status"] for r in report["tenantConsent"]["audiences"]}
        shared = {f"MIQ_{u['upn'].split('.')[0].upper()}_UPN": u["upn"] for u in users}
        shared |= {"MIQ_JANA_OBJECT_ID": jana["id"], "MIQ_SEEDER_APP_ID": report["apps"][0]["appId"],
                   "MIQ_KB_READER_APP_ID": report["apps"][1]["appId"],
                   "MIQ_TENANT_CONSENT_WORKIQ": consent["workiq"], "MIQ_TENANT_CONSENT_FABRIC": consent["fabric"]}
        report["azdEnvUpdated"] = _azd_set(root, env, shared)
        if not args.skip_wait:
            report["provisioning"] = wait_until_provisioned(http, users, timeout=args.timeout)
    except (ApiError, subprocess.CalledProcessError) as e:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        print(f"identities failed: {e}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(report["tenantConsent"]["message"], file=sys.stderr)
    if any(not (u["mailbox"] and u["teams"]) for u in report.get("provisioning", [])):
        print("identities: some mailboxes/Teams accounts are still provisioning; re-run later", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
