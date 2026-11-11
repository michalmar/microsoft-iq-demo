"""Warm-up: call the published Fabric data agent once, so first-call latency does not hit the live demo.

The endpoint is read from the deployed ``fabric-data-agent`` project connection (operator profile) and called
directly over MCP with a token for the connection's audience from the caller's profile (default: operator;
``--azure-config-dir ~/.azure-365-jana --as-user jana…`` warms it as Jana). Exactly one call, no retries.
Success means the agent returned an answer; story facts are checked by the smoke test, not here.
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
from miq_demo.connections import FABRIC_CONNECTION, POWERBI_AUDIENCE, arm_connections, connection_target
from miq_demo.fabric_client import FabricError, az_token
from miq_demo.fabric_iq import QUESTION, ask_mcp


def warm_up(url: str, token: str, ask: Callable[[str, str, str], str] = ask_mcp,
            question: str = QUESTION) -> dict:
    started = time.monotonic()
    try:
        text = ask(url, token, question)
    except (FabricError, urllib.error.URLError, OSError) as e:
        return {"ok": False, "seconds": round(time.monotonic() - started, 1), "error": str(e)[:800]}
    seconds = round(time.monotonic() - started, 1)
    if not text.strip():
        return {"ok": False, "seconds": seconds, "error": "data agent returned an empty answer"}
    return {"ok": True, "seconds": seconds, "answer_chars": len(text)}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Call the Fabric data agent once (warm-up).")
    p.add_argument("--azure-config-dir", help="az CLI profile of the caller (default: operator profile)")
    p.add_argument("--as-user", help="UPN the caller profile must be signed in as; refused otherwise")
    args = p.parse_args(argv)
    try:
        settings = load_settings(load_environment(Path.cwd()))
        verify_target(current_account(settings.azure_config_dir))
        caller_dir = args.azure_config_dir or settings.azure_config_dir
        caller = current_account(caller_dir)
        verify_target(caller, expected_user=args.as_user)
        url = connection_target(arm_connections(settings), FABRIC_CONNECTION)
        token = az_token(POWERBI_AUDIENCE, caller_dir)
    except (ConfigError, subprocess.CalledProcessError) as e:
        print(f"warm-up refused: {e}", file=sys.stderr)
        return 2
    result = {"connection": FABRIC_CONNECTION, "as": caller["user"]["name"], **warm_up(url, token)}
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
