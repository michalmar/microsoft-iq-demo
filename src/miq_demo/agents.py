"""Agents stage: create or update karel-vN prompt agents idempotently."""
from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from miq_demo.agent_definition import AGENT_VERSIONS, VERSION_TOOLS, agent_name, build_agent_definition
from miq_demo.config import ConfigError, current_account, load_environment, load_settings, verify_target
from miq_demo.config import WEB_PROVIDER_DEFAULT, WEBIQ_KEY_VARIABLE
from miq_demo.connections import (KB_CONNECTION, WEBIQ_CONNECTION, WORKIQ_CONNECTION, arm_connections,
                                  connection_target, fabric_tool, kb_tool, web_search_tool, webiq_tool, workiq_tool)
from miq_demo.scenario import load_scenario
from miq_demo.foundry import ArmConnections, FoundryClient, az_cli_token

COMPARED_KEYS = ("kind", "model", "instructions", "tools")


def _latest_definition(agent: dict) -> dict:
    return ((agent.get("versions") or {}).get("latest") or {}).get("definition") or {}


def upsert_agent(client: FoundryClient, name: str, definition: dict[str, Any]) -> str:
    existing = client.get_agent(name)
    if existing is None:
        client.create_agent(name, definition)
        return "created"
    current = _latest_definition(existing)
    if all(current.get(k, [] if k == "tools" else None) == definition.get(k) for k in COMPARED_KEYS):
        return "unchanged"
    client.create_agent_version(name, definition)
    return "updated"


def tool_specs(versions: list[str], arm_factory: Callable[[], ArmConnections],
               web_provider: str = WEB_PROVIDER_DEFAULT) -> dict[str, dict[str, Any]]:
    """Tool payloads for the requested versions, built from deployed connections (never invented).

    ``web_provider`` only decides the ``web`` tool: Web IQ MCP over its connection, or built-in Web search.
    """
    needed = {t for v in versions for t in VERSION_TOOLS[v]}
    specs: dict[str, dict[str, Any]] = {}
    arm = arm_factory() if needed - {"web"} or (needed and web_provider == "webiq") else None
    if "fabric" in needed:
        specs["fabric"] = fabric_tool(connection_target(arm))
    if "foundry_iq" in needed:
        specs["foundry_iq"] = kb_tool(connection_target(arm, KB_CONNECTION))
    if "web" in needed:
        if web_provider == "webiq":
            try:
                specs["web"] = webiq_tool(connection_target(arm, WEBIQ_CONNECTION))
            except ConfigError as e:
                raise ConfigError(f"WEB_PROVIDER=webiq but {e}; put {WEBIQ_KEY_VARIABLE} in the azd env and run the "
                                  "connections stage (manual step M1, #16), or use WEB_PROVIDER=bing") from e
        else:
            specs["web"] = web_search_tool(load_scenario().data["company"]["city"])
    if "work_iq" in needed:
        specs["work_iq"] = workiq_tool(connection_target(arm, WORKIQ_CONNECTION))
    return specs


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Create/update karel-vN prompt agents (idempotent).")
    p.add_argument("--versions", nargs="+", default=["v0"], choices=AGENT_VERSIONS)
    args = p.parse_args(argv)
    try:
        settings = load_settings(load_environment(Path.cwd()))
        verify_target(current_account(settings.azure_config_dir))
        if not settings.project_endpoint:
            raise ConfigError("AZURE_AI_PROJECT_ENDPOINT missing: run `azd up` (infra) first")
        client = FoundryClient(settings.project_endpoint, az_cli_token(settings.azure_config_dir))
        specs = tool_specs(args.versions, lambda: arm_connections(settings), settings.web_provider)
        for v in args.versions:
            result = upsert_agent(client, agent_name(v), build_agent_definition(v, settings, specs))
            web = {"web_provider": settings.web_provider} if "web" in VERSION_TOOLS[v] else {}
            print(json.dumps({"agent": agent_name(v), "model": settings.chat_model, **web, "result": result}))
    except ConfigError as e:
        print(f"agents stage refused: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
