"""Minimal Foundry project data-plane client (agents + Responses), stdlib only.

Endpoints follow the documented Foundry (new) REST surface, ``api-version=v1``:
https://learn.microsoft.com/azure/foundry/agents/quickstarts/prompt-agent?pivots=rest-api
"""
from __future__ import annotations

import json
import subprocess
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Iterable
from typing import Any
from urllib.parse import quote, urlencode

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


TERMINAL_EVENTS = ("response.completed", "response.failed", "response.incomplete")
EventHook = Callable[[float, str, dict], None]


class StreamError(OSError):
    """The event stream broke off or ran past its deadline before a terminal response event."""


class ResponseStreamError(FoundryError):
    """An accepted stream emitted an error event, not an HTTP rejection."""

    def __init__(self, payload: Any):
        super().__init__(500, payload, "responses stream")


def read_sse_response(lines: Iterable[bytes | str], on_event: EventHook = lambda t, e, d: None,
                      clock: Callable[[], float] = time.monotonic, deadline: float | None = None) -> dict:
    """Final response object from a Responses API event stream (``stream: true``).

    Each event is reported as ``(elapsed seconds, event type, data)``. ``deadline`` bounds total seconds.
    """
    started = clock()
    event, data = "", []
    for raw in lines:
        line = (raw.decode("utf-8", "replace") if isinstance(raw, bytes) else raw).rstrip("\r\n")
        if deadline is not None and clock() - started > deadline:
            raise StreamError(f"no terminal response event within {deadline:.0f} s")
        if line.startswith("event:"):
            event = line[6:].strip()
        elif line.startswith("data:"):
            data.append(line[5:].strip())
        elif not line and data:
            payload = json.loads("\n".join(data))
            kind = event or payload.get("type", "")
            on_event(round(clock() - started, 1), kind, payload)
            if kind in TERMINAL_EVENTS:
                return payload["response"]
            if kind == "error":
                raise ResponseStreamError(payload)
            event, data = "", []
    raise StreamError("event stream ended without a terminal response event")


def urllib_sse_transport(method: str, url: str, headers: dict[str, str], body: bytes | None,
                         idle_timeout: float = 300, deadline: float | None = None,
                         on_event: EventHook = lambda t, e, d: None) -> tuple[int, Any]:
    """Like ``urllib_transport`` but reads a ``stream: true`` response; ``idle_timeout`` applies between reads."""
    req = urllib.request.Request(url, data=body, method=method, headers={**headers, "Accept": "text/event-stream"})
    try:
        with urllib.request.urlopen(req, timeout=idle_timeout) as resp:
            return resp.status, read_sse_response(resp, on_event, deadline=deadline)
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw) if raw else None
        except json.JSONDecodeError:
            return e.code, {"raw": raw.decode("utf-8", "replace")[:2000]}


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

    def _call(self, method: str, path: str, body: dict | None, what: str, ok_404: bool = False,
              timeout: float | None = None, query: str = "") -> Any:
        """``timeout`` (seconds) is passed to the transport only when given, e.g. a remaining-budget bound."""
        headers = {"Authorization": f"Bearer {self._token()}", "Content-Type": "application/json"}
        data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
        extra = {} if timeout is None else {"timeout": timeout}
        status, payload = self._transport(method, f"{self.endpoint}{path}?api-version={API_VERSION}{query}", headers, data,
                                          **extra)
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

    def create_response(self, agent: str, text: str, stream: bool = False, include: list[str] | None = None,
                        background: bool = False, timeout: float | None = None, context: str | None = None) -> dict:
        """``stream=True`` needs an SSE transport (``urllib_sse_transport``); it returns the final response.

        ``include`` asks for extra returned fields, e.g. ``web_search_call.action.sources`` (the URLs a web
        search returned, kept as provenance evidence). ``background=True`` (preview long-running mode) returns
        at once, usually ``queued``; ``wait_for_response`` polls it on the same agent endpoint. ``context`` (opt-in
        runner context) is sent as its own input message before the unchanged question ``text``.
        """
        body: dict[str, Any] = {"input": ([{"role": "user", "content": context}] if context else [])
                                + [{"role": "user", "content": text}]}
        if stream:
            body["stream"] = True
        if background:
            body["background"] = True
        if include:
            body["include"] = list(include)
        return self._call("POST", f"/agents/{quote(agent)}/endpoint/protocols/openai/responses", body,
                          f"responses call to {agent}", timeout=timeout)

    def respond_to_approvals(self, agent: str, previous_response_id: str, decisions: dict[str, bool],
                             stream: bool = False, include: list[str] | None = None,
                             background: bool = False, timeout: float | None = None) -> dict:
        """Continue ``previous_response_id`` with one ``mcp_approval_response`` per approval request id.

        The returned response holds only the new output items (the earlier ones stay in the previous response).
        """
        body: dict[str, Any] = {"previous_response_id": previous_response_id, "input": [
            {"type": "mcp_approval_response", "approval_request_id": rid, "approve": ok}
            for rid, ok in decisions.items()]}
        if stream:
            body["stream"] = True
        if background:
            body["background"] = True
        if include:
            body["include"] = list(include)
        return self._call("POST", f"/agents/{quote(agent)}/endpoint/protocols/openai/responses", body,
                          f"approval response to {agent}", timeout=timeout)

    def get_response(self, agent: str, response_id: str, timeout: float | None = None,
                     include: list[str] | None = None) -> dict:
        """The stored response, read on the agent endpoint the documented background samples poll.

        ``include`` is the retrieve query array (``include[]=…``, as the OpenAI SDK sends it); without it a stored
        response comes back without the extra fields the create asked for (e.g. web search sources).
        """
        query = "".join(f"&{urlencode({'include[]': i})}" for i in include or ())
        return self._call("GET", f"/agents/{quote(agent)}/endpoint/protocols/openai/responses/{quote(response_id)}",
                          None, f"get response {response_id} of {agent}", timeout=timeout, query=query)


PENDING_STATUSES = ("queued", "in_progress")
KNOWN_STATUSES = PENDING_STATUSES + ("completed", "failed", "incomplete", "cancelled")


class PollError(OSError):
    """A background response could not be followed: no id, an unknown status or an uncorrelated poll result."""


class PollTimeout(PollError):
    """The total deadline passed before a background response was settled (nothing is cancelled or retried)."""


def check_response(response: Any, expected_id: str | None = None) -> dict:
    """``response`` if it is a well-formed envelope, ``PollError`` otherwise.

    Well-formed: a non-empty string id (``expected_id`` when given), a known status, and no ``error`` unless the
    status is ``failed`` (a non-failed response carrying an error is contradictory, so it is not evaluated).
    """
    rid = response.get("id") if isinstance(response, dict) else None
    if not isinstance(rid, str) or not rid:
        raise PollError(f"response has no string id: {json.dumps(response, ensure_ascii=False)[:200]}")
    if expected_id is not None and rid != expected_id:
        raise PollError(f"polled {expected_id} but got response {rid!r}")
    if response.get("status") not in KNOWN_STATUSES:
        raise PollError(f"response {rid} has unknown status {response.get('status')!r}")
    if response.get("error") and response["status"] != "failed":
        raise PollError(f"response {rid} has status {response['status']!r} but carries an error: "
                        f"{json.dumps(response['error'], ensure_ascii=False)[:300]}")
    return response


def is_transient_connection_error(e: BaseException) -> bool:
    """A connection-level failure (refused, reset, aborted), bare or wrapped in ``URLError``; not an HTTP status,
    a timeout or a malformed result. The cause of such a failure is not inferred."""
    if isinstance(e, urllib.error.HTTPError):
        return False
    if isinstance(e, urllib.error.URLError):
        e = e.reason if isinstance(e.reason, BaseException) else e
    return isinstance(e, ConnectionError)


def wait_for_response(client: Any, agent: str, response: dict, deadline_at: float, interval: float = 5.0,
                      clock: Callable[[], float] = time.monotonic, sleep: Callable[[float], None] = time.sleep,
                      on_status: Callable[[dict], None] = lambda r: None,
                      request_timeout: float | None = None, include: list[str] | None = None,
                      poll_retries: int = 0, on_poll_error: Callable[[dict], None] = lambda e: None,
                      retry_backoff: float = 5.0, retry_backoff_cap: float = 30.0) -> dict:
    """Poll a background response until it leaves ``queued``/``in_progress``; any other status is returned as is.

    ``deadline_at`` is an absolute ``clock()`` time and is total: no GET starts at or after it, a GET that
    returns at or after it is not accepted, and with ``request_timeout`` each GET is bounded by the remaining budget.
    Every response must carry the polled id and a known status. Only GETs are sent: nothing is re-posted, and an
    error reading the response (e.g. 404) raises ``FoundryError`` at once.

    ``poll_retries`` re-sends the same idempotent GET (same id, same ``include``) after a connection failure only
    (``is_transient_connection_error``), with capped backoff and inside the same ``deadline_at``; HTTP errors,
    timeouts and malformed results are never retried. Each failed GET is reported to ``on_poll_error`` (error
    text, attempt, ``exhausted``). Failures are counted over the whole wait for this response id (a successful poll
    does not reset the count); failure number ``poll_retries + 1`` raises the original error.
    """
    check_response(response)
    rid = response["id"]
    failed = 0
    interval_now = interval
    while response["status"] in PENDING_STATUSES:
        if deadline_at - clock() <= 0:
            raise PollTimeout(f"response {rid} still {response['status']!r} at the total deadline")
        sleep(min(interval_now, deadline_at - clock()))
        remaining = deadline_at - clock()
        if remaining <= 0:
            raise PollTimeout(f"response {rid} still {response['status']!r} at the total deadline")
        extra = {} if request_timeout is None else {"timeout": min(request_timeout, remaining)}
        if include:
            extra["include"] = include
        try:
            polled = client.get_response(agent, rid, **extra)
        except OSError as e:
            if not is_transient_connection_error(e):
                raise
            failed += 1
            exhausted = failed > poll_retries
            on_poll_error({"response_id": rid, "attempt": failed, "error": f"{type(e).__name__}: {e}",
                           "exhausted": exhausted})
            if exhausted:
                raise
            interval_now = min(retry_backoff * 2 ** (failed - 1), retry_backoff_cap)
            continue
        interval_now = interval
        if clock() >= deadline_at:
            raise PollTimeout(f"response {rid} was read only at or after the total deadline; not accepted")
        response = check_response(polled, rid)
        on_status(response)
    return response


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
