"""Minimal Foundry project data-plane client (agents + Responses), stdlib only.

Endpoints follow the documented Foundry (new) REST surface, ``api-version=v1``:
https://learn.microsoft.com/azure/foundry/agents/quickstarts/prompt-agent?pivots=rest-api
"""
from __future__ import annotations

import json
import subprocess
import urllib.error
import urllib.request
from collections.abc import Callable
from typing import Any
from urllib.parse import quote

from miq_demo.config import az_env

API_VERSION = "v1"
AI_RESOURCE = "https://ai.azure.com"
ARM_RESOURCE = "https://management.azure.com"
ARM_CONNECTIONS_API = "2025-06-01"

Transport = Callable[[str, str, dict[str, str], bytes | None], tuple[int, Any]]


class FoundryError(RuntimeError):
    def __init__(self, status: int, payload: Any, what: str):
        super().__init__(f"{what} failed: HTTP {status}: {json.dumps(payload, ensure_ascii=False)[:800]}")
        self.status = status
        self.payload = payload


def urllib_transport(method: str, url: str, headers: dict[str, str], body: bytes | None,
                     timeout: float = 300) -> tuple[int, Any]:
    req = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            status = resp.status
    except urllib.error.HTTPError as e:
        raw = e.read()
        status = e.code
    try:
        return status, json.loads(raw) if raw else None
    except json.JSONDecodeError:
        return status, {"raw": raw.decode("utf-8", "replace")[:2000]}


def az_cli_token(config_dir: str | None = None, resource: str = AI_RESOURCE) -> Callable[[], str]:
    """Token provider backed by the az CLI profile in ``config_dir`` (no secret is stored)."""
    def get() -> str:
        return subprocess.run(
            ["az", "account", "get-access-token", "--resource", resource, "--query", "accessToken", "-o", "tsv"],
            check=True, capture_output=True, text=True, env=az_env(config_dir),
        ).stdout.strip()
    return get


class FoundryClient:
    def __init__(self, project_endpoint: str, token: Callable[[], str], transport: Transport = urllib_transport):
        self.endpoint = project_endpoint.rstrip("/")
        self._token = token
        self._transport = transport

    def _call(self, method: str, path: str, body: dict | None, what: str, ok_404: bool = False) -> Any:
        headers = {"Authorization": f"Bearer {self._token()}", "Content-Type": "application/json"}
        data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
        status, payload = self._transport(method, f"{self.endpoint}{path}?api-version={API_VERSION}", headers, data)
        if ok_404 and status == 404:
            return None
        if status >= 300:
            raise FoundryError(status, payload, what)
        return payload

    def get_agent(self, name: str) -> dict | None:
        return self._call("GET", f"/agents/{quote(name)}", None, f"get agent {name}", ok_404=True)

    def create_agent(self, name: str, definition: dict) -> dict:
        return self._call("POST", "/agents", {"name": name, "definition": definition}, f"create agent {name}")

    def create_agent_version(self, name: str, definition: dict) -> dict:
        return self._call("POST", f"/agents/{quote(name)}/versions", {"definition": definition},
                          f"create version of {name}")

    def delete_agent(self, name: str) -> None:
        self._call("DELETE", f"/agents/{quote(name)}", None, f"delete agent {name}", ok_404=True)

    def create_response(self, agent: str, text: str) -> dict:
        body = {"input": [{"role": "user", "content": text}]}
        return self._call("POST", f"/agents/{quote(agent)}/endpoint/protocols/openai/responses", body,
                          f"responses call to {agent}")


def project_arm_id(settings: Any) -> str:
    """ARM id of the Foundry project behind ``settings.project_endpoint`` (account/project parsed from it)."""
    account = settings.project_endpoint.split("//", 1)[1].split(".", 1)[0]
    project = settings.project_endpoint.rsplit("/", 1)[1]
    return (f"{ARM_RESOURCE}/subscriptions/{settings.subscription_id}/resourceGroups/{settings.resource_group}"
            f"/providers/Microsoft.CognitiveServices/accounts/{account}/projects/{project}")


class ArmConnections:
    """Foundry project connections via ARM (``.../accounts/<a>/projects/<p>``)."""

    def __init__(self, project_id_url: str, token: Callable[[], str], transport: Transport = urllib_transport):
        self.base = project_id_url.rstrip("/")
        self._token = token
        self._transport = transport

    def _call(self, method: str, name: str, body: dict | None) -> Any:
        headers = {"Authorization": f"Bearer {self._token()}", "Content-Type": "application/json"}
        data = json.dumps(body).encode() if body is not None else None
        url = f"{self.base}/connections/{quote(name)}?api-version={ARM_CONNECTIONS_API}"
        status, payload = self._transport(method, url, headers, data)
        if method == "GET" and status == 404:
            return None
        if status >= 300 and not (method == "DELETE" and status == 404):
            raise FoundryError(status, payload, f"{method} connection {name}")
        return payload

    def get(self, name: str) -> dict | None:
        """Connection resource, or None when it does not exist."""
        return self._call("GET", name, None)

    def put(self, name: str, properties: dict[str, Any]) -> Any:
        return self._call("PUT", name, {"properties": properties})

    def delete(self, name: str) -> None:
        self._call("DELETE", name, None)
