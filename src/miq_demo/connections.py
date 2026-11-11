"""Connections stage: Foundry project connections that karel-v1+ reference by name (#8 Fabric, #10 Foundry IQ).

The Fabric data agent's published MCP endpoint is registered as a ``UserEntraToken`` RemoteTool connection,
the pattern proven for Work IQ in spike #5: Foundry exchanges the *caller's* token on-behalf-of for the
connection audience, so data-agent queries run as the user calling the Responses API (e.g. Jana).
The audience is the Power BI API (spec #1 connection table; same body as the BRK240 reference).

The Foundry IQ knowledge base MCP endpoint (#10) is a ``ProjectManagedIdentity`` RemoteTool connection: the
project's managed identity (Search Index Data Reader, granted by ``miq_demo.knowledge``) calls the KB, so the
KB source can be switched (SharePoint <-> pushed index) behind the same endpoint without touching the agents.

The Web IQ MCP endpoint (#11) is a ``CustomKeys`` RemoteTool connection: Foundry injects the stored ``x-apikey``
header when karel-v3+ call it (BRK240 ``seed-connections.ps1`` shape). It is created only when ``WEBIQ_API_KEY``
is in the azd env (manual step M1, #16); the key is sent to ARM only and never printed. Until then
``WEB_PROVIDER=bing`` gives v3+ Foundry's built-in Web search tool, which needs no connection.

The Work IQ MCP endpoint (#13, proven in spike #5) is a ``UserEntraToken`` RemoteTool connection for the Work IQ
audience: karel-v4 reads the calling user's (Jana's) mail, chats and calendar on her behalf. Its tool exposes only
``do_action``/``get_schema``/``fetch``, and every ``do_action`` (which can send mail, invitations or chat messages)
waits for an explicit approval response, which the smoke test always denies (docs/work-iq.md).

Run (operator profile): ``python -m miq_demo.connections``. Idempotent: an identical connection is left alone.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from miq_demo.config import WEBIQ_KEY_VARIABLE, ConfigError, Settings, current_account, load_environment, load_settings, verify_target
from miq_demo.fabric_client import FabricClient, az_token
from miq_demo.fabric_iq import AGENT_NAME, mcp_url
from miq_demo.fabric_provision import WORKSPACE_NAME
from miq_demo.foundry import ARM_RESOURCE, ArmConnections, az_cli_token, project_arm_id
from miq_demo.knowledge import SEARCH_AUDIENCE, mcp_endpoint
from miq_demo.spike_workiq import WORKIQ_AUDIENCE, WORKIQ_MCP_URL

FABRIC_CONNECTION = "fabric-data-agent"
FABRIC_SERVER_LABEL = "fabric"
POWERBI_AUDIENCE = "https://analysis.windows.net/powerbi/api"
KB_CONNECTION = "foundry-iq-kb"
KB_SERVER_LABEL = "foundry_iq"
KB_TOOL = "knowledge_base_retrieve"
WEBIQ_CONNECTION = "web-iq"
WEBIQ_MCP = "https://api.microsoft.ai/v3/mcp"
WEB_SERVER_LABEL = "web"
WORKIQ_CONNECTION = "work-iq"
WORKIQ_SERVER_LABEL = "work_iq"
WORKIQ_TOOLS = ("do_action", "get_schema", "fetch")
WORKIQ_GATED = ("do_action",)
COMPARED = ("authType", "audience", "category", "group", "target")


def fabric_connection_properties(target: str) -> dict[str, Any]:
    """ARM properties: Fabric data-agent MCP with per-user (OBO) passthrough."""
    return {"authType": "UserEntraToken", "audience": POWERBI_AUDIENCE, "group": "GenericProtocol",
            "category": "RemoteTool", "target": target, "metadata": {"type": "custom_MCP"}}


def fabric_tool(target: str, connection: str = FABRIC_CONNECTION) -> dict[str, Any]:
    """Prompt-agent MCP tool; ``server_label`` is the ladder name the smoke test checks traces against."""
    return {"type": "mcp", "server_label": FABRIC_SERVER_LABEL, "server_url": target,
            "project_connection_id": connection, "require_approval": "never"}


def kb_connection_properties(target: str) -> dict[str, Any]:
    """ARM properties: Foundry IQ knowledge base MCP, called with the project managed identity."""
    return {"authType": "ProjectManagedIdentity", "audience": SEARCH_AUDIENCE, "group": "GenericProtocol",
            "category": "RemoteTool", "target": target, "isSharedToAll": True, "metadata": {"ApiType": "Azure"}}


def kb_tool(target: str, connection: str = KB_CONNECTION) -> dict[str, Any]:
    return {"type": "mcp", "server_label": KB_SERVER_LABEL, "server_url": target,
            "project_connection_id": connection, "require_approval": "never", "allowed_tools": {"tool_names": [KB_TOOL]}}


def webiq_connection_properties(api_key: str) -> dict[str, Any]:
    """ARM properties: Web IQ MCP; ARM stores the key as a secret and never returns it on GET."""
    return {"authType": "CustomKeys", "group": "GenericProtocol", "category": "RemoteTool", "target": WEBIQ_MCP,
            "metadata": {"type": "custom_MCP"}, "credentials": {"keys": {"x-apikey": api_key}}}


def wanted_web_connection(env: dict[str, str]) -> tuple[str, dict[str, Any]] | None:
    """The Web IQ connection, only when its key is in the env (M1 done); otherwise None (v3 uses Bing)."""
    key = (env.get(WEBIQ_KEY_VARIABLE) or "").strip()
    return (WEBIQ_CONNECTION, webiq_connection_properties(key)) if key else None


def webiq_tool(target: str, connection: str = WEBIQ_CONNECTION) -> dict[str, Any]:
    return {"type": "mcp", "server_label": WEB_SERVER_LABEL, "server_url": target,
            "project_connection_id": connection, "require_approval": "never"}


def web_search_tool(city: str) -> dict[str, Any]:
    """Foundry's built-in Web search (Grounding with Bing), managed: no project connection or Bing resource.

    ``search_context_size=low`` keeps each search's context small: v3 makes many fast searches per answer,
    which stack model turns into one minute of the chat deployment's token quota (see docs/web-grounding.md).
    """
    return {"type": "web_search", "search_context_size": "low",
            "user_location": {"type": "approximate", "country": "CZ", "city": city, "timezone": "Europe/Prague"}}


def workiq_connection_properties() -> dict[str, Any]:
    """ARM properties: Work IQ MCP with per-user (OBO) passthrough for the Work IQ audience (spike #5)."""
    return {"authType": "UserEntraToken", "audience": WORKIQ_AUDIENCE, "group": "GenericProtocol",
            "category": "RemoteTool", "target": WORKIQ_MCP_URL, "metadata": {"type": "custom_MCP"}}


def workiq_tool(target: str, connection: str = WORKIQ_CONNECTION) -> dict[str, Any]:
    """Work IQ MCP limited to ``WORKIQ_TOOLS``; ``do_action`` always stops for an approval response."""
    return {"type": "mcp", "server_label": WORKIQ_SERVER_LABEL, "server_url": target,
            "project_connection_id": connection, "allowed_tools": {"tool_names": list(WORKIQ_TOOLS)},
            "require_approval": {"always": {"tool_names": list(WORKIQ_GATED)},
                                 "never": {"tool_names": [t for t in WORKIQ_TOOLS if t not in WORKIQ_GATED]}}}


def _same(current: dict | None, wanted: dict[str, Any]) -> bool:
    props = (current or {}).get("properties") or {}
    meta = props.get("metadata") or {}
    return (current is not None and all(str(props.get(k) or "").lower() == str(wanted.get(k) or "").lower() for k in COMPARED)
            and all(meta.get(k) == v for k, v in wanted["metadata"].items()))


def upsert_connection(arm: ArmConnections, name: str, properties: dict[str, Any], force: bool = False) -> str:
    """``force`` re-sends an unchanged connection, e.g. to rotate a key ARM does not return for comparison."""
    current = arm.get(name)
    if not force and _same(current, properties):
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
    p = argparse.ArgumentParser(description="Create/update the Fabric, Foundry IQ, Web IQ and Work IQ project connections "
                                            "(idempotent).")
    p.add_argument("--only", choices=("fabric", "foundry_iq", "web", "work_iq"), help="upsert just one connection")
    p.add_argument("--rotate-web-key", action="store_true",
                   help="re-send the Web IQ connection so a changed WEBIQ_API_KEY reaches ARM")
    args = p.parse_args(argv)
    try:
        env = load_environment(Path.cwd())
        settings = load_settings(env)
        verify_target(current_account(settings.azure_config_dir))
        arm = arm_connections(settings)
        wanted: list[tuple[str, dict[str, Any]]] = []
        if args.only in (None, "fabric"):
            fabric = FabricClient(lambda resource: az_token(resource, settings.azure_config_dir))
            wanted.append((FABRIC_CONNECTION, fabric_connection_properties(resolve_fabric_mcp(env, fabric))))
        if args.only in (None, "foundry_iq"):
            search = env.get("AZURE_AI_SEARCH_ENDPOINT")
            if not search:
                raise ConfigError("AZURE_AI_SEARCH_ENDPOINT missing: run `azd provision` first")
            wanted.append((KB_CONNECTION, kb_connection_properties(mcp_endpoint(search))))
        skipped: list[dict[str, str]] = []
        if args.only in (None, "web"):
            web = wanted_web_connection(env)
            if web:
                wanted.append(web)
            else:
                skipped.append({"connection": WEBIQ_CONNECTION, "result": "skipped",
                                "reason": f"{WEBIQ_KEY_VARIABLE} is not in the azd env (manual step M1, #16); "
                                          "v3+ use WEB_PROVIDER=bing (built-in Web search, no connection)"})
        if args.only in (None, "work_iq"):
            wanted.append((WORKIQ_CONNECTION, workiq_connection_properties()))
        results = [(name, props, upsert_connection(arm, name, props, force=args.rotate_web_key and
                                                   name == WEBIQ_CONNECTION)) for name, props in wanted]
    except ConfigError as e:
        print(f"connections stage refused: {e}", file=sys.stderr)
        return 2
    for name, props, result in results:  # never the credentials
        print(json.dumps({"connection": name, "authType": props["authType"], "audience": props.get("audience"),
                          "target": props["target"], "result": result}))
    for line in skipped:
        print(json.dumps(line))
    return 0


if __name__ == "__main__":
    sys.exit(main())
