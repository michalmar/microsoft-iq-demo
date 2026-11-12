"""azd preprovision guard: refuse anything but the demo tenant/subscription and seed azd env values."""
from __future__ import annotations

import subprocess
import sys

from miq_demo.config import ConfigError, SUBSCRIPTION_ID, az_env, current_account, load_environment, load_settings, verify_target
from pathlib import Path


def _azd_set(key: str, value: str) -> None:
    subprocess.run(["azd", "env", "set", key, value], check=True, env=az_env(), capture_output=True)


def _signed_in_object_id() -> str:
    return subprocess.run(["az", "ad", "signed-in-user", "show", "--query", "id", "-o", "tsv"],
                          check=True, capture_output=True, text=True, env=az_env()).stdout.strip()


def main() -> int:
    try:
        env = load_environment(Path.cwd())
        load_settings(env)
        account = current_account(env.get("AZURE_CONFIG_DIR"))
        verify_target(account)
        _azd_set("AZURE_SUBSCRIPTION_ID", SUBSCRIPTION_ID)
        _azd_set("AZURE_LOCATION", "swedencentral")
        _azd_set("MIQ_FABRIC_ADMIN", account["user"]["name"])
        _azd_set("AZURE_PRINCIPAL_ID", _signed_in_object_id())
    except (ConfigError, subprocess.CalledProcessError) as e:
        print(f"preflight refused: {e}", file=sys.stderr)
        return 2
    print("preflight ok: demo tenant/subscription verified")
    return 0


if __name__ == "__main__":
    sys.exit(main())
