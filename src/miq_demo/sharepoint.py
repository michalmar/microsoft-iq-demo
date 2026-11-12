"""SharePoint stage (#9): M365 group/Team "Contoso Moravia – Provoz", its site, and the contract documents.

Idempotent: the group is found by display name, missing members are added, the Team is created only
when absent, and documents are uploaded with ``conflictBehavior=replace`` so a re-run overwrites files
instead of duplicating them. Every write is preceded by the same az-account and Graph-tenant checks as
the identities stage. Non-secret IDs are published to the azd env (``MIQ_M365_GROUP_ID``,
``MIQ_TEAM_SITE_URL``, ``MIQ_TEAM_SITE_ID``, ``MIQ_TEAM_DRIVE_ID``) for the other stages.

    python3 -m miq_demo.sharepoint [--root DIR] [--date YYYY-MM-DD] [--skip-jana-check]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Mapping
from datetime import date
from pathlib import Path

from miq_demo import documents
from miq_demo.identities import GRAPH, JANA, PERSONAS, ApiError, LiveTransport, Transport, _g, _q
from miq_demo.scenario import Scenario, load_scenario

MAIL_NICKNAME = "contoso-moravia-provoz"
Sleep = Callable[[float], None]
# (url, data, token kind) -> parsed JSON; uploads raw bytes to Graph
PutBytes = Callable[[str, bytes, str], dict]


def _retry(fn: Callable[[], object], codes: tuple[int, ...], attempts: int = 30, delay: float = 20,
           sleep: Sleep = time.sleep):
    """Retry while a freshly created group/site has not replicated yet."""
    for attempt in range(attempts):
        try:
            return fn()
        except ApiError as e:
            if e.status not in codes or attempt == attempts - 1:
                raise
            sleep(delay)
    raise AssertionError("unreachable")


def _users(http: Transport, domain_upns: list[str]) -> dict[str, str]:
    return {upn: http("GET", _g(f"/users/{_q(upn)}?$select=id"), None, "graph")["id"] for upn in domain_upns}


def ensure_group(http: Transport, name: str, member_ids: Mapping[str, str], operator_id: str) -> dict:
    """Find or create the Microsoft 365 group; make sure all personas are members."""
    flt = _q(f"displayName eq '{name}'")
    found = http("GET", _g(f"/groups?$filter={flt}&$select=id,displayName,resourceProvisioningOptions"),
                 None, "graph")["value"]
    exact = [g for g in found if g["displayName"] == name]
    if len(exact) > 1:
        raise ApiError(409, "DuplicateGroups", f"{len(exact)} groups are named {name!r}; remove the extras")
    status = "exists"
    if exact:
        group = exact[0]
    else:
        group = http("POST", _g("/groups"), {
            "displayName": name, "description": "Provozní dokumenty Contoso Moravia a.s.",
            "mailNickname": MAIL_NICKNAME, "mailEnabled": True, "securityEnabled": False,
            "groupTypes": ["Unified"], "visibility": "Private",
            "owners@odata.bind": [_g(f"/users/{operator_id}")],
            "members@odata.bind": [_g(f"/users/{i}") for i in member_ids.values()],
        }, "graph")
        group.setdefault("resourceProvisioningOptions", [])
        status = "created"
    have = {m["id"] for m in http("GET", _g(f"/groups/{group['id']}/members?$select=id"), None, "graph")["value"]}
    added = []
    for upn, uid in member_ids.items():
        if uid not in have:
            http("POST", _g(f"/groups/{group['id']}/members/$ref"),
                 {"@odata.id": _g(f"/directoryObjects/{uid}")}, "graph")
            added.append(upn)
    return {"id": group["id"], "status": status, "membersAdded": added,
            "isTeam": "Team" in group.get("resourceProvisioningOptions", [])}


def ensure_team(http: Transport, group: dict, sleep: Sleep = time.sleep) -> str:
    """Teamify the group when it is not a Team yet."""
    gid = group["id"]
    current = _retry(lambda: http("GET", _g(f"/groups/{gid}?$select=resourceProvisioningOptions"), None, "graph"),
                     (404,), sleep=sleep)
    if "Team" in current.get("resourceProvisioningOptions", []):
        return "exists"
    _retry(lambda: http("PUT", _g(f"/groups/{gid}/team"),
                        {"memberSettings": {"allowCreateUpdateChannels": True},
                         "messagingSettings": {"allowUserEditMessages": True}}, "graph"),
           (404, 409, 429), sleep=sleep)
    return "created"


def ensure_site(http: Transport, gid: str, sleep: Sleep = time.sleep) -> dict:
    site = _retry(lambda: http("GET", _g(f"/groups/{gid}/sites/root?$select=id,webUrl"), None, "app"),
                  (404, 403), sleep=sleep)
    drive = _retry(lambda: http("GET", _g(f"/groups/{gid}/drive?$select=id,webUrl"), None, "app"),
                   (404, 403), sleep=sleep)
    return {"siteId": site["id"], "siteUrl": site["webUrl"], "driveId": drive["id"], "libraryUrl": drive["webUrl"]}


def upload_documents(http: Transport, put: PutBytes, drive_id: str, files: Mapping[str, bytes],
                     sleep: Sleep = time.sleep) -> list[dict]:
    """Overwrite-by-name upload; reports whether each file was created or overwritten."""
    results = []
    for name, data in files.items():
        existing = _get_item(http, drive_id, name)
        item = _retry(lambda: put(_g(f"/drives/{drive_id}/root:/{_q(name)}:/content"
                                     "?@microsoft.graph.conflictBehavior=replace"), data, "app"),
                      (404, 423, 429), attempts=6, delay=10, sleep=sleep)
        results.append({"name": name, "action": "overwritten" if existing else "created",
                        "itemId": item["id"], "size": item["size"],
                        "sameItem": existing is None or existing["id"] == item["id"]})
    return results


def _get_item(http: Transport, drive_id: str, name: str) -> dict | None:
    try:
        return http("GET", _g(f"/drives/{drive_id}/root:/{_q(name)}?$select=id,size"), None, "app")
    except ApiError as e:
        if e.status == 404:
            return None
        raise


def list_library(http: Transport, drive_id: str, token: str) -> list[dict]:
    return http("GET", _g(f"/drives/{drive_id}/root/children?$select=id,name,size&$top=200"), None, token)["value"]


def check_library(listing: list[dict], files: Mapping[str, object], sizes: Mapping[str, int]) -> dict:
    """``sizes`` are the sizes SharePoint reported on upload (it rewrites Office files, so not the local size)."""
    names = [i["name"] for i in listing]
    listing_sizes = {i["name"]: i["size"] for i in listing}
    return {"visible": sorted(n for n in files if n in listing_sizes),
            "missing": sorted(n for n in files if n not in listing_sizes),
            "duplicates": sorted({n for n in names if names.count(n) > 1}),
            "sizeMismatch": sorted(n for n in files if n in listing_sizes and listing_sizes[n] != sizes[n])}


class SharePointTransport(LiveTransport):
    """LiveTransport plus raw-bytes upload and Jana's delegated token (ROPC on the public-client seeder app)."""

    def __init__(self, *args, jana_credentials: Callable[[], tuple[str, str, str]], **kw):
        super().__init__(*args, **kw)
        self.jana_credentials = jana_credentials

    def token(self, kind: str) -> str:
        if kind != "jana":
            return super().token(kind)
        client_id, user, password = self.jana_credentials()
        data = urllib.parse.urlencode({"client_id": client_id, "username": user, "password": password,
                                       "scope": "https://graph.microsoft.com/.default",
                                       "grant_type": "password"}).encode()
        url = f"https://login.microsoftonline.com/{self.tenant_id}/oauth2/v2.0/token"
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data), timeout=60) as r:
                return json.load(r)["access_token"]
        except urllib.error.HTTPError as e:
            body = json.loads(e.read() or b"{}")
            raise ApiError(e.code, "JanaTokenFailed", str(body.get("error_description", "")).split(":")[0]) from None

    def put_bytes(self, url: str, data: bytes, token: str = "app") -> dict:
        assert url.startswith(GRAPH + "/"), url
        req = urllib.request.Request(url, method="PUT", data=data, headers={
            "Authorization": f"Bearer {self.token(token)}", "Content-Type": "application/octet-stream"})
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            try:
                err = json.loads(e.read()).get("error", {})
            except ValueError:
                err = {}
            raise ApiError(e.code, err.get("code", "HttpError"), err.get("message", "")) from None


def run_stage(http: Transport, put: PutBytes, s: Scenario, operator_id: str, domain: str, *,
              jana_check: bool = True, files: Mapping[str, bytes] | None = None,
              sleep: Sleep = time.sleep) -> dict:
    name = s.data["documents"]["team_name"]
    files = files if files is not None else documents.build_all(s)
    upns = [f"{p.alias}@{domain}".lower() for p in PERSONAS]
    group = ensure_group(http, name, _users(http, upns), operator_id)
    report: dict = {"team": name, "groupId": group["id"], "group": group["status"],
                    "membersAdded": group["membersAdded"]}
    report["teamStatus"] = ensure_team(http, group, sleep)
    report |= ensure_site(http, group["id"], sleep)
    report["members"] = sorted(m["userPrincipalName"].lower() for m in http(
        "GET", _g(f"/groups/{group['id']}/members?$select=userPrincipalName"), None, "graph")["value"])
    report["uploads"] = upload_documents(http, put, report["driveId"], files, sleep)
    sizes = {u["name"]: u["size"] for u in report["uploads"]}
    report["library"] = check_library(list_library(http, report["driveId"], "app"), files, sizes)
    if jana_check:
        try:
            report["janaView"] = check_library(list_library(http, report["driveId"], "jana"), files, sizes)
            report["janaView"]["identity"] = http("GET", _g("/me?$select=userPrincipalName"), None,
                                                  "jana")["userPrincipalName"].lower()
        except ApiError as e:
            report["janaView"] = {"error": f"{e.status} {e.code}"}
    return report


def main(argv: list[str] | None = None) -> int:
    from miq_demo.config import (TENANT_DOMAIN, TENANT_ID, ConfigError, current_account, load_environment,
                                 load_settings, parse_dotenv, verify_target)
    from miq_demo.identities import _azd_set, verify_graph_identity
    p = argparse.ArgumentParser(description="Create the Contoso Moravia – Provoz Team/site and upload documents.")
    p.add_argument("--root", type=Path, default=Path.cwd(), help="dir holding the azd env and .env.* files")
    p.add_argument("--date", default=None, help="DEMO_DATE (default: scenario default)")
    p.add_argument("--skip-jana-check", action="store_true")
    args = p.parse_args(argv)
    root = args.root.resolve()
    try:
        env = load_environment(root)
        settings = load_settings(env)
        verify_target(current_account(settings.azure_config_dir))
        apps = parse_dotenv((root / ".env.apps").read_text(encoding="utf-8"))
        users = parse_dotenv((root / ".env.users").read_text(encoding="utf-8"))
        seeder_id = env["MIQ_SEEDER_APP_ID"]
    except (ConfigError, subprocess.CalledProcessError, OSError, KeyError) as e:
        print(f"sharepoint refused: {e!r}", file=sys.stderr)
        return 2
    http = SharePointTransport(
        TENANT_ID, settings.azure_config_dir, lambda: (seeder_id, apps["MIQ_SEEDER_CLIENT_SECRET"]),
        jana_credentials=lambda: (seeder_id, f"{JANA.alias}@{TENANT_DOMAIN}".lower(), users[JANA.secret_key]))
    s = load_scenario(date.fromisoformat(args.date) if args.date else None)
    try:
        operator = verify_graph_identity(http, TENANT_ID, TENANT_DOMAIN)
        operator_id = http("GET", _g(f"/users/{_q(operator)}?$select=id"), None, "graph")["id"]
        report = run_stage(http, http.put_bytes, s, operator_id, TENANT_DOMAIN, jana_check=not args.skip_jana_check)
        report["azdEnvUpdated"] = _azd_set(root, {k: v.replace("\\!", "!") for k, v in env.items()}, {
            "MIQ_M365_GROUP_ID": report["groupId"], "MIQ_TEAM_SITE_URL": report["siteUrl"],
            "MIQ_TEAM_SITE_ID": report["siteId"], "MIQ_TEAM_DRIVE_ID": report["driveId"]})
    except (ApiError, subprocess.CalledProcessError) as e:
        print(f"sharepoint failed: {e}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    lib = report["library"]
    ok = not (lib["missing"] or lib["duplicates"] or lib["sizeMismatch"])
    jv = report.get("janaView")
    if jv is not None and (("error" in jv) or jv["missing"] or jv["duplicates"]):
        print("sharepoint: Jana could not be verified to see all documents", file=sys.stderr)
        return 3
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
