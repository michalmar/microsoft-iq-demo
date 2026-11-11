"""Fabric tenant settings: report/enable the settings the demo needs; list manual (M3) leftovers.

Run: uv run python -m miq_demo.fabric_settings [status|apply] [--checklist docs/manual/M3-fabric-settings.md]
Only enables settings (never disables), and only reports "enabled_by_script" after re-reading
the setting from the Admin API. Anything not exposed or refused becomes a manual M3 item, unless the
capability is proven to work (an existing data agent item in the demo workspace): then it is
"unreadable_functional" - the toggle value stays unknown, never reported as enabled.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path

from miq_demo.config import ConfigError, current_account, load_environment, load_settings, verify_target
from miq_demo.fabric_client import FabricClient, FabricError, FABRIC_RESOURCE, az_token

PORTAL = "Fabric admin portal > Settings > Admin portal > Tenant settings"


@dataclass(frozen=True)
class Required:
    key: str
    label: str
    names: tuple[str, ...]
    portal_title: str


REQUIRED = (
    Required("copilot", "Copilot / Azure OpenAI in Fabric", ("EnableAOAI",),
             "Users can use Copilot and other features powered by Azure OpenAI"),
    Required("data_agent", "Data agent", ("AISkillArtifactTenantSwitch",),
             "Users can create and share Data agent item types (preview)"),
    Required("ontology", "Ontology", ("OntologyPreview",), "Users can create Ontology (preview) items"),
    Required("cross_geo", "Cross-geo processing", ("AllowSendAOAIDataToOtherRegions",),
             "Data sent to Azure OpenAI can be processed outside your capacity's geographic region, "
             "compliance boundary, or national cloud instance"),
    Required("mcp_api", "MCP / API access", ("PowerBIMCP",),
             "Users can use the Power BI Model Context Protocol server endpoints (preview)"),
)


def _one(req: Required, listed: dict, client, write: bool, evidence: str | None = None) -> dict:
    """Result for one required setting (all of its API names must end up enabled)."""
    base = {"key": req.key, "label": req.label, "names": list(req.names), "portal_title": req.portal_title}
    notes: list[str] = []
    changed = False
    for name in req.names:
        cur = listed.get(name)
        if cur is None and evidence:
            return {**base, "status": "unreadable_functional",
                    "reason": f"{name} is not exposed by the Admin tenant-settings API, so its value is unknown; "
                              f"no manual step needed because the capability works: {evidence}"}
        if cur is None:
            return {**base, "status": "manual",
                    "reason": f"{name} is not exposed by the Admin tenant-settings API in this tenant "
                              "(an /update probe returns 400 BadRequest). Check the portal toggle; if it is absent "
                              "there too, creation is governed by 'Users can create Fabric items' (FabricGAWorkloads) "
                              "and #7 must confirm a data agent can actually be created"}
        if cur.get("enabled"):
            if cur.get("enabledSecurityGroups"):
                notes.append(f"{name} enabled only for selected security groups")
            continue
        if not write:
            return {**base, "status": "disabled", "reason": f"{name} is disabled"}
        try:
            client.post(f"/admin/tenantsettings/{name}/update", {"enabled": True})
            after = next((s for s in client.get("/admin/tenantsettings")["tenantSettings"]
                          if s["settingName"] == name), {})
        except FabricError as e:
            return {**base, "status": "manual", "reason": f"update of {name} failed: {e}"}
        if not after.get("enabled"):
            return {**base, "status": "manual", "reason": f"{name} still disabled after update"}
        changed = True
    return {**base, "status": "enabled_by_script" if changed else "enabled", "reason": "; ".join(notes)}


def apply_settings(client, write: bool = True, evidence: dict[str, str] | None = None) -> list[dict]:
    """`evidence` maps a setting key to proof that the capability works (used only if the API hides it)."""
    listed = {s["settingName"]: s for s in client.get("/admin/tenantsettings")["tenantSettings"]}
    return [_one(r, listed, client, write, (evidence or {}).get(r.key)) for r in REQUIRED]


def data_agent_evidence(client) -> str | None:
    """Proof that data agents can be created: the demo agent item exists (created via REST, #7)."""
    from miq_demo.fabric_iq import AGENT_NAME, WORKSPACE_NAME
    ws = next((w["id"] for w in client.list("/workspaces") if w.get("displayName") == WORKSPACE_NAME), None)
    agent = ws and next((a for a in client.list(f"/workspaces/{ws}/dataAgents")
                         if a.get("displayName") == AGENT_NAME), None)
    if not agent:
        return None
    return f"data agent {AGENT_NAME} (id {agent['id']}) exists in workspace {WORKSPACE_NAME}"


def _ok(status: str) -> bool:
    return status.startswith("enabled") or status == "unreadable_functional"


def render_checklist(results: list[dict]) -> str:
    manual = [r for r in results if r["status"] in ("manual", "disabled")]
    lines = ["# M3 - Fabric tenant settings (manual leftovers)", "",
             "Generated by `python -m miq_demo.fabric_settings apply`. Do these as Fabric admin in the "
             f"demo tenant ({PORTAL}), then re-run the script to confirm.", ""]
    if not manual:
        hidden = any(r["status"] == "unreadable_functional" for r in results)
        lines += ["Nothing to do: " + ("each required setting is enabled or, where the API cannot read it, proven "
                                       "to work (value unknown, not reported as enabled)." if hidden
                                       else "every required setting is enabled."), ""]
    for r in manual:
        lines += [f"- [ ] **{r['label']}** - `{'`, `'.join(r['names'])}`",
                  f"  - Portal title: \"{r['portal_title']}\"",
                  "  - Set to Enabled for the entire organization (or a group containing the admin and Jana), Apply.",
                  f"  - Why manual: {r['reason']}"]
    lines += ["", "## Resolved (no action)", ""]
    lines += [f"- {r['label']}: {r['status']}" + (f" - {r['reason']}" if r["status"] == "unreadable_functional" else "")
              for r in results if _ok(r["status"])]
    return "\n".join(lines) + "\n"


def make_client() -> FabricClient:
    s = load_settings(load_environment(Path.cwd()))
    verify_target(current_account(s.azure_config_dir))
    return FabricClient(lambda resource: az_token(resource or FABRIC_RESOURCE, s.azure_config_dir))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action", nargs="?", choices=["status", "apply"], default="status")
    ap.add_argument("--checklist", type=Path, help="write the manual M3 checklist to this file")
    args = ap.parse_args(argv)
    try:
        client = make_client()
        ev = data_agent_evidence(client)
        results = apply_settings(client, write=args.action == "apply", evidence={"data_agent": ev} if ev else None)
    except (ConfigError, FabricError) as e:
        print(f"fabric settings refused: {e}", file=sys.stderr)
        return 2
    for r in results:
        print(f"{r['status']:18} {r['label']} ({', '.join(r['names'])})" + (f" - {r['reason']}" if r["reason"] else ""))
    if args.checklist:
        args.checklist.parent.mkdir(parents=True, exist_ok=True)
        args.checklist.write_text(render_checklist(results), encoding="utf-8")
    print(json.dumps({r["key"]: r["status"] for r in results}))
    return 0 if all(_ok(r["status"]) for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
