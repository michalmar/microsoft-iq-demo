"""Operational settings pinned to the demo tenant.

Values come from the azd environment (``azd env get-values``), then gitignored local
``.env`` files, then the process environment (later sources win). Every live write must
call :func:`verify_target` with the *current* ``az account show`` output first.
"""
from __future__ import annotations

import json
import os
import subprocess
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

TENANT_ID = "a7b1484c-f66a-496a-b1cf-35631a50396c"
TENANT_DOMAIN = "MngEnvMCAP372348.onmicrosoft.com"
SUBSCRIPTION_ID = "7bc68c68-f434-49ad-ab3e-b883ec39da86"
RESOURCE_GROUP = "rg-microsoft-iq-demo"
LOCATION = "swedencentral"
AZURE_CONFIG_DIR = str(Path.home() / ".azure-365")

CHAT_MODEL_PRIMARY = "gpt-5.5"
CHAT_MODEL_OPT_IN = "gpt-6.1-sol"  # explicit opt-in only: failed karel-v4 in docs/evidence/issue-13-run5
CHAT_MODEL_FALLBACK = "gpt-5.4-mini"
CHAT_MODELS = (CHAT_MODEL_PRIMARY, CHAT_MODEL_OPT_IN, CHAT_MODEL_FALLBACK)

# Web tool for v3+: Foundry's built-in Web search (Bing) until the Web IQ key (manual step M1, #16) is in the azd env.
WEB_PROVIDERS = ("bing", "webiq")
WEB_PROVIDER_DEFAULT = "bing"
WEBIQ_KEY_VARIABLE = "WEBIQ_API_KEY"

PINNED = {
    "AZURE_TENANT_ID": TENANT_ID,
    "AZURE_SUBSCRIPTION_ID": SUBSCRIPTION_ID,
    "AZURE_RESOURCE_GROUP": RESOURCE_GROUP,
    "AZURE_LOCATION": LOCATION,
}


class ConfigError(RuntimeError):
    pass


@dataclass(frozen=True)
class Settings:
    chat_model: str
    project_endpoint: str = ""
    fabric_capacity_name: str = ""
    tenant_id: str = TENANT_ID
    subscription_id: str = SUBSCRIPTION_ID
    resource_group: str = RESOURCE_GROUP
    location: str = LOCATION
    azure_config_dir: str = AZURE_CONFIG_DIR
    web_provider: str = WEB_PROVIDER_DEFAULT


def load_settings(env: Mapping[str, str]) -> Settings:
    for key, expected in PINNED.items():
        value = env.get(key)
        if value and value.lower() != expected.lower():
            raise ConfigError(f"{key}={value!r} is outside the demo scope; only {expected!r} is allowed")
    chat_model = env.get("MIQ_CHAT_MODEL") or CHAT_MODEL_PRIMARY
    if chat_model not in CHAT_MODELS:
        raise ConfigError(f"MIQ_CHAT_MODEL={chat_model!r} is not deployed; allowed: {', '.join(CHAT_MODELS)}")
    web_provider = (env.get("WEB_PROVIDER") or WEB_PROVIDER_DEFAULT).lower()
    if web_provider not in WEB_PROVIDERS:
        raise ConfigError(f"WEB_PROVIDER={web_provider!r} is unknown; allowed: {', '.join(WEB_PROVIDERS)}")
    return Settings(
        chat_model=chat_model,
        web_provider=web_provider,
        project_endpoint=env.get("AZURE_AI_PROJECT_ENDPOINT", "").rstrip("/"),
        fabric_capacity_name=env.get("FABRIC_CAPACITY_NAME", ""),
        azure_config_dir=env.get("AZURE_CONFIG_DIR") or AZURE_CONFIG_DIR,
    )


def verify_target(account: Mapping, expected_user: str | None = None) -> None:
    """Refuse anything but the demo tenant/subscription and an identity from the demo domain."""
    if str(account.get("tenantId", "")).lower() != TENANT_ID:
        raise ConfigError(f"tenant {account.get('tenantId')!r} is not the demo tenant {TENANT_ID}")
    if str(account.get("id", "")).lower() != SUBSCRIPTION_ID:
        raise ConfigError(f"subscription {account.get('id')!r} is not the demo subscription {SUBSCRIPTION_ID}")
    user = str((account.get("user") or {}).get("name", ""))
    if not user.lower().endswith("@" + TENANT_DOMAIN.lower()):
        raise ConfigError(f"identity {user!r} is not from {TENANT_DOMAIN}")
    if expected_user and user.lower() != expected_user.lower():
        raise ConfigError(f"identity {user!r} is not the expected {expected_user!r}")


def parse_dotenv(text: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.removeprefix("export ").partition("=")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[key.strip()] = value
    return values


def az_env(config_dir: str | None = None) -> dict[str, str]:
    """Process environment for az/azd subprocesses: always the demo config dirs."""
    env = dict(os.environ)
    env["AZURE_CONFIG_DIR"] = config_dir or env.get("AZURE_CONFIG_DIR") or AZURE_CONFIG_DIR
    env.setdefault("AZD_CONFIG_DIR", str(Path.home() / ".azd-365"))
    return env


def current_account(config_dir: str | None = None) -> dict:
    out = subprocess.run(
        ["az", "account", "show", "--subscription", SUBSCRIPTION_ID, "-o", "json"],
        check=True, capture_output=True, text=True, env=az_env(config_dir),
    ).stdout
    return json.loads(out)


def load_environment(root: Path, extra_files: Iterable[str] = (".env",)) -> dict[str, str]:
    env: dict[str, str] = {}
    try:
        out = subprocess.run(["azd", "env", "get-values"], cwd=root, capture_output=True,
                             text=True, env=az_env(), check=True).stdout
        env.update(parse_dotenv(out))
    except (OSError, subprocess.CalledProcessError):
        pass
    for name in extra_files:
        path = root / name
        if path.is_file():
            env.update(parse_dotenv(path.read_text(encoding="utf-8")))
    env.update({k: v for k, v in os.environ.items() if k.startswith(("MIQ_", "AZURE_", "FABRIC_", "WEB_", "WEBIQ_"))})
    return env
