"""Fabric capacity control: status | suspend | resume | scale F2/F4/F8 (demo RG only)."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path

from miq_demo.config import ConfigError, Settings, az_env, load_environment, load_settings, verify_target

API_VERSION = "2023-11-01"
SKUS = ("F2", "F4", "F8")
SETTLED = {"Active", "Paused"}

Runner = Callable[[list[str]], str]


def az_runner(config_dir: str) -> Runner:
    def run(argv: list[str]) -> str:
        return subprocess.run(argv, check=True, capture_output=True, text=True, env=az_env(config_dir)).stdout
    return run


def _url(s: Settings, suffix: str = "") -> str:
    return (f"https://management.azure.com/subscriptions/{s.subscription_id}/resourceGroups/{s.resource_group}"
            f"/providers/Microsoft.Fabric/capacities/{s.fabric_capacity_name}{suffix}?api-version={API_VERSION}")


def _status(s: Settings, run: Runner) -> dict:
    cap = json.loads(run(["az", "rest", "--method", "get", "--url", _url(s)]))
    return {"name": s.fabric_capacity_name, "state": cap["properties"]["state"], "sku": cap["sku"]["name"]}


def _wait(s: Settings, run: Runner, timeout: float, poll: float) -> dict:
    deadline = time.monotonic() + timeout
    while True:
        st = _status(s, run)
        if st["state"] in SETTLED or time.monotonic() > deadline:
            return st
        time.sleep(poll)


def control(action: str, s: Settings, run: Runner, sku: str | None = None,
            timeout: float = 600, poll: float = 10) -> dict:
    if not s.fabric_capacity_name:
        raise ConfigError("FABRIC_CAPACITY_NAME missing: run `azd up` (infra) first")
    if action == "scale" and sku not in SKUS:
        raise ConfigError(f"sku {sku!r} not allowed; use one of {', '.join(SKUS)}")
    verify_target(json.loads(run(["az", "account", "show", "--subscription", s.subscription_id, "-o", "json"])))
    st = _status(s, run)
    if action == "suspend" and st["state"] != "Paused":
        run(["az", "rest", "--method", "post", "--url", _url(s, "/suspend")])
    elif action == "resume" and st["state"] != "Active":
        run(["az", "rest", "--method", "post", "--url", _url(s, "/resume")])
    elif action == "scale" and st["sku"] != sku:
        body = json.dumps({"sku": {"name": sku, "tier": "Fabric"}})
        run(["az", "rest", "--method", "patch", "--url", _url(s), "--body", body])
    elif action not in ("status", "suspend", "resume", "scale"):
        raise ConfigError(f"unknown action {action!r}")
    return _wait(s, run, timeout, poll)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Control the demo Fabric capacity.")
    p.add_argument("action", choices=["status", "suspend", "resume", "scale"])
    p.add_argument("sku", nargs="?", choices=SKUS, help="target SKU for scale")
    args = p.parse_args(argv)
    try:
        s = load_settings(load_environment(Path.cwd()))
        print(json.dumps(control(args.action, s, az_runner(s.azure_config_dir), sku=args.sku)))
    except ConfigError as e:
        print(f"capacity refused: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
