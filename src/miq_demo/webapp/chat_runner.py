"""User-isolated, version-isolated Karel (v0-v4) conversation & async Foundry Responses runner.

Guarantees:
- Only fixed versions ``v0``..``v4`` mapped server-side to ``karel-v0``..``karel-v4`` are allowed.
- Conversations and runs are strictly partitioned by ``(user_oid, version)``; switching version never
  shares history or ``previous_response_id``, and no user can inspect another user's runs.
- Long-running Foundry calls (45 s on v0 up to ~4-6 min on v1-v4) run asynchronously via ``background: true``
  and server-side polling so browser/ACA HTTP requests complete in milliseconds without proxy timeouts.
- Any ``mcp_approval_request`` (e.g. Work IQ ``do_action``) is automatically DENIED (``approve: False``)
  to preserve strict read-only demo safety.
"""
from __future__ import annotations

import http.client
import json
import logging
import re
import secrets
import threading
import time
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from urllib.parse import quote, urlsplit

from miq_demo.agent_definition import AGENT_VERSIONS, VERSION_TOOLS, agent_name
from miq_demo.foundry import (
    API_VERSION,
    FoundryClient,
    FoundryError,
    PollError,
    ResponseStreamError,
    StreamError,
    is_transient_connection_error,
    urllib_sse_transport,
    urllib_transport,
    wait_for_response,
)
from miq_demo.scenario import Scenario, load_scenario
from miq_demo.smoke import (
    APPROVAL_ITEM,
    BACKGROUND_POLL_RETRIES,
    BACKGROUND_REQUEST_TIMEOUT,
    CALL_ITEMS,
    MAX_APPROVAL_ROUNDS,
    RESPONSE_TIMEOUT,
    STREAM_IDLE_TIMEOUT,
    WEB_GET_INCLUDE,
    WEB_INCLUDE,
    WEB_TOOL,
    _annotations,
    answer_text,
    called_tools,
    continuation_checks,
    draft_decision,
    run_context,
    tool_errors,
    web_sources,
)
from miq_demo.webapp.auth import AuthError, UserSession, redact_sensitive
from miq_demo.webapp.drafts import Proposal, V4_OUTPUT_CONTRACT, parse_proposals
from miq_demo.webapp.portal_data import VERSION_CATALOG
from miq_demo.webapp.teams import CanonicalTeamsDraft, TeamsDelivery, TeamsDraftState

MAX_MESSAGE_CHARS = 4000
AGENT_CACHE_TTL = 60.0
POLL_INTERVAL_SECONDS = 3.0
LOGGER = logging.getLogger(__name__)
SAFE_PROVIDER_ERROR_IDENTIFIERS = frozenset({
    "error", "server_error", "internal_server_error", "invalid_request_error",
    "invalid_prompt", "rate_limit_error", "rate_limit_exceeded", "insufficient_quota",
    "authentication_error", "permission_error", "permission_denied", "not_found_error",
    "model_error", "model_not_found", "content_filter", "content_policy_violation",
    "tool_error", "tool_timeout", "mcp_error", "mcp_tool_error", "mcp_connection_error",
    "response_failed", "timeout", "cancelled",
})

TOOL_LABELS_CS = {
    "fabric": "Fabric IQ",
    "fabric_iq": "Fabric IQ",
    "fabric_data_agent": "Fabric IQ",
    "foundry_iq": "Foundry IQ",
    "azure_ai_search": "Foundry IQ",
    "web": "Web IQ",
    "web_iq": "Web IQ",
    "web_search": "Web IQ",
    "web_search_preview": "Web IQ",
    "work_iq": "Work IQ",
}

def _sanitize_tool_label(raw_tool: str) -> str:
    key = str(raw_tool or "").strip().lower()
    if key in TOOL_LABELS_CS:
        return TOOL_LABELS_CS[key]
    if "fabric" in key:
        return "Fabric IQ"
    if "foundry_iq" in key or "search" in key or "knowledge" in key:
        return "Foundry IQ"
    if "work_iq" in key or "workiq" in key:
        return "Work IQ"
    if "web" in key or "bing" in key:
        return "Web IQ"
    return "Externí nástroj"


def _sanitize_denied_approval(decision: dict[str, Any]) -> dict[str, Any]:
    return {
        "tool": _sanitize_tool_label(str(decision.get("server_label") or "")),
        "blocked": True,
    }


def _sanitize_tool_warnings(resp: dict[str, Any]) -> list[str]:
    warnings: list[str] = []
    for item in resp.get("output") or []:
        if not isinstance(item, dict) or not _item_has_error(item):
            continue
        raw_srv = str(item.get("server_label") or item.get("name") or item.get("type") or "")
        label = _sanitize_tool_label(raw_srv)
        if label == "Fabric IQ":
            msg = "Volání nástroje Fabric IQ skončilo chybou (ověřte, zda je kapacita Microsoft Fabric aktivní)."
        else:
            msg = f"Volání nástroje {label} skončilo chybou."
        if msg not in warnings:
            warnings.append(msg)
    return warnings


def _safe_provider_error(payload: Any) -> dict[str, str]:
    if not isinstance(payload, dict):
        return {}
    error = payload.get("error", payload)
    if not isinstance(error, dict):
        return {}
    return {
        key: value for key in ("type", "code")
        if isinstance(value := error.get(key), str)
        and value in SAFE_PROVIDER_ERROR_IDENTIFIERS
    }


def _sanitize_run_exception(exc: Exception, version: str | None = None) -> str:
    if isinstance(exc, AuthError):
        return "Platnost přihlášení vypršela nebo chybí oprávnění. Přihlaste se prosím znovu."
    if isinstance(exc, ResponseStreamError) and version == "v4":
        code = _safe_provider_error(exc.payload).get("code")
        suffix = f" (kód: {code})" if code else ""
        return f"Microsoft Foundry ohlásil chybu během zpracování odpovědi{suffix}."
    if isinstance(exc, FoundryError):
        raw_lower = str(exc.payload or "").lower()
        if exc.status in (401, 403):
            return f"Přístup k Microsoft Foundry byl zamítnut (HTTP {exc.status}). Ověřte přihlášení a souhlas uživatele."
        if exc.status == 429:
            return "Služba Microsoft Foundry je dočasně vytížená (HTTP 429). Zkuste dotaz zopakovat."
        if "fabric" in raw_lower or "capacity" in raw_lower or "paused" in raw_lower:
            return f"Volání Microsoft Foundry skončilo chybou (HTTP {exc.status}). Ověřte, zda je kapacita Microsoft Fabric aktivní."
        return f"Volání Microsoft Foundry skončilo chybou (HTTP {exc.status})."
    if isinstance(exc, (PollError, StreamError)):
        msg_lower = str(exc).lower()
        if "časový limit" in msg_lower or "timeout" in msg_lower or "deadline" in msg_lower or "within" in msg_lower:
            return "Vypršel časový limit dotazu v Microsoft Foundry."
        if "prázdnou odpověď" in msg_lower:
            return "Agent Karel vrátil prázdnou odpověď."
        if "fabric" in msg_lower or "capacity" in msg_lower or "paused" in msg_lower:
            return "Zpracování v Microsoft Foundry selhalo u nástroje Fabric IQ (ověřte, zda je kapacita Microsoft Fabric aktivní)."
        return "Běh dotazu v Microsoft Foundry byl přerušen nebo vrátil neúplnou odpověď."
    return "Spojení se službou Microsoft Foundry bylo přerušeno. Zkuste dotaz zopakovat."
ACTIVITY_QUEUED: dict[str, str] = {
    "phase": "queued",
    "icon": "clock",
    "label": "Čekám na zahájení v Microsoft Foundry",
}
ACTIVITY_THINKING: dict[str, str] = {
    "phase": "thinking",
    "icon": "spark",
    "label": "Karel připravuje odpověď",
}
ACTIVITY_GENERATING: dict[str, str] = {
    "phase": "generating",
    "icon": "spark",
    "label": "Karel sestavuje doporučení",
}
ACTIVITY_WAITING_RESULT: dict[str, str] = {
    "phase": "waiting",
    "icon": "clock",
    "label": "Čekám na výsledek",
}
ACTIVITY_SAFETY_GATE: dict[str, str] = {
    "phase": "safety_gate",
    "icon": "shield",
    "label": "Zamítám zápisovou akci (režim pouze pro čtení)",
}
ACTIVITY_COMPLETED: dict[str, str] = {
    "phase": "completed",
    "icon": "check",
    "label": "Odpověď dokončena",
}
ACTIVITY_FAILED: dict[str, str] = {
    "phase": "failed",
    "icon": "alert",
    "label": "Běh skončil chybou",
}


class ChatValidationError(ValueError):
    def __init__(self, message: str, status: int = 400, extra: dict[str, Any] | None = None):
        super().__init__(message)
        self.status = status
        self.extra = extra or {}


def _safe_http_url(url: str) -> str | None:
    cleaned = str(url or "").strip().rstrip(".,;:!?")
    if not cleaned:
        return None
    parts = urlsplit(cleaned)
    if parts.scheme.lower() not in ("http", "https") or not parts.netloc:
        return None
    return cleaned


def extract_safe_citations(response: dict[str, Any]) -> list[dict[str, str]]:
    """Extract safe http(s) citations and non-clickable document badges from a Foundry response."""
    seen_urls: dict[str, str] = {}
    doc_refs: list[str] = []

    for ann in _annotations(response):
        raw_url = str(ann.get("url") or "").strip()
        title = str(ann.get("title") or ann.get("filename") or "").strip()
        safe = _safe_http_url(raw_url)
        if safe:
            seen_urls.setdefault(safe, title or urlsplit(safe).netloc)
        elif title and title not in doc_refs:
            doc_refs.append(title)

    for src in sorted(web_sources(response)):
        safe = _safe_http_url(src)
        if safe and safe not in seen_urls:
            seen_urls[safe] = urlsplit(safe).netloc

    citations: list[dict[str, str]] = [
        {"kind": "web", "title": title, "url": url}
        for url, title in seen_urls.items()
    ]
    for doc in doc_refs:
        citations.append({"kind": "document", "title": doc, "url": ""})
    return citations


def _strip_accents(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    return "".join(ch for ch in normalized if not unicodedata.combining(ch))


def _parse_json_dict(raw_args: Any) -> dict[str, Any]:
    if isinstance(raw_args, dict):
        return raw_args
    if isinstance(raw_args, str) and raw_args.strip():
        try:
            parsed = json.loads(raw_args)
            return parsed if isinstance(parsed, dict) else {}
        except json.JSONDecodeError:
            return {}
    return {}


def _extract_arg_strings(args: dict[str, Any], keys: tuple[str, ...]) -> str:
    parts: list[str] = []
    for k in keys:
        val = args.get(k)
        if isinstance(val, str) and val.strip():
            parts.append(val)
        elif isinstance(val, list):
            for entry in val:
                if isinstance(entry, str) and entry.strip():
                    parts.append(entry)
    return _strip_accents(" ".join(parts)).lower()


def _item_has_error(item: dict[str, Any]) -> bool:
    if item.get("error"):
        return True
    return str(item.get("status") or "").lower() in ("failed", "incomplete")


def _classify_output_item(item: dict[str, Any]) -> tuple[str, str, str] | None:
    """Map a real Foundry output item to a closed ``(category_key, icon, label_cs)`` tuple.

    Never echoes model text, user prompts, Graph URLs, SQL/DAX, or raw JSON arguments.
    ``mcp_list_tools`` is strictly tool-catalog discovery, never business data access.
    Warehouse-specific ``Vyhledávání skladových zásob`` requires verified Fabric inventory evidence.
    """
    item_type = str(item.get("type") or "")
    if item_type in ("reasoning", "message", ""):
        return None

    if item_type == "mcp_list_tools":
        return ("discovery", "plug", "Zjišťování dostupných nástrojů")

    if item_type == APPROVAL_ITEM:
        return ("safety_gate", "shield", "Zablokování zápisové akce (režim pouze pro čtení)")

    server = str(item.get("server_label") or "").strip().lower()
    name = str(item.get("name") or "").strip()
    name_norm = _strip_accents(name).lower()
    args = _parse_json_dict(item.get("arguments"))

    if item_type == "web_search_call" or (
        item_type == "mcp_call" and server in ("web", "web_iq", "web_search", "web_search_preview")
    ):
        raw_action = item.get("action")
        action = raw_action if isinstance(raw_action, dict) else {}
        q = _extract_arg_strings({**args, **action}, ("query", "q", "url"))
        is_fx = bool(re.search(r"\b(?:cnb|kurz\w*|eur\b|deviz\w*|fixing)\b", q))
        is_log = bool(re.search(r"\b(?:chmi|d1\b|nehod\w*|uzaver\w*|pocas\w*|snih|sneh\w*|ledovk\w*|doprav\w*)\b", q))
        if is_fx and not is_log:
            return ("web_fx", "globe", "Ověřování kurzovních dat ČNB")
        if is_log and not is_fx:
            return ("web_logistics", "globe", "Ověřování dopravních a meteo informací")
        return ("web_general", "globe", "Ověřování veřejných informací")

    if item_type == "file_search_call" or (
        item_type == "mcp_call" and server in ("foundry_iq", "azure_ai_search")
    ):
        q = _extract_arg_strings(args, ("query", "search", "query_variants", "question"))
        has_contract = bool(
            re.search(r"\b(?:smlouv\w*|smluv\w*|pokut\w*|sankc\w*|penal\w*|vyssi moc\w*|force majeure|lhut\w*)\b", q)
        )
        has_policy = bool(re.search(r"\b(?:smernic\w*|limit\w*|schvalov\w*|registr\w*|kvalifik\w*)\b", q))
        if has_contract and not has_policy:
            return ("docs_contracts", "document", "Prohledávání smluv")
        if has_policy and not has_contract:
            return ("docs_policy", "document", "Kontrola interních směrnic")
        return ("docs_general", "document", "Prohledávání smluv a směrnic")

    if item_type == "mcp_call" and server in ("fabric", "fabric_iq", "fabric_data_agent"):
        if re.search(r"(?:zasob|sklad|stock|invent|warehous)", name_norm) and not re.search(
            r"(?:order|zakazk|supplier|dodavatel)", name_norm
        ):
            return ("fabric_inventory", "warehouse", "Vyhledávání skladových zásob")
        q = _extract_arg_strings(args, ("userQuestion", "question", "query", "sql", "dax"))
        if q:
            inv = bool(re.search(r"\b(?:zasob\w*|sklad\w*|stock\w*|invent\w*)\b", q))
            ord_ = bool(re.search(r"\b(?:zakazk\w*|objednav\w*|order\w*|4711|4712|odberatel\w*)\b", q))
            sup = bool(re.search(r"\b(?:dodavatel\w*|alternativ\w*|supplier\w*|otif|tailwind|litware)\b", q))
            if inv and not ord_ and not sup:
                return ("fabric_inventory", "warehouse", "Vyhledávání skladových zásob")
            if ord_ and not inv and not sup:
                return ("fabric_orders", "orders", "Kontrola zákaznických zakázek")
            if sup and not inv and not ord_:
                return ("fabric_suppliers", "truck", "Prověřování dodavatelů v ERP")
        return ("fabric_general", "database", "Vyhledávání ve firemních datech")

    if item_type == "mcp_call" and server == "work_iq":
        if name_norm in ("get_schema", "discover", "list_agents"):
            return ("workiq_schema", "plug", "Příprava dotazu do pracovního prostředí")
        paths = _extract_arg_strings(args, ("entityUrls", "entityUrl", "path", "url"))
        is_cal = bool(re.search(r"(?:calendar|events|mailboxsettings|automaticreplies)", paths))
        is_msg = bool(re.search(r"(?:messages|mailfolders|chats|teams|channels)", paths))
        if is_cal and not is_msg:
            return ("workiq_calendar", "calendar", "Kontrola kalendáře a dostupnosti")
        return ("workiq_messages", "collaboration", "Vyhledávání v pracovních zprávách")

    if item_type in CALL_ITEMS:
        return ("external_tool", "wrench", "Zpracování externího nástroje")

    return None


@dataclass
class _TrackedItem:
    uid: str
    round_idx: int
    item_type: str
    server_or_name: str
    raw_item: dict[str, Any]
    status: str = "in_progress"  # in_progress | completed | failed
    category_key: str = ""
    icon: str = ""
    label: str = ""
    seq: int = 0

    def refresh_classification(self) -> None:
        classified = _classify_output_item(self.raw_item)
        if classified is not None:
            self.category_key, self.icon, self.label = classified


class _ProgressTracker:
    """Deterministic, deduplicated state machine mapping real SSE/poll events into sanitized UI progress."""

    def __init__(self) -> None:
        self._items: dict[str, _TrackedItem] = {}
        self._by_item_id: dict[tuple[int, str], str] = {}
        self._by_out_idx: dict[tuple[int, int], str] = {}
        self._seq = 0
        self.foundry_status = "queued"
        self.run_state = "queued"  # queued | in_progress | completed | failed
        self.poll_fallback = False

    def _resolve_uid(
        self,
        round_idx: int,
        *,
        item_id: str | None = None,
        output_index: int | None = None,
        item: dict[str, Any] | None = None,
        match_open_anon: bool = False,
    ) -> str:
        clean_id = str(item_id or (item or {}).get("id") or "").strip()
        if clean_id and (round_idx, clean_id) in self._by_item_id:
            uid = self._by_item_id[(round_idx, clean_id)]
            if output_index is not None:
                self._by_out_idx[(round_idx, output_index)] = uid
            return uid
        if output_index is not None and (round_idx, output_index) in self._by_out_idx:
            uid = self._by_out_idx[(round_idx, output_index)]
            if clean_id:
                self._by_item_id[(round_idx, clean_id)] = uid
            return uid
        if match_open_anon and item is not None and not clean_id and output_index is None:
            t_type = str(item.get("type") or "")
            srv = str(item.get("server_label") or item.get("name") or "")
            for existing in self._items.values():
                if (
                    existing.round_idx == round_idx
                    and existing.status == "in_progress"
                    and existing.item_type == t_type
                    and existing.server_or_name == srv
                ):
                    return existing.uid

        self._seq += 1
        uid = f"r{round_idx}_u{self._seq}"
        if clean_id:
            self._by_item_id[(round_idx, clean_id)] = uid
        if output_index is not None:
            self._by_out_idx[(round_idx, output_index)] = uid
        return uid

    def _upsert_item(
        self,
        round_idx: int,
        item: dict[str, Any],
        *,
        output_index: int | None = None,
        terminal: bool = False,
    ) -> _TrackedItem:
        uid = self._resolve_uid(
            round_idx,
            item_id=str(item.get("id") or "").strip() or None,
            output_index=output_index,
            item=item,
            match_open_anon=terminal,
        )
        tracked = self._items.get(uid)
        if tracked is None:
            self._seq += 1
            tracked = _TrackedItem(
                uid=uid,
                round_idx=round_idx,
                item_type=str(item.get("type") or ""),
                server_or_name=str(item.get("server_label") or item.get("name") or ""),
                raw_item=dict(item),
                seq=self._seq,
            )
            self._items[uid] = tracked
        else:
            merged = dict(tracked.raw_item)
            for k, v in item.items():
                if v is not None and v != "":
                    merged[k] = v
            tracked.raw_item = merged
            if item.get("type"):
                tracked.item_type = str(item["type"])
            if item.get("server_label") or item.get("name"):
                tracked.server_or_name = str(item.get("server_label") or item.get("name") or "")

        item_type_str = str(item.get("type") or tracked.item_type or "")
        item_status_lower = str(item.get("status") or "").lower()
        item_done_by_payload = (
            ("output" in item and item["output"] is not None)
            or ("tools" in item and item["tools"] is not None)
            or item_type_str == APPROVAL_ITEM
        )

        if _item_has_error(tracked.raw_item) or item_status_lower in ("failed", "incomplete"):
            tracked.status = "failed"
        elif (terminal or item_done_by_payload or item_status_lower == "completed") and tracked.status != "failed":
            tracked.status = "completed"
        elif tracked.status not in ("completed", "failed"):
            tracked.status = "in_progress"

        tracked.refresh_classification()
        return tracked

    def on_sse_event(self, round_idx: int, kind: str, payload: dict[str, Any]) -> str | None:
        """Process one Responses SSE event; return captured ``response_id`` if present."""
        raw_response = payload.get("response")
        resp_obj = raw_response if isinstance(raw_response, dict) else {}
        captured_id = str(resp_obj.get("id") or "").strip() or None
        out_idx_raw = payload.get("output_index")
        out_idx = out_idx_raw if isinstance(out_idx_raw, int) else None

        if kind in ("response.created", "response.queued"):
            st = str(resp_obj.get("status") or "queued")
            self.foundry_status = st
            self.run_state = "in_progress" if st == "in_progress" else "queued"
        elif kind == "response.in_progress":
            self.foundry_status = "in_progress"
            self.run_state = "in_progress"
        elif kind == "response.output_item.added":
            self.foundry_status = "in_progress"
            self.run_state = "in_progress"
            item = payload.get("item")
            if isinstance(item, dict):
                self._upsert_item(round_idx, item, output_index=out_idx, terminal=False)
        elif kind in (
            "response.mcp_call_arguments.done",
            "response.mcp_call.arguments.done",
            "response.function_call_arguments.done",
        ):
            item_id = str(payload.get("item_id") or "").strip() or None
            uid = None
            if item_id and (round_idx, item_id) in self._by_item_id:
                uid = self._by_item_id[(round_idx, item_id)]
            elif out_idx is not None and (round_idx, out_idx) in self._by_out_idx:
                uid = self._by_out_idx[(round_idx, out_idx)]
            if uid and uid in self._items and "arguments" in payload:
                tracked = self._items[uid]
                tracked.raw_item["arguments"] = payload.get("arguments")
                self._seq += 1
                tracked.seq = self._seq
                tracked.refresh_classification()
        elif kind.endswith(".in_progress") or kind.endswith(".searching") or kind.endswith(".interpreting"):
            self.foundry_status = "in_progress"
            self.run_state = "in_progress"
            item_id = str(payload.get("item_id") or "").strip() or None
            uid = self._by_item_id.get((round_idx, item_id)) if item_id else (
                self._by_out_idx.get((round_idx, out_idx)) if out_idx is not None else None
            )
            if uid and uid in self._items and self._items[uid].status not in ("completed", "failed"):
                self._items[uid].status = "in_progress"
        elif kind.endswith(".failed") and kind != "response.failed":
            item_id = str(payload.get("item_id") or "").strip() or None
            uid = self._by_item_id.get((round_idx, item_id)) if item_id else (
                self._by_out_idx.get((round_idx, out_idx)) if out_idx is not None else None
            )
            if uid and uid in self._items:
                self._items[uid].status = "failed"
        elif kind.endswith(".completed") and kind != "response.completed":
            item_id = str(payload.get("item_id") or "").strip() or None
            uid = self._by_item_id.get((round_idx, item_id)) if item_id else (
                self._by_out_idx.get((round_idx, out_idx)) if out_idx is not None else None
            )
            if uid and uid in self._items and self._items[uid].status != "failed":
                self._items[uid].status = "completed"
        elif kind == "response.output_item.done":
            item = payload.get("item")
            if isinstance(item, dict):
                self._upsert_item(round_idx, item, output_index=out_idx, terminal=True)
        elif kind in ("response.completed", "response.failed", "response.incomplete"):
            if resp_obj:
                self.sync_response_snapshot(round_idx, resp_obj)

        return captured_id

    def sync_response_snapshot(self, round_idx: int, resp: dict[str, Any]) -> None:
        """Idempotently sync a polled or terminal response object into tracked steps."""
        st = str(resp.get("status") or "in_progress")
        self.foundry_status = st
        is_terminal_resp = st not in ("queued", "in_progress")
        output_items = resp.get("output") or []
        if not is_terminal_resp:
            self.run_state = "in_progress" if st == "in_progress" else "queued"
            if output_items:
                self.poll_fallback = False

        for idx, item in enumerate(output_items):
            if isinstance(item, dict):
                self._upsert_item(round_idx, item, output_index=idx, terminal=is_terminal_resp)

        if is_terminal_resp:
            self.poll_fallback = False
            failed_resp = st in ("failed", "incomplete")
            for tracked in self._items.values():
                if tracked.round_idx == round_idx and tracked.status == "in_progress":
                    tracked.status = "failed" if failed_resp else "completed"

    def enter_poll_fallback(self) -> None:
        """Called if an SSE stream breaks after response_id is known and GET polling takes over."""
        self.poll_fallback = True
        self.foundry_status = "in_progress"
        self.run_state = "in_progress"

    def set_safety_gate(self) -> None:
        self.foundry_status = "denying_write_action"
        self.run_state = "in_progress"

    def mark_completed(self) -> None:
        self.poll_fallback = False
        self.foundry_status = "completed"
        self.run_state = "completed"
        for tracked in self._items.values():
            if tracked.status == "in_progress":
                tracked.status = "completed"

    def mark_failed(self) -> None:
        self.poll_fallback = False
        self.foundry_status = "failed"
        self.run_state = "failed"
        for tracked in self._items.values():
            if tracked.status == "in_progress":
                tracked.status = "failed"

    def observed_tools(self) -> list[str]:
        found: list[str] = []
        for tracked in self._items.values():
            if tracked.item_type in CALL_ITEMS:
                label = (
                    WEB_TOOL
                    if tracked.item_type == "web_search_call"
                    else str(tracked.raw_item.get("server_label") or tracked.raw_item.get("name") or "")
                )
                if label and label not in found:
                    found.append(label)
        return found

    def snapshot(self) -> tuple[dict[str, str], list[dict[str, Any]]]:
        """Return ``(current_activity, steps)`` containing strictly closed-vocabulary Czech UI metadata."""
        grouped: dict[str, dict[str, Any]] = {}
        active_tools: list[_TrackedItem] = []
        message_in_progress = False

        for tracked in self._items.values():
            if tracked.item_type == "message" and tracked.status == "in_progress":
                message_in_progress = True
            if not tracked.category_key:
                continue
            if tracked.status == "in_progress" and not self.poll_fallback:
                active_tools.append(tracked)

            # Keep failed tool steps visually distinct if an earlier call in the same category already succeeded.
            existing = grouped.get(tracked.category_key)
            if existing is not None and (
                (existing["status"] == "completed" and tracked.status == "failed")
                or (existing["status"] == "failed" and tracked.status == "completed")
            ):
                group_id = f"{tracked.category_key}_{tracked.uid}"
            else:
                group_id = tracked.category_key

            entry = grouped.get(group_id)
            effective_status = tracked.status
            if entry is None:
                grouped[group_id] = {
                    "id": f"step_{group_id}",
                    "icon": tracked.icon,
                    "label": tracked.label,
                    "status": effective_status,
                    "count": 1,
                }
            else:
                entry["count"] += 1
                if effective_status == "in_progress":
                    entry["status"] = "in_progress"
                elif effective_status == "failed" and entry["status"] != "in_progress":
                    entry["status"] = "failed"

        steps = list(grouped.values())

        if self.run_state == "completed":
            activity = dict(ACTIVITY_COMPLETED)
        elif self.run_state == "failed":
            activity = dict(ACTIVITY_FAILED)
        elif self.foundry_status == "denying_write_action":
            activity = dict(ACTIVITY_SAFETY_GATE)
        elif active_tools:
            latest = max(active_tools, key=lambda t: t.seq)
            activity = {
                "phase": "tool",
                "icon": latest.icon,
                "label": latest.label,
            }
        elif self.poll_fallback:
            activity = dict(ACTIVITY_WAITING_RESULT)
        elif self.foundry_status == "queued" and self.run_state == "queued":
            activity = dict(ACTIVITY_QUEUED)
        elif message_in_progress:
            activity = dict(ACTIVITY_GENERATING)
        else:
            activity = dict(ACTIVITY_THINKING)

        return activity, steps


@dataclass
class ChatMessage:
    id: str
    role: str  # "user" | "assistant"
    content: str
    created_at: str
    version: str
    response_id: str | None = None
    elapsed_seconds: float | None = None
    tools_used: list[str] = field(default_factory=list)
    citations: list[dict[str, str]] = field(default_factory=list)
    denied_approvals: list[dict[str, Any]] = field(default_factory=list)
    tool_warnings: list[str] = field(default_factory=list)
    drafts: tuple[Proposal, ...] = ()
    teams_draft: TeamsDraftState | None = None
    teams_unavailable_reason: str = "Koncept neodpovídá ověřenému příjemci nebo obsahuje neúplné či nedoložené údaje."

    def to_dict(self, session_id: str | None = None) -> dict[str, Any]:
        result: dict[str, Any] = {
            "id": self.id,
            "role": self.role,
            "content": self.content,
            "created_at": self.created_at,
            "version": self.version,
            "elapsed_seconds": self.elapsed_seconds,
            "tools_used": list(self.tools_used),
            "tool_badges": [_sanitize_tool_label(t) for t in self.tools_used],
            "citations": list(self.citations),
            "denied_approvals": list(self.denied_approvals),
            "tool_warnings": list(self.tool_warnings),
        }
        if self.drafts:
            result["drafts"] = [draft.to_dict() for draft in self.drafts]
            for draft in result["drafts"]:
                if draft["type"] == "teams":
                    if self.teams_draft and self.teams_draft.draft.session_id == session_id:
                        draft.update({"draft_id": self.teams_draft.draft.id, "state": self.teams_draft.state,
                                      "error": self.teams_draft.error})
                    else:
                        draft["unavailable_reason"] = (
                            "Koncept není dostupný v této přihlašovací relaci."
                            if self.teams_draft else self.teams_unavailable_reason
                        )
        return result


@dataclass
class RunJob:
    run_id: str
    user_oid: str
    version: str
    conversation_id: str
    question: str
    status: str = "queued"  # queued | in_progress | completed | failed
    foundry_status: str = "queued"
    response_id: str | None = None
    started_mono: float = field(default_factory=time.monotonic)
    finished_mono: float | None = None
    observed_tools: list[str] = field(default_factory=list)
    current_activity: dict[str, str] = field(default_factory=lambda: dict(ACTIVITY_QUEUED))
    steps: list[dict[str, Any]] = field(default_factory=list)
    denied_approvals: list[dict[str, Any]] = field(default_factory=list)
    error_message: str | None = None
    diagnostics: list[dict[str, Any]] = field(default_factory=list)
    assistant_message: ChatMessage | None = None
    session_id: str | None = None
    send_authorized: bool = False

    def elapsed_seconds(self, now_mono: float | None = None) -> float:
        end = self.finished_mono if self.finished_mono is not None else (time.monotonic() if now_mono is None else now_mono)
        return round(max(0.0, end - self.started_mono), 1)

    def to_dict(self, session_id: str | None = None) -> dict[str, Any]:
        result = {
            "run_id": self.run_id,
            "version": self.version,
            "agent_name": agent_name(self.version),
            "conversation_id": self.conversation_id,
            "status": self.status,
            "foundry_status": self.foundry_status,
            "elapsed_seconds": self.elapsed_seconds(),
            "current_activity": dict(self.current_activity),
            "steps": [dict(s) for s in self.steps],
            "observed_tool_badges": list(dict.fromkeys(_sanitize_tool_label(t) for t in self.observed_tools)),
            "denied_approvals": list(self.denied_approvals),
            "error_message": self.error_message,
            "assistant_message": self.assistant_message.to_dict(session_id) if self.assistant_message else None,
        }
        if self.diagnostics:
            result["diagnostics"] = list(self.diagnostics)
        return result


@dataclass
class ConversationState:
    conversation_id: str
    user_oid: str
    version: str
    created_at: str
    messages: list[ChatMessage] = field(default_factory=list)
    last_response_id: str | None = None
    active_run_id: str | None = None


class AgentRegistryProbe:
    """Checks live Karel agent versions in Foundry using the app's Managed Identity."""

    def __init__(self, project_endpoint: str, app_token_fn: Callable[[], str],
                 transport: Any = urllib_transport):
        self.project_endpoint = project_endpoint.rstrip("/")
        self._app_token_fn = app_token_fn
        self._transport = transport
        self._lock = threading.Lock()
        self._cached_at = 0.0
        self._cached: dict[str, Any] | None = None

    def inspect_agents(self, force: bool = False) -> dict[str, Any]:
        now = time.monotonic()
        with self._lock:
            if not force and self._cached is not None and now - self._cached_at < AGENT_CACHE_TTL:
                return self._cached

        if not self.project_endpoint:
            result = {
                "foundry_connected": False,
                "identity_mode": "missing-endpoint",
                "error": "AZURE_AI_PROJECT_ENDPOINT není nastaven.",
                "agents": _fallback_agent_list(),
            }
            return result

        client = FoundryClient(self.project_endpoint, self._app_token_fn, transport=self._transport)
        agents_out: list[dict[str, Any]] = []
        errors: list[str] = []

        for meta in VERSION_CATALOG:
            v = meta["version"]
            if v not in AGENT_VERSIONS:
                continue
            item = dict(meta)
            try:
                raw = client.get_agent(item["agent_name"])
                if raw is None:
                    item["deployed"] = False
                    item["deployed_version"] = None
                    item["model"] = None
                    errors.append(f"{item['agent_name']}: nenalezen")
                else:
                    latest = (raw.get("versions") or {}).get("latest") or {}
                    defn = latest.get("definition") or {}
                    item["deployed"] = True
                    item["deployed_version"] = str(latest.get("version") or "")
                    item["model"] = str(defn.get("model") or "")
            except Exception as exc:
                item["deployed"] = False
                item["deployed_version"] = None
                item["model"] = None
                errors.append(f"{item['agent_name']}: {redact_sensitive(str(exc))[:180]}")
            agents_out.append(item)

        result = {
            "foundry_connected": len(errors) == 0 and all(a.get("deployed") for a in agents_out),
            "error": "; ".join(errors) if errors else None,
            "agents": agents_out,
        }
        with self._lock:
            self._cached = result
            self._cached_at = time.monotonic()
        return result


def _fallback_agent_list() -> list[dict[str, Any]]:
    return [dict(m, deployed=False, deployed_version=None, model=None)
            for m in VERSION_CATALOG if m["version"] in AGENT_VERSIONS]


class KarelChatService:
    """Thread-safe manager for per-user, per-version conversations and async Foundry runs."""

    def __init__(self, project_endpoint: str, scenario: Scenario | None = None,
                 transport: Any = urllib_transport,
                 sse_transport: Any | None = None,
                 poll_interval: float = POLL_INTERVAL_SECONDS,
                 sleep_fn: Callable[[float], None] = time.sleep,
                 teams: TeamsDelivery | None = None):
        self.project_endpoint = project_endpoint.rstrip("/")
        self.scenario = scenario or load_scenario()
        self._transport = transport
        # Default production setup uses live SSE + background=True for real-time tool events with poll fallback;
        # custom unit-test poll transports keep pure poll mode unless sse_transport is explicitly provided.
        self._sse_transport = (
            urllib_sse_transport
            if (sse_transport is None and transport is urllib_transport)
            else sse_transport
        )
        self._poll_interval = poll_interval
        self._sleep = sleep_fn
        self._lock = threading.Lock()
        self._conversations: dict[tuple[str, str], ConversationState] = {}
        self._runs: dict[str, RunJob] = {}
        self.teams = teams or TeamsDelivery()
        self._teams_drafts: dict[str, TeamsDraftState] = {}

    def _validate_version(self, version: Any) -> str:
        v = str(version or "").strip()
        if v not in AGENT_VERSIONS:
            raise ChatValidationError(
                f"Nepovolená verze agenta {v!r}. Povoleny jsou pouze {', '.join(AGENT_VERSIONS)}.", 400
            )
        return v

    def get_all_conversations_view(self, user_oid: str, session_id: str | None = None) -> dict[str, Any]:
        return {
            "conversations": {
                v: self.get_conversation_view(user_oid, v, session_id)
                for v in AGENT_VERSIONS
            }
        }

    def get_conversation_view(self, user_oid: str, version: str,
                              session_id: str | None = None) -> dict[str, Any]:
        v = self._validate_version(version)
        with self._lock:
            conv = self._ensure_conversation_locked(user_oid, v)
            active_run = self._runs.get(conv.active_run_id) if conv.active_run_id else None
            if active_run and active_run.status not in ("queued", "in_progress"):
                conv.active_run_id = None
                active_run = None
            return {
                "conversation_id": conv.conversation_id,
                "version": conv.version,
                "agent_name": agent_name(conv.version),
                "created_at": conv.created_at,
                "messages": [m.to_dict(session_id) for m in conv.messages],
                "active_run": active_run.to_dict(session_id) if active_run else None,
            }

    def reset_conversation(self, user_oid: str, version: str) -> dict[str, Any]:
        """Start a fresh isolated conversation for ``(user_oid, version)`` without touching other versions."""
        v = self._validate_version(version)
        with self._lock:
            conv = ConversationState(
                conversation_id=f"conv_{v}_{secrets.token_urlsafe(12)}",
                user_oid=user_oid,
                version=v,
                created_at=datetime.now(timezone.utc).isoformat(),
            )
            self._conversations[(user_oid, v)] = conv
            return {
                "conversation_id": conv.conversation_id,
                "version": conv.version,
                "agent_name": agent_name(conv.version),
                "created_at": conv.created_at,
                "messages": [],
                "active_run": None,
            }

    def clear_user_state(self, user_oid: str) -> None:
        with self._lock:
            keys = [k for k in self._conversations if k[0] == user_oid]
            for k in keys:
                self._conversations.pop(k, None)

    def start_run(self, *, user_oid: str, version: str, message: str,
                  user_token_fn: Callable[[], str],
                  conversation_id: str | None = None,
                  include_run_context: bool = True,
                  run_synchronously: bool = False,
                  session: UserSession | None = None) -> dict[str, Any]:
        v = self._validate_version(version)
        text = str(message or "").strip()
        if not text:
            raise ChatValidationError("Zadejte prosím dotaz pro agenta Karla.", 400)
        if len(text) > MAX_MESSAGE_CHARS:
            raise ChatValidationError(f"Dotaz je příliš dlouhý (maximum {MAX_MESSAGE_CHARS} znaků).", 400)
        if not self.project_endpoint:
            raise ChatValidationError("Koncový bod Microsoft Foundry (AZURE_AI_PROJECT_ENDPOINT) není nastaven.", 503)

        now_iso = datetime.now(timezone.utc).isoformat()
        with self._lock:
            conv = self._ensure_conversation_locked(user_oid, v)
            if conversation_id and conversation_id != conv.conversation_id:
                raise ChatValidationError(
                    "Konverzace byla mezitím obnovena nebo patří jiné verzi. Načtěte aktuální vlákno.", 409
                )
            if conv.active_run_id:
                existing = self._runs.get(conv.active_run_id)
                if existing and existing.status in ("queued", "in_progress"):
                    raise ChatValidationError(
                        "V této verzi již probíhá dotaz. Vyčkejte na dokončení aktuálního běhu.",
                        409,
                        extra={"active_run": existing.to_dict()},
                    )

            prev_response_id = conv.last_response_id
            is_first_turn = len(conv.messages) == 0
            user_msg = ChatMessage(
                id=f"msg_{secrets.token_urlsafe(10)}",
                role="user",
                content=text,
                created_at=now_iso,
                version=v,
            )
            conv.messages.append(user_msg)
            job = RunJob(
                run_id=f"run_{v}_{secrets.token_urlsafe(12)}",
                user_oid=user_oid,
                version=v,
                conversation_id=conv.conversation_id,
                question=text,
                session_id=session.session_id if session else None,
                send_authorized=bool(session and self.teams.config.allows(session)),
            )
            self._runs[job.run_id] = job
            conv.active_run_id = job.run_id

        # Never attach scenario date context to v0: v0 must receive zero company/scenario metadata.
        ctx = (
            run_context(self.scenario, datetime.now(timezone.utc))
            if (include_run_context and is_first_turn and v != "v0")
            else None
        )

        if run_synchronously:
            self._execute_job(job, user_token_fn=user_token_fn, previous_response_id=prev_response_id, context=ctx)
        else:
            worker = threading.Thread(
                target=self._execute_job,
                kwargs={"job": job, "user_token_fn": user_token_fn,
                        "previous_response_id": prev_response_id, "context": ctx},
                name=f"karel-{v}-{job.run_id[-6:]}",
                daemon=True,
            )
            worker.start()

        return {
            "conversation_id": conv.conversation_id,
            "user_message": user_msg.to_dict(),
            "run": job.to_dict(job.session_id),
        }

    def get_run(self, user_oid: str, run_id: str, session_id: str | None = None) -> dict[str, Any]:
        with self._lock:
            job = self._runs.get(str(run_id or ""))
            if job is None or job.user_oid != user_oid:
                raise ChatValidationError("Požadovaný běh nebyl nalezen.", 404)
            return job.to_dict(session_id)

    def _teams_draft_locked(self, session: UserSession, draft_id: str) -> TeamsDraftState:
        self.teams.config.authorize(session)
        record = self._teams_drafts.get(draft_id)
        if record is None or record.draft.session_id != session.session_id or record.draft.user_oid != session.user_oid:
            raise ChatValidationError("Koncept není dostupný v této přihlašovací relaci.", 404)
        conv = self._conversations.get((session.user_oid, "v4"))
        draft = record.draft
        if (not conv or conv.conversation_id != draft.conversation_id
                or not any(m.version == "v4" and m.response_id == draft.response_id
                           and m.teams_draft is record for m in conv.messages)):
            raise ChatValidationError("Koncept patří do zaniklé nebo resetované konverzace.", 409)
        if (draft.proposal.recipient_name != self.teams.config.recipient_name
                or draft.proposal.recipient_upn.casefold() != self.teams.config.recipient_upn.casefold()):
            raise ChatValidationError("Příjemce konceptu nebyl ověřen.", 403)
        return record

    def preview_teams_draft(self, session: UserSession, draft_id: str) -> dict[str, Any]:
        with self._lock:
            record = self._teams_draft_locked(session, draft_id)
            cfg = self.teams.config
            return {
                "draft_id": record.draft.id, "state": record.state, "error": record.error,
                "sender": {"name": cfg.sender_name, "upn": cfg.sender_upn},
                "recipient": {"name": cfg.recipient_name, "upn": cfg.recipient_upn},
                "body": record.draft.proposal.body,
            }

    def send_teams_draft(self, session: UserSession, draft_id: str,
                         token_fn: Callable[[], str]) -> dict[str, Any]:
        with self._lock:
            record = self._teams_draft_locked(session, draft_id)
            if record.state != "ready":
                raise ChatValidationError(
                    "Tento koncept již nelze odeslat znovu.", 409,
                    {"state": record.state, "error": record.error or "Tento koncept již nelze odeslat znovu."},
                )
            record.state = "sending"
        try:
            token = token_fn()
            with self._lock:
                self._teams_draft_locked(session, draft_id)
            state, error = self.teams.send(record.draft.proposal, token)
        except (AuthError, ChatValidationError) as exc:
            with self._lock:
                record.state = "rejected"
                record.error = str(exc)
            raise ChatValidationError(str(exc), exc.status, {"state": "rejected"}) from exc
        with self._lock:
            record.state = state
            record.error = error
        result = {"draft_id": draft_id, "state": state, "error": error}
        if state != "sent":
            raise ChatValidationError(error, 502, result)
        return result

    def _ensure_conversation_locked(self, user_oid: str, version: str) -> ConversationState:
        key = (user_oid, version)
        conv = self._conversations.get(key)
        if conv is None:
            conv = ConversationState(
                conversation_id=f"conv_{version}_{secrets.token_urlsafe(12)}",
                user_oid=user_oid,
                version=version,
                created_at=datetime.now(timezone.utc).isoformat(),
            )
            self._conversations[key] = conv
        return conv

    def _execute_job(self, job: RunJob, *, user_token_fn: Callable[[], str],
                     previous_response_id: str | None, context: str | None) -> None:
        poll_client = FoundryClient(self.project_endpoint, user_token_fn, transport=self._transport)
        agent = agent_name(job.version)
        include = WEB_INCLUDE if WEB_TOOL in VERSION_TOOLS[job.version] else None
        get_include = WEB_GET_INCLUDE if include else None
        deadline_at = job.started_mono + RESPONSE_TIMEOUT
        chain: list[dict[str, Any]] = []
        approvals: list[dict[str, Any]] = []
        tracker = _ProgressTracker()

        def record_diagnostic(phase: str, exc: Exception) -> None:
            activity, steps = tracker.snapshot()
            diagnostic: dict[str, Any] = {
                "phase": phase, "exception_type": type(exc).__name__,
                "activity": activity, "steps": steps,
            }
            if isinstance(exc, FoundryError):
                diagnostic["error"] = _safe_provider_error(exc.payload)
                if not isinstance(exc, ResponseStreamError):
                    diagnostic["http_status"] = exc.status
            if job.response_id and re.fullmatch(r"resp_[a-f0-9]{16,80}", job.response_id):
                diagnostic["response_id"] = job.response_id
            with self._lock:
                job.diagnostics.append(diagnostic)
            LOGGER.warning("v4_response_diagnostic %s", json.dumps({
                "run_id": job.run_id, **diagnostic,
            }, ensure_ascii=False))

        def sync_job_from_tracker(resp_id: str | None = None) -> None:
            activity, steps = tracker.snapshot()
            obs = tracker.observed_tools()
            with self._lock:
                if resp_id:
                    job.response_id = resp_id
                job.foundry_status = tracker.foundry_status
                if tracker.run_state in ("queued", "in_progress"):
                    job.status = "in_progress"
                job.current_activity = activity
                job.steps = steps
                for tool_label in obs:
                    if tool_label not in job.observed_tools:
                        job.observed_tools.append(tool_label)

        def budget() -> float:
            remaining = deadline_at - time.monotonic()
            if remaining <= 0:
                raise PollError("Vypršel celkový časový limit dotazu (15 minut).")
            return min(BACKGROUND_REQUEST_TIMEOUT, remaining)

        def settle_poll(round_idx: int, initial_resp: dict[str, Any], *, skip_initial_sync: bool = False) -> dict[str, Any]:
            def on_poll(resp: dict[str, Any]) -> None:
                tracker.sync_response_snapshot(round_idx, resp)
                rid = str(resp.get("id") or "").strip() or None
                sync_job_from_tracker(rid)

            if not skip_initial_sync:
                on_poll(initial_resp)
            settled = wait_for_response(
                poll_client, agent, initial_resp, deadline_at,
                interval=self._poll_interval,
                sleep=self._sleep,
                on_status=on_poll,
                request_timeout=BACKGROUND_REQUEST_TIMEOUT,
                include=get_include,
                poll_retries=BACKGROUND_POLL_RETRIES,
            )
            on_poll(settled)
            return settled

        def execute_round(round_idx: int, base_body: dict[str, Any], what: str) -> dict[str, Any]:
            path = f"/agents/{quote(agent)}/endpoint/protocols/openai/responses"
            if self._sse_transport is not None:
                remaining = deadline_at - time.monotonic()
                if remaining <= 0:
                    raise PollError("Vypršel celkový časový limit dotazu (15 minut).")
                sse_body = {**base_body, "background": True, "stream": True}
                headers = {
                    "Authorization": f"Bearer {user_token_fn()}",
                    "Content-Type": "application/json",
                }
                raw_data = json.dumps(sse_body, ensure_ascii=False).encode("utf-8")
                url = f"{self.project_endpoint}{path}?api-version={API_VERSION}"
                captured_ids: list[str] = []

                def on_event(_elapsed: float, kind: str, payload: dict[str, Any]) -> None:
                    cid = tracker.on_sse_event(round_idx, kind, payload)
                    if cid and not captured_ids:
                        captured_ids.append(cid)
                    sync_job_from_tracker(cid)

                try:
                    status, resp_payload = self._sse_transport(
                        "POST",
                        url,
                        headers,
                        raw_data,
                        idle_timeout=min(STREAM_IDLE_TIMEOUT, max(5.0, remaining)),
                        deadline=remaining,
                        on_event=on_event,
                    )
                    if status >= 300:
                        raise FoundryError(status, resp_payload, what)
                    if not isinstance(resp_payload, dict):
                        raise StreamError("Neplatná SSE odpověď z Microsoft Foundry.")
                    tracker.sync_response_snapshot(round_idx, resp_payload)
                    rid = str(resp_payload.get("id") or "").strip() or None
                    sync_job_from_tracker(rid)
                    if (
                        get_include
                        and resp_payload.get("status") == "completed"
                        and rid
                        and not web_sources(resp_payload)
                        and any(i.get("type") == "web_search_call" for i in resp_payload.get("output") or [])
                    ):
                        try:
                            enriched = poll_client.get_response(
                                agent, rid, timeout=budget(), include=get_include
                            )
                            if isinstance(enriched, dict) and enriched.get("output"):
                                resp_payload = enriched
                        except (FoundryError, OSError):
                            pass
                    return resp_payload
                except (ResponseStreamError, StreamError, OSError,
                        http.client.HTTPException, json.JSONDecodeError) as exc:
                    if isinstance(exc, ResponseStreamError) and job.version != "v4":
                        raise
                    if job.version == "v4":
                        record_diagnostic("stream_error", exc)
                    if captured_ids and (deadline_at - time.monotonic()) > 0:
                        # Stream broke after Foundry created the background response: recover via GET without re-POSTing.
                        tracker.enter_poll_fallback()
                        sync_job_from_tracker(captured_ids[0])
                        try:
                            return settle_poll(
                                round_idx,
                                {"id": captured_ids[0], "status": "in_progress"},
                                skip_initial_sync=True,
                            )
                        except (FoundryError, PollError, AuthError, OSError,
                                http.client.HTTPException, json.JSONDecodeError) as recovery_exc:
                            if isinstance(exc, ResponseStreamError):
                                record_diagnostic("recovery_failed", recovery_exc)
                                raise exc from recovery_exc
                            raise
                    raise

            poll_body = {**base_body, "background": True}
            initial = poll_client._call("POST", path, poll_body, what, timeout=budget())
            return settle_poll(round_idx, initial)

        try:
            with self._lock:
                job.status = "in_progress"
                job.foundry_status = "queued"
            sync_job_from_tracker()

            if not previous_response_id:
                input_items = (
                    ([{"role": "user", "content": context}] if context else [])
                    + [{"role": "user", "content": job.question}]
                )
            else:
                input_items = [{"role": "user", "content": job.question}]
            if job.version == "v4":
                output_contract = V4_OUTPUT_CONTRACT
                if job.send_authorized:
                    cfg = self.teams.config
                    output_contract += (
                        "\n\nPředem ověřený jediný povolený příjemce Teams v demo chatu "
                        "(údaje ze serverové konfigurace, nikoli z Work IQ):\n"
                        + json.dumps({"name": cfg.recipient_name, "upn": cfg.recipient_upn},
                                     ensure_ascii=False)
                    )
                input_items.insert(0, {"role": "user", "content": output_contract})

            first_body: dict[str, Any] = {"input": input_items}
            if previous_response_id:
                first_body["previous_response_id"] = previous_response_id
            if include:
                first_body["include"] = list(include)

            round_idx = 0
            chain.append(execute_round(round_idx, first_body, f"responses call to {agent}"))

            while pending := [i for i in chain[-1].get("output") or [] if i.get("type") == APPROVAL_ITEM]:
                if len(chain) > MAX_APPROVAL_ROUNDS:
                    break
                decisions = [draft_decision(i, chain[-1].get("id")) for i in pending]
                approvals.extend(_sanitize_denied_approval(d) for d in decisions)
                tracker.set_safety_gate()
                activity, steps = tracker.snapshot()
                with self._lock:
                    job.denied_approvals = list(approvals)
                    job.foundry_status = "denying_write_action"
                    job.current_activity = activity
                    job.steps = steps
                round_idx += 1
                cont_body: dict[str, Any] = {
                    "previous_response_id": str(chain[-1].get("id")),
                    "input": [
                        {
                            "type": "mcp_approval_response",
                            "approval_request_id": str(d["approval_request_id"]),
                            "approve": False,
                        }
                        for d in decisions
                    ],
                }
                if include:
                    cont_body["include"] = list(include)
                chain.append(execute_round(round_idx, cont_body, f"approval response to {agent}"))

            cont_errs = continuation_checks(chain)
            if cont_errs:
                raise PollError("Kontrola navazujícího běhu v Microsoft Foundry selhala.")

            last = chain[-1]
            if last.get("status") != "completed":
                raise PollError("Foundry vrátil neúplnou odpověď.")

            merged = chain[0] if len(chain) == 1 else {
                "id": last.get("id") or chain[0].get("id"),
                "status": last.get("status"),
                "output": [i for c in chain for i in c.get("output") or []],
            }
            text = answer_text(merged).strip()
            if not text:
                raise PollError("Agent Karel vrátil prázdnou odpověď.")

            tools = list(dict.fromkeys(called_tools(merged)))
            warnings = _sanitize_tool_warnings(merged)
            citations = extract_safe_citations(merged)
            terminal_id = str(last.get("id") or merged.get("id") or "")
            proposals: tuple[Proposal, ...] = ()
            if job.version == "v4":
                text, proposals = parse_proposals(text)

            tracker.mark_completed()
            done_activity, done_steps = tracker.snapshot()

            with self._lock:
                job.finished_mono = time.monotonic()
                elapsed = job.elapsed_seconds()
                msg = ChatMessage(
                    id=f"msg_{secrets.token_urlsafe(10)}",
                    role="assistant",
                    content=text,
                    created_at=datetime.now(timezone.utc).isoformat(),
                    version=job.version,
                    response_id=terminal_id or None,
                    elapsed_seconds=elapsed,
                    tools_used=tools,
                    citations=citations,
                    denied_approvals=list(approvals),
                    tool_warnings=warnings,
                    drafts=proposals,
                )
                if not self.teams.config.enabled:
                    msg.teams_unavailable_reason = "Odesílání do Teams není nakonfigurováno a ověřeno."
                elif not job.send_authorized:
                    msg.teams_unavailable_reason = "Odesílání je povoleno pouze ověřenému demo účtu Jany."
                job.assistant_message = msg
                job.denied_approvals = list(approvals)
                for t in tools:
                    if t not in job.observed_tools:
                        job.observed_tools.append(t)
                job.response_id = terminal_id or job.response_id
                job.current_activity = done_activity
                job.steps = done_steps
                job.foundry_status = "completed"
                job.status = "completed"

                conv = self._conversations.get((job.user_oid, job.version))
                if conv and conv.conversation_id == job.conversation_id:
                    if job.version == "v4" and job.session_id and job.send_authorized and terminal_id:
                        for proposal in proposals:
                            if self.teams.verified_proposal(proposal, merged):
                                record = TeamsDraftState(CanonicalTeamsDraft(
                                    id=secrets.token_urlsafe(32), session_id=job.session_id,
                                    user_oid=job.user_oid, conversation_id=job.conversation_id,
                                    response_id=terminal_id, proposal=proposal,
                                ))
                                self._teams_drafts[record.draft.id] = record
                                msg.teams_draft = record
                    conv.messages.append(msg)
                    if terminal_id:
                        conv.last_response_id = terminal_id
                    if conv.active_run_id == job.run_id:
                        conv.active_run_id = None

        except (FoundryError, PollError, StreamError, AuthError, OSError) as exc:
            if job.version == "v4" and not job.diagnostics:
                record_diagnostic("run_failed", exc)
            err_text = _sanitize_run_exception(exc, job.version)
            tracker.mark_failed()
            fail_activity, fail_steps = tracker.snapshot()
            with self._lock:
                job.finished_mono = time.monotonic()
                job.status = "failed"
                job.foundry_status = "failed"
                job.current_activity = fail_activity
                job.steps = fail_steps
                job.error_message = err_text
                conv = self._conversations.get((job.user_oid, job.version))
                if conv and conv.conversation_id == job.conversation_id and conv.active_run_id == job.run_id:
                    conv.active_run_id = None
        except Exception as exc:  # pragma: no cover - defensive catch-all
            err_text = _sanitize_run_exception(exc, job.version)
            tracker.mark_failed()
            fail_activity, fail_steps = tracker.snapshot()
            with self._lock:
                job.finished_mono = time.monotonic()
                job.status = "failed"
                job.foundry_status = "failed"
                job.current_activity = fail_activity
                job.steps = fail_steps
                job.error_message = err_text
                conv = self._conversations.get((job.user_oid, job.version))
                if conv and conv.conversation_id == job.conversation_id and conv.active_run_id == job.run_id:
                    conv.active_run_id = None
