"""One fixed, operator-verified 1:1 destination; delegated Graph only, with no retries."""
from __future__ import annotations

import http.client
import json
import os
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Literal, Protocol
from urllib.parse import quote

from miq_demo.webapp.auth import AuthError, UserSession
from miq_demo.webapp.drafts import Proposal, valid_body

SendState = Literal["ready", "sending", "sent", "rejected", "unknown"]


@dataclass(frozen=True)
class TeamsConfig:
    tenant_id: str = ""
    sender_oid: str = ""
    sender_upn: str = ""
    sender_name: str = ""
    recipient_oid: str = ""
    recipient_upn: str = ""
    recipient_name: str = ""
    chat_id: str = ""
    chat_verified: bool = False

    @classmethod
    def from_env(cls) -> TeamsConfig:
        return cls(
            tenant_id=os.environ.get("ENTRA_TENANT_ID", "").strip(),
            sender_oid=os.environ.get("MIQ_TEAMS_JANA_OID", "").strip(),
            sender_upn=os.environ.get("MIQ_TEAMS_JANA_UPN", "").strip(),
            sender_name=os.environ.get("MIQ_TEAMS_JANA_NAME", "").strip(),
            recipient_oid=os.environ.get("MIQ_TEAMS_PAVEL_OID", "").strip(),
            recipient_upn=os.environ.get("MIQ_TEAMS_PAVEL_UPN", "").strip(),
            recipient_name=os.environ.get("MIQ_TEAMS_PAVEL_NAME", "").strip(),
            chat_id=os.environ.get("MIQ_TEAMS_CHAT_ID", "").strip(),
            chat_verified=os.environ.get("MIQ_TEAMS_CHAT_VERIFIED", "").lower() == "true",
        )

    @property
    def enabled(self) -> bool:
        identities = (self.tenant_id, self.sender_oid, self.sender_name,
                      self.recipient_oid, self.recipient_name)
        return (
            self.chat_verified
            and all(v and not any(ord(c) < 32 for c in v) for v in identities)
            and all(re.fullmatch(r"[^@\s]+@[^@\s]+", v) for v in (self.sender_upn, self.recipient_upn))
            and self.sender_oid != self.recipient_oid
            and self.sender_upn.casefold() != self.recipient_upn.casefold()
            and self.chat_id.startswith("19:")
            and len(self.chat_id) <= 512
            and not re.search(r"[\s/?#]", self.chat_id)
        )

    def authorize(self, session: UserSession) -> None:
        if not self.enabled:
            raise AuthError("Odesílání do Teams není nakonfigurováno a ověřeno.", 503)
        if not self.allows(session):
            raise AuthError("Odesílání do Teams je povoleno pouze ověřenému demo účtu Jany.", 403)

    def allows(self, session: UserSession) -> bool:
        return (self.enabled and session.tenant_id == self.tenant_id
                and session.user_oid == self.sender_oid
                and session.user_upn.casefold() == self.sender_upn.casefold())


@dataclass(frozen=True)
class CanonicalTeamsDraft:
    id: str
    session_id: str
    user_oid: str
    conversation_id: str
    response_id: str
    proposal: Proposal


@dataclass
class TeamsDraftState:
    draft: CanonicalTeamsDraft
    state: SendState = "ready"
    error: str = ""


class GraphTransport(Protocol):
    def __call__(self, method: str, url: str, headers: dict[str, str], body: bytes | None,
                 timeout: float) -> tuple[int, Any]: ...


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req: Any, fp: Any, code: int, msg: str,
                         headers: Any, newurl: str) -> None:
        return None


def graph_transport(method: str, url: str, headers: dict[str, str], body: bytes | None,
                    timeout: float) -> tuple[int, Any]:
    request = urllib.request.Request(url, data=body, method=method, headers=headers)
    opener = urllib.request.build_opener(_NoRedirect())
    try:
        response = opener.open(request, timeout=timeout)
    except urllib.error.HTTPError as exc:
        response = exc
    with response:
        raw = response.read()
        try:
            payload = json.loads(raw) if raw else None
        except (ValueError, UnicodeDecodeError):
            payload = None
        return response.status, payload


def _returned_text(value: Any) -> list[str]:
    if isinstance(value, str):
        texts = [value]
        try:
            decoded = json.loads(value)
        except (ValueError, RecursionError):
            return texts
        if not isinstance(decoded, str):
            texts.extend(_returned_text(decoded))
        return texts
    if isinstance(value, dict):
        return [text for item in value.values() for text in _returned_text(item)]
    if isinstance(value, list):
        return [text for item in value for text in _returned_text(item)]
    return []


class TeamsDelivery:
    def __init__(self, config: TeamsConfig = TeamsConfig(), transport: GraphTransport = graph_transport):
        self.config = config
        self._transport = transport

    def verified_proposal(self, proposal: Proposal, response: dict[str, Any]) -> bool:
        cfg = self.config
        proof = proposal.recipient_evidence
        if (
            not cfg.enabled or proposal.type != "teams" or not valid_body(proposal.body)
            or proposal.recipient_name != cfg.recipient_name
            or proposal.recipient_upn.casefold() != cfg.recipient_upn.casefold()
            or (proof and (
                cfg.recipient_name not in proof
                or cfg.recipient_upn.casefold() not in proof.casefold()
                or len(proof) > 4000
            ))
        ):
            return False
        return not proof or any(
            proof in text
            for item in response.get("output", [])
            if isinstance(item, dict) and item.get("type") == "mcp_call"
            and item.get("server_label") == "work_iq"
            and not item.get("error") and item.get("status") not in ("failed", "incomplete")
            for text in _returned_text(item.get("output"))
        )

    def send(self, proposal: Proposal, token: str) -> tuple[SendState, str]:
        url = f"https://graph.microsoft.com/v1.0/chats/{quote(self.config.chat_id, safe='')}/messages"
        body = json.dumps({"body": {"contentType": "text", "content": proposal.body}},
                          ensure_ascii=False).encode("utf-8")
        try:
            status, payload = self._transport(
                "POST", url, {"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                body, timeout=20,
            )
        except (OSError, http.client.HTTPException, ValueError):
            return "unknown", "Výsledek odeslání nelze potvrdit. Tento koncept nebude odeslán znovu; ověřte chat v Teams."
        if status == 201 and isinstance(payload, dict) and isinstance(payload.get("id"), str) and payload["id"].strip():
            return "sent", ""
        if 400 <= status < 500 and status != 408:
            if status in (401, 403):
                return "rejected", "Graph odeslání odmítl. Ověřte souhlas ChatMessage.Send a znovu se přihlaste; nic se automaticky neodešle."
            return "rejected", f"Graph odeslání odmítl (HTTP {status}). Tento koncept nebude odeslán znovu."
        return "unknown", "Graph nepotvrdil vytvoření zprávy. Tento koncept nebude odeslán znovu; ověřte chat v Teams."
