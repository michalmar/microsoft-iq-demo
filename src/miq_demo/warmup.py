"""Warm-up: call the published Fabric data agent and the Foundry IQ knowledge base once each, so first-call
latency does not hit the live demo.

The endpoint is read from the deployed ``fabric-data-agent`` project connection (operator profile) and called
directly over MCP with a token for the connection's audience from the caller's profile (default: operator;
``--azure-config-dir ~/.azure-365-jana --as-user jana…`` warms it as Jana). Exactly one call, no retries.
The knowledge base (#10) is called over its MCP endpoint, read from the ``foundry-iq-kb`` connection, with an
operator token: in the demo the project managed identity calls it, not the user, so Jana's profile has no
Search role. Success means an answer came back; story facts are checked by the smoke test, not here.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import urllib.error
from collections.abc import Callable
from pathlib import Path

from miq_demo.config import ConfigError, current_account, load_environment, load_settings, verify_target
from miq_demo.connections import (FABRIC_CONNECTION, KB_CONNECTION, POWERBI_AUDIENCE, arm_connections,
                                  connection_target)
from miq_demo.fabric_client import FabricError, az_token
from miq_demo.fabric_iq import QUESTION, ask_mcp
from miq_demo.knowledge import CHECK_QUESTION, SEARCH_RESOURCE


def warm_up(url: str, token: str, ask: Callable[[str, str, str], str] = ask_mcp,
            question: str = QUESTION) -> dict:
    started = time.monotonic()
    try:
        text = ask(url, token, question)
    except (FabricError, urllib.error.URLError, OSError) as e:
        return {"ok": False, "seconds": round(time.monotonic() - started, 1), "error": str(e)[:800]}
    seconds = round(time.monotonic() - started, 1)
    if not text.strip():
        return {"ok": False, "seconds": seconds, "error": "the MCP tool returned an empty answer"}
    return {"ok": True, "seconds": seconds, "answer_chars": len(text)}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Call the Fabric data agent and the knowledge base once (warm-up).")
    p.add_argument("--azure-config-dir", help="az CLI profile of the Fabric caller (default: operator profile)")
    p.add_argument("--as-user", help="UPN the caller profile must be signed in as; refused otherwise")
    p.add_argument("--only", choices=("fabric", "foundry_iq"), help="warm up just one endpoint")
    args = p.parse_args(argv)
    calls = []
    try:
        settings = load_settings(load_environment(Path.cwd()))
        operator = current_account(settings.azure_config_dir)
        verify_target(operator)
        arm = arm_connections(settings)
        if args.only in (None, "fabric"):
            caller_dir = args.azure_config_dir or settings.azure_config_dir
            caller = current_account(caller_dir)
            verify_target(caller, expected_user=args.as_user)
            calls.append((FABRIC_CONNECTION, caller["user"]["name"], connection_target(arm, FABRIC_CONNECTION),
                          az_token(POWERBI_AUDIENCE, caller_dir), QUESTION))
        if args.only in (None, "foundry_iq"):
            calls.append((KB_CONNECTION, operator["user"]["name"], connection_target(arm, KB_CONNECTION),
                          az_token(SEARCH_RESOURCE, settings.azure_config_dir), CHECK_QUESTION))
    except (ConfigError, subprocess.CalledProcessError) as e:
        print(f"warm-up refused: {e}", file=sys.stderr)
        return 2
    ok = True
    for connection, who, url, token, question in calls:
        result = {"connection": connection, "as": who, **warm_up(url, token, question=question)}
        ok &= result["ok"]
        print(json.dumps(result, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
