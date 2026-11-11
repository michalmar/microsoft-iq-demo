"""Connections stage: Foundry project connections that karel-v1+ reference by name (issue #8: Fabric).

The Fabric data agent's published MCP endpoint is registered as a ``UserEntraToken`` RemoteTool connection,
the pattern proven for Work IQ in spike #5: Foundry exchanges the *caller's* token on-behalf-of for the
connection audience, so data-agent queries run as the user calling the Responses API (e.g. Jana).
The audience is the Power BI API (spec #1 connection table; same body as the BRK240 reference).

Run (operator profile): ``python -m miq_demo.connections``. Idempotent: an identical connection is left alone.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from miq_demo.config import ConfigError, Settings, current_account, load_environment, load_settings, verify_target
from miq_demo.fabric_client import FabricClient, az_token
from miq_demo.fabric_iq import AGENT_NAME, mcp_url
from miq_demo.fabric_provision import WORKSPACE_NAME
from miq_demo.foundry import ARM_RESOURCE, ArmConnections, az_cli_token, project_arm_id

FABRIC_CONNECTION = "fabric-data-agent"
FABRIC_SERVER_LABEL = "fabric"
POWERBI_AUDIENCE = "https://analysis.windows.net/powerbi/api"
COMPARED = ("authType", "audience", "category", "group", "target")


def fabric_connection_properties(target: str) -> dict[str, Any]:
    """ARM properties: Fabric data-agent MCP with per-user (OBO) passthrough."""
    return {"authType": "UserEntraToken", "audience": POWERBI_AUDIENCE, "group": "GenericProtocol",
            "category": "RemoteTool", "target": target, "metadata": {"type": "custom_MCP"}}


def fabric_tool(target: str, connection: str = FABRIC_CONNECTION) -> dict[str, Any]:
    """Prompt-agent MCP tool; ``server_label`` is the ladder name the smoke test checks traces against."""
    return {"type": "mcp", "server_label": FABRIC_SERVER_LABEL, "server_url": target,
            "project_connection_id": connection, "require_approval": "never"}


def _same(current: dict | None, wanted: dict[str, Any]) -> bool:
    props = (current or {}).get("properties") or {}
    return (current is not None and all(str(props.get(k, "")).lower() == str(wanted[k]).lower() for k in COMPARED)
            and (props.get("metadata") or {}).get("type") == wanted["metadata"]["type"])


def upsert_connection(arm: ArmConnections, name: str, properties: dict[str, Any]) -> str:
    current = arm.get(name)
    if _same(current, properties):
        return "unchanged"
    arm.put(name, properties)
    return "created" if current is None else "updated"


def connection_target(arm: ArmConnections, name: str = FABRIC_CONNECTION) -> str:
    """The MCP endpoint the agents/warm-up use: read from the deployed connection, the single source of truth."""
    current = arm.get(name)
    target = ((current or {}).get("properties") or {}).get("target")
    if not target:
        raise ConfigError(f"project connection {name!r} missing; run `python -m miq_demo.connections` first")
    return target


def resolve_fabric_mcp(env: dict[str, str], fabric: FabricClient) -> str:
    """Published data agent endpoint: explicit ids from the env, else lookup by the #7 display names (read-only)."""
    ws, agent = env.get("FABRIC_WORKSPACE_ID"), env.get("FABRIC_DATA_AGENT_ID")
    if not ws:
        ws = next((w["id"] for w in fabric.list("/workspaces") if w.get("displayName") == WORKSPACE_NAME), None)
    if ws and not agent:
        agent = next((i["id"] for i in fabric.list(f"/workspaces/{ws}/dataAgents")
                      if i.get("displayName") == AGENT_NAME), None)
    if not (ws and agent):
        raise ConfigError(f"data agent {AGENT_NAME!r} in workspace {WORKSPACE_NAME!r} not found; run miq_demo.fabric_iq (#7)")
    return mcp_url(ws, agent)


def arm_connections(settings: Settings) -> ArmConnections:
    if not settings.project_endpoint:
        raise ConfigError("AZURE_AI_PROJECT_ENDPOINT missing: run `azd up` (infra) first")
    return ArmConnections(project_arm_id(settings), az_cli_token(settings.azure_config_dir, ARM_RESOURCE))


def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description="Create/update the Fabric data-agent project connection (idempotent).").parse_args(argv)
    try:
        env = load_environment(Path.cwd())
        settings = load_settings(env)
        verify_target(current_account(settings.azure_config_dir))
        arm = arm_connections(settings)
        fabric = FabricClient(lambda resource: az_token(resource, settings.azure_config_dir))
        target = resolve_fabric_mcp(env, fabric)
        result = upsert_connection(arm, FABRIC_CONNECTION, fabric_connection_properties(target))
    except ConfigError as e:
        print(f"connections stage refused: {e}", file=sys.stderr)
        return 2
    print(json.dumps({"connection": FABRIC_CONNECTION, "authType": "UserEntraToken", "audience": POWERBI_AUDIENCE,
                      "target": target, "result": result}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
