"""Agents stage: create or update karel-vN prompt agents idempotently."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from miq_demo.agent_definition import AGENT_VERSIONS, agent_name, build_agent_definition
from miq_demo.config import ConfigError, current_account, load_environment, load_settings, verify_target
from miq_demo.foundry import FoundryClient, az_cli_token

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
        for v in args.versions:
            result = upsert_agent(client, agent_name(v), build_agent_definition(v, settings))
            print(json.dumps({"agent": agent_name(v), "model": settings.chat_model, "result": result}))
    except ConfigError as e:
        print(f"agents stage refused: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
