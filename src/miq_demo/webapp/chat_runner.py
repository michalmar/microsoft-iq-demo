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

import secrets
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlsplit

from miq_demo.agent_definition import AGENT_VERSIONS, VERSION_TOOLS, agent_name
from miq_demo.foundry import FoundryClient, FoundryError, PollError, urllib_transport, wait_for_response
from miq_demo.scenario import Scenario, load_scenario
from miq_demo.smoke import (
    APPROVAL_ITEM,
    BACKGROUND_POLL_RETRIES,
    BACKGROUND_REQUEST_TIMEOUT,
    CALL_ITEMS,
    MAX_APPROVAL_ROUNDS,
    RESPONSE_TIMEOUT,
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
from miq_demo.webapp.auth import AuthError, redact_sensitive
from miq_demo.webapp.portal_data import VERSION_CATALOG

MAX_MESSAGE_CHARS = 4000
AGENT_CACHE_TTL = 60.0
POLL_INTERVAL_SECONDS = 3.0

TOOL_LABELS_CS = {
    "fabric": "📊 Fabric IQ",
    "fabric_iq": "📊 Fabric IQ",
    "fabric_data_agent": "📊 Fabric IQ",
    "foundry_iq": "📚 Foundry IQ",
    "azure_ai_search": "📚 Foundry IQ",
    "web": "🌐 Web IQ",
    "web_iq": "🌐 Web IQ",
    "web_search": "🌐 Web IQ",
    "web_search_preview": "🌐 Web IQ",
    "work_iq": "👥 Work IQ",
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


def _observed_tools_so_far(response: dict[str, Any]) -> list[str]:
    """Return ONLY real tool labels observed in Foundry's response output array (never simulated)."""
    found: list[str] = []
    for item in response.get("output") or []:
        t = item.get("type")
        if t in CALL_ITEMS or t == "mcp_list_tools":
            label = WEB_TOOL if t == "web_search_call" else str(item.get("server_label") or item.get("name") or "")
            if label and label not in found:
                found.append(label)
    return found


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

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "role": self.role,
            "content": self.content,
            "created_at": self.created_at,
            "version": self.version,
            "response_id": self.response_id,
            "elapsed_seconds": self.elapsed_seconds,
            "tools_used": list(self.tools_used),
            "tool_badges": [TOOL_LABELS_CS.get(t, t) for t in self.tools_used],
            "citations": list(self.citations),
            "denied_approvals": list(self.denied_approvals),
            "tool_warnings": list(self.tool_warnings),
        }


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
    denied_approvals: list[dict[str, Any]] = field(default_factory=list)
    error_message: str | None = None
    assistant_message: ChatMessage | None = None

    def elapsed_seconds(self, now_mono: float | None = None) -> float:
        end = self.finished_mono if self.finished_mono is not None else (time.monotonic() if now_mono is None else now_mono)
        return round(max(0.0, end - self.started_mono), 1)

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "version": self.version,
            "agent_name": agent_name(self.version),
            "conversation_id": self.conversation_id,
            "status": self.status,
            "foundry_status": self.foundry_status,
            "response_id": self.response_id,
            "elapsed_seconds": self.elapsed_seconds(),
            "observed_tools": list(self.observed_tools),
            "observed_tool_badges": [TOOL_LABELS_CS.get(t, t) for t in self.observed_tools],
            "denied_approvals": list(self.denied_approvals),
            "error_message": self.error_message,
            "assistant_message": self.assistant_message.to_dict() if self.assistant_message else None,
        }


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


def _send_turn_or_continue(client: FoundryClient, *, agent: str, text: str,
                           previous_response_id: str | None, context: str | None,
                           include: list[str] | None, background: bool, timeout: float) -> dict[str, Any]:
    """Start a new conversation turn or continue ``previous_response_id`` on the same agent."""
    if not previous_response_id:
        return client.create_response(
            agent, text, background=background, include=include, context=context, timeout=timeout,
        )
    body: dict[str, Any] = {
        "previous_response_id": previous_response_id,
        "input": [{"role": "user", "content": text}],
    }
    if background:
        body["background"] = True
    if include:
        body["include"] = list(include)
    return client._call(
        "POST", f"/agents/{agent}/endpoint/protocols/openai/responses", body,
        f"follow-up responses call to {agent}", timeout=timeout,
    )


class KarelChatService:
    """Thread-safe manager for per-user, per-version conversations and async Foundry runs."""

    def __init__(self, project_endpoint: str, scenario: Scenario | None = None,
                 transport: Any = urllib_transport,
                 poll_interval: float = POLL_INTERVAL_SECONDS,
                 sleep_fn: Callable[[float], None] = time.sleep):
        self.project_endpoint = project_endpoint.rstrip("/")
        self.scenario = scenario or load_scenario()
        self._transport = transport
        self._poll_interval = poll_interval
        self._sleep = sleep_fn
        self._lock = threading.Lock()
        self._conversations: dict[tuple[str, str], ConversationState] = {}
        self._runs: dict[str, RunJob] = {}

    def _validate_version(self, version: Any) -> str:
        v = str(version or "").strip()
        if v not in AGENT_VERSIONS:
            raise ChatValidationError(
                f"Nepovolená verze agenta {v!r}. Povoleny jsou pouze {', '.join(AGENT_VERSIONS)}.", 400
            )
        return v

    def get_all_conversations_view(self, user_oid: str) -> dict[str, Any]:
        return {
            "conversations": {
                v: self.get_conversation_view(user_oid, v)
                for v in AGENT_VERSIONS
            }
        }

    def get_conversation_view(self, user_oid: str, version: str) -> dict[str, Any]:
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
                "messages": [m.to_dict() for m in conv.messages],
                "active_run": active_run.to_dict() if active_run else None,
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
                  run_synchronously: bool = False) -> dict[str, Any]:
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
            "run": job.to_dict(),
        }

    def get_run(self, user_oid: str, run_id: str) -> dict[str, Any]:
        with self._lock:
            job = self._runs.get(str(run_id or ""))
            if job is None or job.user_oid != user_oid:
                raise ChatValidationError("Požadovaný běh nebyl nalezen.", 404)
            return job.to_dict()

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
        client = FoundryClient(self.project_endpoint, user_token_fn, transport=self._transport)
        agent = agent_name(job.version)
        include = WEB_INCLUDE if WEB_TOOL in VERSION_TOOLS[job.version] else None
        get_include = WEB_GET_INCLUDE if include else None
        deadline_at = job.started_mono + RESPONSE_TIMEOUT
        chain: list[dict[str, Any]] = []
        approvals: list[dict[str, Any]] = []

        def update_from_poll(resp: dict[str, Any]) -> None:
            with self._lock:
                if isinstance(resp.get("id"), str) and resp["id"]:
                    job.response_id = resp["id"]
                st = str(resp.get("status") or "in_progress")
                job.foundry_status = st
                if st in ("queued", "in_progress"):
                    job.status = "in_progress" if st == "in_progress" else "queued"
                for tool_label in _observed_tools_so_far(resp):
                    if tool_label not in job.observed_tools:
                        job.observed_tools.append(tool_label)

        def budget() -> float:
            remaining = deadline_at - time.monotonic()
            if remaining <= 0:
                raise PollError("Vypršel celkový časový limit dotazu (15 minut).")
            return min(BACKGROUND_REQUEST_TIMEOUT, remaining)

        def settle(initial_resp: dict[str, Any]) -> dict[str, Any]:
            update_from_poll(initial_resp)
            return wait_for_response(
                client, agent, initial_resp, deadline_at,
                interval=self._poll_interval,
                sleep=self._sleep,
                on_status=update_from_poll,
                request_timeout=BACKGROUND_REQUEST_TIMEOUT,
                include=get_include,
                poll_retries=BACKGROUND_POLL_RETRIES,
            )

        try:
            with self._lock:
                job.status = "in_progress"
                job.foundry_status = "queued"

            first_resp = _send_turn_or_continue(
                client, agent=agent, text=job.question,
                previous_response_id=previous_response_id,
                context=context, include=include, background=True, timeout=budget(),
            )
            chain.append(settle(first_resp))

            while pending := [i for i in chain[-1].get("output") or [] if i.get("type") == APPROVAL_ITEM]:
                if len(chain) > MAX_APPROVAL_ROUNDS:
                    break
                decisions = [draft_decision(i, chain[-1].get("id")) for i in pending]
                approvals.extend(decisions)
                with self._lock:
                    job.denied_approvals = list(approvals)
                    job.foundry_status = "denying_write_action"
                cont_resp = client.respond_to_approvals(
                    agent, str(chain[-1].get("id")),
                    {str(d["approval_request_id"]): False for d in decisions},
                    background=True, include=include, timeout=budget(),
                )
                chain.append(settle(cont_resp))

            cont_errs = continuation_checks(chain)
            if cont_errs:
                raise PollError("; ".join(cont_errs))

            last = chain[-1]
            if last.get("status") != "completed":
                err_detail = last.get("error") or f"status={last.get('status')!r}"
                raise PollError(f"Foundry vrátil neúplnou odpověď ({redact_sensitive(str(err_detail))[:240]}).")

            merged = chain[0] if len(chain) == 1 else {
                "id": last.get("id") or chain[0].get("id"),
                "status": last.get("status"),
                "output": [i for c in chain for i in c.get("output") or []],
            }
            text = answer_text(merged).strip()
            if not text:
                raise PollError("Agent Karel vrátil prázdnou odpověď.")

            tools = list(dict.fromkeys(called_tools(merged)))
            warnings = [redact_sensitive(w) for w in tool_errors(merged)]
            citations = extract_safe_citations(merged)
            terminal_id = str(last.get("id") or merged.get("id") or "")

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
                )
                job.assistant_message = msg
                job.denied_approvals = list(approvals)
                for t in tools:
                    if t not in job.observed_tools:
                        job.observed_tools.append(t)
                job.response_id = terminal_id or job.response_id
                job.foundry_status = "completed"
                job.status = "completed"

                conv = self._conversations.get((job.user_oid, job.version))
                if conv and conv.conversation_id == job.conversation_id:
                    conv.messages.append(msg)
                    if terminal_id:
                        conv.last_response_id = terminal_id
                    if conv.active_run_id == job.run_id:
                        conv.active_run_id = None

        except (FoundryError, PollError, AuthError, OSError) as exc:
            err_text = redact_sensitive(str(exc))
            with self._lock:
                job.finished_mono = time.monotonic()
                job.status = "failed"
                job.foundry_status = "failed"
                job.error_message = err_text[:500]
                conv = self._conversations.get((job.user_oid, job.version))
                if conv and conv.conversation_id == job.conversation_id and conv.active_run_id == job.run_id:
                    conv.active_run_id = None
        except Exception as exc:  # pragma: no cover - defensive catch-all
            err_text = redact_sensitive(f"Neočekávaná chyba běhu: {type(exc).__name__}: {exc}")
            with self._lock:
                job.finished_mono = time.monotonic()
                job.status = "failed"
                job.foundry_status = "failed"
                job.error_message = err_text[:500]
                conv = self._conversations.get((job.user_oid, job.version))
                if conv and conv.conversation_id == job.conversation_id and conv.active_run_id == job.run_id:
                    conv.active_run_id = None
