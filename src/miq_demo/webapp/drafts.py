"""Canonical, single-copy v4 proposals. Unusable structure remains readable, never actionable."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

V4_OUTPUT_CONTRACT = Path(__file__).with_name("v4_output.cs.md").read_text(encoding="utf-8")
DRAFT_LABEL = "Neodeslaný a neuložený návrh"
DraftType = Literal["email", "teams", "meeting"]


def valid_body(body: Any) -> bool:
    if not isinstance(body, str):
        return False
    try:
        body_bytes = body.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return (
        20 <= len(body.strip())
        and len(body_bytes) <= 16_000
        and not any(ord(c) < 32 and c not in "\n\t\r" for c in body)
        and not re.search(r"\{\{|\}\}|\b(?:TODO|TBD)\b|\[(?:doplnit|příjemce|text|jméno)\]|\.\.\.|…",
                          body, re.IGNORECASE)
    )


@dataclass(frozen=True)
class Proposal:
    type: DraftType
    title: str
    body: str
    recipient_name: str = ""
    recipient_upn: str = ""
    recipient_evidence: str = ""

    def to_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {
            "type": self.type, "title": self.title, "body": self.body, "label": DRAFT_LABEL,
        }
        if self.type == "teams":
            result["recipient"] = {
                "name": self.recipient_name, "upn": self.recipient_upn, "evidence": self.recipient_evidence,
            }
        return result


def _readable_fallback(payload: dict[str, Any], raw: str) -> str:
    parts = [payload["answer"]] if isinstance(payload.get("answer"), str) else []
    drafts = payload.get("drafts")
    if isinstance(drafts, list):
        for draft in drafts:
            if not isinstance(draft, dict):
                continue
            title = draft.get("title")
            parts.append(f"### {title if isinstance(title, str) else 'Koncept'} — {DRAFT_LABEL}")
            recipient = draft.get("recipient")
            if isinstance(recipient, dict):
                parts.extend(v for v in recipient.values() if isinstance(v, str))
            body = draft.get("body")
            if isinstance(body, str):
                parts.append(body)
    text = "\n\n".join(parts) if parts else raw
    return text.encode("utf-8", errors="replace").decode("utf-8")


def parse_proposals(raw: str) -> tuple[str, tuple[Proposal, ...]]:
    raw = raw.encode("utf-8", errors="replace").decode("utf-8")
    candidate = raw.strip()
    if candidate.startswith("```json\n") and candidate.endswith("\n```"):
        candidate = candidate[8:-4]
    duplicates: list[str] = []

    def collect_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        obj: dict[str, Any] = {}
        for key, value in pairs:
            if key in obj:
                previous = obj[key]
                duplicates.append(previous if isinstance(previous, str) else json.dumps(previous, ensure_ascii=False))
            obj[key] = value
        return obj

    try:
        payload = json.loads(candidate, object_pairs_hook=collect_pairs)
    except (ValueError, RecursionError):
        return raw, ()
    if not isinstance(payload, dict):
        return raw, ()
    fallback = _readable_fallback(payload, raw)
    if duplicates:
        return "\n\n".join([fallback, *duplicates]).encode("utf-8", errors="replace").decode("utf-8"), ()
    try:
        json.dumps(payload, ensure_ascii=False).encode("utf-8")
    except UnicodeEncodeError:
        return fallback, ()
    if (
        set(payload) != {"contract", "answer", "drafts"}
        or payload.get("contract") != "karel-v4-drafts-v1"
        or not isinstance(payload.get("answer"), str)
        or not payload["answer"].strip()
        or not isinstance(payload.get("drafts"), list)
        or len(payload["drafts"]) != 3
    ):
        return fallback, ()

    proposals: list[Proposal] = []
    for draft in payload["drafts"]:
        if not isinstance(draft, dict):
            return fallback, ()
        kind = draft.get("type")
        if kind not in ("email", "teams", "meeting"):
            return fallback, ()
        keys = {"type", "title", "body"} | ({"recipient"} if kind == "teams" else set())
        if set(draft) != keys:
            return fallback, ()
        title = draft.get("title")
        if not isinstance(title, str) or not title.strip() or len(title) > 300 or not valid_body(draft.get("body")):
            return fallback, ()
        recipient = draft.get("recipient", {})
        if kind == "teams" and (
            not isinstance(recipient, dict)
            or set(recipient) != {"name", "upn", "evidence"}
            or any(v is not None and (not isinstance(v, str) or not v.strip()) for v in recipient.values())
        ):
            return fallback, ()
        proposals.append(Proposal(
            type=kind, title=title, body=draft["body"],
            recipient_name=recipient.get("name") or "",
            recipient_upn=recipient.get("upn") or "",
            recipient_evidence=recipient.get("evidence") or "",
        ))
    if {p.type for p in proposals} != {"email", "teams", "meeting"}:
        return fallback, ()
    return payload["answer"], tuple(proposals)
