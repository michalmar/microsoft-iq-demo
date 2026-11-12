"""Provision the demo Fabric workspace on the demo capacity, a lakehouse and the 7 Delta tables.

Idempotent: every item is looked up by name first; tables are reloaded in Overwrite mode.
Run: uv run python -m miq_demo.fabric_provision [--date YYYY-MM-DD] [--skip-sql]
Jana's object id comes from the shared azd env (MIQ_JANA_OBJECT_ID, set by the identity stage);
until it exists the script reports the access step as pending instead of guessing.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from pathlib import Path

from miq_demo.config import ConfigError, Settings, az_env, current_account, load_environment, load_settings, verify_target
from miq_demo.fabric_client import STORAGE_RESOURCE, FabricClient, FabricError, az_token
from miq_demo.fabric_data import TABLES, generate_csvs
from miq_demo.scenario import Scenario, load_scenario
from miq_demo.validate import validate_fabric_csvs

WORKSPACE_NAME = "Contoso Moravia - Karel Demo"
LAKEHOUSE_NAME = "lh_contoso_moravia"
CSV_DIR = "Files/csv"
ONELAKE = "https://onelake.dfs.fabric.microsoft.com"

AT_RISK_SQL = (
    "SELECT COUNT(*) AS pocet, SUM(CAST(o.hodnota_czk AS DECIMAL(18,0))) AS celkem_czk "
    "FROM dbo.objednavky_zakazniku o "
    "JOIN dbo.kusovnik k ON k.vyrobek_id = o.vyrobek_id "
    "JOIN dbo.komponenty c ON c.komponenta_id = k.komponenta_id "
    "JOIN dbo.udalosti_dodavatelu u ON u.dodavatel_id = c.dodavatel_id AND u.komponenta_id = c.komponenta_id"
)


@dataclass
class Report:
    steps: dict[str, str] = field(default_factory=dict)
    pending: list[str] = field(default_factory=list)
    ids: dict[str, str] = field(default_factory=dict)
    sql_result: dict | None = None

    def to_json(self) -> str:
        return json.dumps({"steps": self.steps, "pending": self.pending, "ids": self.ids, "sql": self.sql_result},
                          indent=2, ensure_ascii=False, default=str)


Upload = Callable[[str, str, str, bytes], None]
SqlRunner = Callable[[str, str, str], list[list[str]]]


def _find(items: list[dict], name: str) -> dict | None:
    return next((i for i in items if i.get("displayName") == name), None)


def ensure_capacity(client: FabricClient, s: Settings) -> dict:
    caps = client.list("/capacities")
    cap = next((c for c in caps if (c.get("azureResourceId") or "").lower().endswith(
        f"/resourcegroups/{s.resource_group}/providers/microsoft.fabric/capacities/{s.fabric_capacity_name}".lower())), None)
    if cap is None:
        raise ConfigError(f"Fabric capacity {s.fabric_capacity_name!r} of {s.resource_group} not visible to this admin")
    if cap.get("state") != "Active":
        raise ConfigError(f"capacity {cap['displayName']} is {cap.get('state')}; run `python -m miq_demo.capacity resume`")
    return cap


def ensure_workspace(client: FabricClient, cap: dict, r: Report) -> str:
    ws = _find(client.list("/workspaces"), WORKSPACE_NAME)
    if ws is None:
        ws = client.post("/workspaces", {"displayName": WORKSPACE_NAME, "capacityId": cap["id"]})
        r.steps["workspace"] = "created"
    elif ws.get("capacityId") != cap["id"]:
        client.post(f"/workspaces/{ws['id']}/assignToCapacity", {"capacityId": cap["id"]})
        r.steps["workspace"] = "reassigned-to-demo-capacity"
    else:
        r.steps["workspace"] = "reused"
    r.ids["workspace"], r.ids["capacity"] = ws["id"], cap["id"]
    return ws["id"]


def ensure_member(client: FabricClient, ws: str, principal_id: str, role: str, label: str, r: Report,
                  kind: str = "User") -> None:
    existing = client.list(f"/workspaces/{ws}/roleAssignments")
    mine = next((a for a in existing if a["principal"]["id"].lower() == principal_id.lower()), None)
    if mine and mine["role"] == role:
        r.steps[f"access-{label}"] = f"reused ({role})"
        return
    if mine:
        r.steps[f"access-{label}"] = f"has {mine['role']}, left unchanged"
        return
    client.post(f"/workspaces/{ws}/roleAssignments", {"principal": {"id": principal_id, "type": kind}, "role": role})
    r.steps[f"access-{label}"] = f"added ({role})"


def verify_admin(client: FabricClient, ws: str, admin_upn: str, r: Report) -> None:
    for a in client.list(f"/workspaces/{ws}/roleAssignments"):
        upn = ((a["principal"].get("userDetails") or {}).get("userPrincipalName") or "").lower()
        if upn == admin_upn.lower() and a["role"] == "Admin":
            r.steps["access-admin"] = "verified (Admin)"
            return
    r.steps["access-admin"] = "MISSING"
    r.pending.append(f"{admin_upn} is not Admin of the workspace")


def ensure_lakehouse(client: FabricClient, ws: str, r: Report) -> dict:
    lh = _find(client.list(f"/workspaces/{ws}/lakehouses"), LAKEHOUSE_NAME)
    if lh is None:
        created = client.post(f"/workspaces/{ws}/lakehouses", {"displayName": LAKEHOUSE_NAME})
        lh = created if created and created.get("id") else _find(client.list(f"/workspaces/{ws}/lakehouses"), LAKEHOUSE_NAME)
        r.steps["lakehouse"] = "created"
    else:
        r.steps["lakehouse"] = "reused"
    r.ids["lakehouse"] = lh["id"]
    return client.get(f"/workspaces/{ws}/lakehouses/{lh['id']}")


def load_tables(client: FabricClient, upload: Upload, ws: str, lh: str, csvs: dict[str, str], r: Report) -> None:
    for table in TABLES:
        upload(ws, lh, f"{CSV_DIR}/{table}.csv", csvs[table].encode("utf-8"))
        client.post(f"/workspaces/{ws}/lakehouses/{lh}/tables/{table}/load", {
            "relativePath": f"{CSV_DIR}/{table}.csv", "pathType": "File", "mode": "Overwrite", "recursive": False,
            "formatOptions": {"format": "Csv", "header": True, "delimiter": ","}})
    present = sorted(t["name"] for t in client.list(f"/workspaces/{ws}/lakehouses/{lh}/tables", key="data"))
    r.steps["tables"] = f"{len(present)} Delta tables: {', '.join(present)}"
    if present != sorted(TABLES):
        r.pending.append(f"lakehouse tables {present} != expected {sorted(TABLES)}")


def check_sql(runner: SqlRunner, lakehouse: dict, expected_total: Decimal, expected_count: int, r: Report) -> None:
    props = lakehouse.get("properties", {}).get("sqlEndpointProperties", {})
    server = props.get("connectionString")
    if not server or props.get("provisioningStatus") != "Success":
        r.pending.append(f"SQL endpoint not ready: {props}")
        return
    rows = runner(server, lakehouse["displayName"], AT_RISK_SQL)
    count, total = int(rows[0][0]), Decimal(rows[0][1])
    r.sql_result = {"server": server, "database": lakehouse["displayName"], "at_risk_orders": count,
                    "total_czk": str(total), "matches": count == expected_count and total == expected_total}
    r.steps["sql-endpoint"] = f"{count} at-risk orders, {total:,} CZK".replace(",", " ")
    if not r.sql_result["matches"]:
        r.pending.append(f"SQL endpoint result {count}/{total} != {expected_count}/{expected_total}")


def provision(client: FabricClient, s: Settings, scenario: Scenario, upload: Upload, sql: SqlRunner | None,
              admin_upn: str, jana_object_id: str = "") -> Report:
    r = Report()
    csvs = generate_csvs(scenario)
    failures = validate_fabric_csvs(scenario, csvs)
    if failures:
        raise ConfigError("generated CSVs fail validation: " + "; ".join(str(f) for f in failures))
    cap = ensure_capacity(client, s)
    ws = ensure_workspace(client, cap, r)
    verify_admin(client, ws, admin_upn, r)
    if jana_object_id:
        ensure_member(client, ws, jana_object_id, "Member", "jana", r)
    else:
        r.steps["access-jana"] = "pending"
        r.pending.append("MIQ_JANA_OBJECT_ID missing in azd env (identity stage #4 must create Jana first)")
    lh = ensure_lakehouse(client, ws, r)
    load_tables(client, upload, ws, lh["id"], csvs, r)
    lh = client.get(f"/workspaces/{ws}/lakehouses/{lh['id']}")
    if sql is not None:
        check_sql(sql, lh, scenario.at_risk_total_czk, len(scenario.at_risk_orders), r)
    return r


def onelake_upload(client: FabricClient) -> Upload:
    def upload(ws: str, lh: str, path: str, data: bytes) -> None:
        url = f"{ONELAKE}/{ws}/{lh}/{path}"
        for step, query, payload in (("create", "?resource=file", None), ("append", "?action=append&position=0", data),
                                     ("flush", f"?action=flush&position={len(data)}", None)):
            method = "PUT" if step == "create" else "PATCH"
            resp = client.raw(method, url + query, resource=STORAGE_RESOURCE, data=payload,
                              headers={"x-ms-version": "2023-11-03"} | ({"Content-Length": "0"} if payload is None else {}))
            if resp.status >= 300:
                raise FabricError(resp.status, method, url + query, str(resp.body))
    return upload


def node_sql_runner(config_dir: str) -> SqlRunner:
    """Query the SQL endpoint with an Entra token via tools/sql_query (node + tedious).

    The ODBC driver is not used: on some macOS setups it cannot load OpenSSL and segfaults.
    """
    tool = Path(__file__).resolve().parents[2] / "tools" / "sql_query"

    def run(server: str, database: str, query: str) -> list[list[str]]:
        if not (tool / "node_modules").is_dir():
            subprocess.run(["npm", "install", "--no-audit", "--no-fund"], cwd=tool, check=True, capture_output=True)
        env = az_env(config_dir) | {"TOKEN": az_token("https://database.windows.net/", config_dir),
                                    "SERVER": server, "DATABASE": database, "QUERY": query}
        out = subprocess.run(["node", "query.js"], cwd=tool, check=True, capture_output=True, text=True, env=env).stdout
        return json.loads(out)
    return run


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--date", default=os.environ.get("DEMO_DATE"))
    ap.add_argument("--skip-sql", action="store_true")
    args = ap.parse_args(argv)
    try:
        env = load_environment(Path.cwd())
        s = load_settings(env)
        account = current_account(s.azure_config_dir)
        verify_target(account)
        client = FabricClient(lambda resource: az_token(resource, s.azure_config_dir))
        scenario = load_scenario(date.fromisoformat(args.date) if args.date else None)
        report = provision(client, s, scenario, onelake_upload(client),
                           None if args.skip_sql else node_sql_runner(s.azure_config_dir),
                           account["user"]["name"], env.get("MIQ_JANA_OBJECT_ID") or env.get("JANA_OBJECT_ID", ""))
    except (ConfigError, FabricError, subprocess.CalledProcessError) as e:
        print(f"fabric provisioning refused/failed: {e}", file=sys.stderr)
        return 2
    print(report.to_json())
    return 1 if any(not p.startswith("MIQ_JANA_OBJECT_ID") for p in report.pending) else 0


if __name__ == "__main__":
    sys.exit(main())
