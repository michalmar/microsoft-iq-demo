"""#5 spike: Work IQ MCP through a UserEntraToken project connection, called as a real user.

Creates a throwaway connection + prompt agent (names prefixed ``spike5-``), sends one Work IQ
question through the Foundry Responses API with the caller's delegated token, diagnoses the
outcome from the response items, and always deletes the throwaway resources it created.
Findings: docs/spike-workiq-passthrough.md.
"""
from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import quote

from miq_demo.foundry import FoundryClient, FoundryError, Transport, urllib_transport

WORKIQ_AUDIENCE = "fdcc1f02-fc51-4226-8753-f668596af7f7"
WORKIQ_MCP_URL = "https://workiq.svc.cloud.microsoft/mcp"
ARM_CONNECTIONS_API = "2025-06-01"
SPIKE_PREFIX = "spike5-"
SPIKE_INSTRUCTIONS = ("You are a diagnostic agent. Always call the Work IQ tool to answer. "
                      "Report exactly what the tool returned, including any error text verbatim.")

ADVICE = {
    "data": "Work IQ returned data: UserEntraToken passthrough works for this caller.",
    "billing_policy_missing": (
        "Delegated token + consent worked (tools listed, call reached Work IQ), but the tenant has no "
        "Copilot Credits usage-based billing policy covering the Work IQ API. An admin must enable "
        "usage-based billing (M365 admin center > Copilot > Cost management) and assign the caller."
    ),
    "consent_required": "Work IQ asked for user consent: M2 (Jana's interactive first sign-in + consent) is required.",
    "tool_auth_failed": "Foundry could not authenticate to the Work IQ MCP server (token exchange/consent).",
    "no_tool_call": "The agent did not call Work IQ; nothing about passthrough was proven.",
    "tool_error": "Work IQ was called but returned an unclassified error; see detail.",
}

_UPN = re.compile(r'"(?:userPrincipalName|mail)"\s*:\s*"([^"]+@[^"]+)"')


@dataclass
class WorkIqDiagnosis:
    outcome: str
    detail: str = ""
    tools_listed: list[str] = field(default_factory=list)
    calls: list[tuple[str, str]] = field(default_factory=list)
    identity: str | None = None

    @property
    def advice(self) -> str:
        return ADVICE[self.outcome]


def _error_text(item: dict) -> str:
    err = item.get("error")
    if not err:
        return ""
    return err.get("message", "") if isinstance(err, dict) else str(err)


def diagnose_workiq_response(response: dict[str, Any]) -> WorkIqDiagnosis:
    items = response.get("output") or []
    listed: list[str] = []
    for item in items:
        if item.get("type") == "mcp_list_tools":
            if _error_text(item) and not item.get("tools"):
                return WorkIqDiagnosis("tool_auth_failed", _error_text(item))
            listed += [t.get("name") for t in item.get("tools") or []]
    calls = [i for i in items if i.get("type") == "mcp_call"]
    if not calls:
        return WorkIqDiagnosis("no_tool_call", "", listed)
    evidence = [(c.get("name", ""), (c.get("output") or _error_text(c) or "").strip()) for c in calls]
    blob = "\n".join(text for _, text in evidence)
    d = WorkIqDiagnosis("tool_error", blob[:2000], listed, evidence)
    if "CONSENT_REQUIRED" in blob or "consent" in blob.lower():
        d.outcome = "consent_required"
    elif "billing policy" in blob.lower():
        d.outcome = "billing_policy_missing"
    elif not any(_error_text(c) for c in calls) and any(c.get("output") for c in calls):
        upn = _UPN.search(blob)
        d.outcome, d.identity = "data", upn.group(1) if upn else None
    return d


def workiq_connection_properties() -> dict[str, Any]:
    """ARM project-connection properties for Work IQ with per-user (OBO) passthrough."""
    return {"authType": "UserEntraToken", "audience": WORKIQ_AUDIENCE, "group": "GenericProtocol",
            "category": "RemoteTool", "target": WORKIQ_MCP_URL, "metadata": {"type": "custom_MCP"}}


def workiq_tool(connection: str) -> dict[str, Any]:
    return {"type": "mcp", "server_label": "workiq", "server_url": WORKIQ_MCP_URL,
            "project_connection_id": connection, "require_approval": "never"}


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
        if status >= 300 and not (method == "DELETE" and status == 404):
            raise FoundryError(status, payload, f"{method} connection {name}")
        return payload

    def put(self, name: str, properties: dict[str, Any]) -> Any:
        return self._call("PUT", name, {"properties": properties})

    def delete(self, name: str) -> None:
        self._call("DELETE", name, None)


def run_spike(arm: ArmConnections, admin: FoundryClient, user: FoundryClient, name: str, question: str,
              model: str) -> WorkIqDiagnosis:
    """Create throwaway connection+agent as admin, ask as ``user``, diagnose, always clean up."""
    if not name.startswith(SPIKE_PREFIX):
        raise ValueError(f"{name!r}: spike resources must be named {SPIKE_PREFIX}*")
    try:
        arm.put(name, workiq_connection_properties())
        admin.create_agent(name, {"kind": "prompt", "model": model, "instructions": SPIKE_INSTRUCTIONS,
                                  "tools": [workiq_tool(name)]})
        return diagnose_workiq_response(user.create_response(name, question))
    finally:
        admin.delete_agent(name)
        arm.delete(name)


def main(argv: list[str] | None = None) -> int:
    import argparse
    import sys
    from pathlib import Path

    from miq_demo.config import (ConfigError, current_account, load_environment,
                                 load_settings, verify_target)
    from miq_demo.foundry import az_cli_token

    p = argparse.ArgumentParser(description="#5 spike: Work IQ via UserEntraToken, called as a real user.")
    p.add_argument("--azure-config-dir", help="az CLI profile of the caller (e.g. Jana); default: operator")
    p.add_argument("--as-user", help="UPN the caller profile must be signed in as; refused otherwise")
    p.add_argument("--name", default="spike5-workiq")
    p.add_argument("--question", default="Use Work IQ to fetch my profile (display name, UPN) and my calendar "
                                         "events for the next 7 days.")
    p.add_argument("--save", help="write the raw Responses payload + diagnosis to this JSON file")
    args = p.parse_args(argv)
    try:
        settings = load_settings(load_environment(Path.cwd()))
        verify_target(current_account(settings.azure_config_dir))
        caller_dir = args.azure_config_dir or settings.azure_config_dir
        caller = current_account(caller_dir)
        verify_target(caller, expected_user=args.as_user)
        if not settings.project_endpoint:
            raise ConfigError("AZURE_AI_PROJECT_ENDPOINT missing: run `azd up` (infra) first")
    except ConfigError as e:
        print(f"spike refused: {e}", file=sys.stderr)
        return 2
    account = settings.project_endpoint.split("//", 1)[1].split(".", 1)[0]
    project = settings.project_endpoint.rsplit("/", 1)[1]
    arm = ArmConnections(
        f"https://management.azure.com/subscriptions/{settings.subscription_id}/resourceGroups/"
        f"{settings.resource_group}/providers/Microsoft.CognitiveServices/accounts/{account}/projects/{project}",
        az_cli_token(settings.azure_config_dir, "https://management.azure.com"))
    admin = FoundryClient(settings.project_endpoint, az_cli_token(settings.azure_config_dir))
    captured: dict[str, Any] = {}

    def capturing(method: str, url: str, headers: dict[str, str], body: bytes | None) -> tuple[int, Any]:
        status, payload = urllib_transport(method, url, headers, body)
        if url.split("?")[0].endswith("/responses"):
            captured["response"] = payload
        return status, payload

    user = FoundryClient(settings.project_endpoint, az_cli_token(caller_dir), transport=capturing)
    d = run_spike(arm, admin, user, args.name, args.question, settings.chat_model)
    summary = {"caller": caller["user"]["name"], "outcome": d.outcome, "identity": d.identity,
               "tools_listed": d.tools_listed, "calls": d.calls, "advice": d.advice}
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    if args.save:
        Path(args.save).write_text(json.dumps(dict(summary, response=captured.get("response")),
                                              ensure_ascii=False, indent=1), encoding="utf-8")
    return 0 if d.outcome == "data" else 1


if __name__ == "__main__":
    raise SystemExit(main())
