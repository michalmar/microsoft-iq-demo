from __future__ import annotations

import base64
import json
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from miq_demo.foundry import read_sse_response
from miq_demo.webapp.auth import (
    AuthConfig,
    AuthError,
    EntraAuthManager,
    ManagedIdentityProvider,
    redact_sensitive,
)
from miq_demo.webapp.chat_runner import AgentRegistryProbe, ChatValidationError, KarelChatService
from miq_demo.webapp.portal_data import build_portal_payload
from miq_demo.webapp.server import WebAppContext, create_http_server
from miq_demo.webapp.teams import TeamsConfig, TeamsDelivery


def _make_jwt(claims: dict[str, Any]) -> str:
    header = base64.urlsafe_b64encode(json.dumps({"alg": "RS256", "typ": "JWT"}).encode()).rstrip(b"=").decode()
    body = base64.urlsafe_b64encode(json.dumps(claims).encode()).rstrip(b"=").decode()
    return f"{header}.{body}.sig"


class FakeMIProvider(ManagedIdentityProvider):
    def __init__(self, config: AuthConfig) -> None:
        super().__init__(config, http_get=lambda u, h: (200, {}))
        self.requested_scopes: list[str] = []
        self.token_error: OSError | None = None

    @property
    def mode(self) -> str:
        return "aca-managed-identity"

    def get_token(self, scope_or_resource: str) -> str:
        if self.token_error:
            raise self.token_error
        self.requested_scopes.append(scope_or_resource)
        return f"mi-assertion-for-{scope_or_resource}"


def test_portal_payload_matches_baseline_without_spoiling_workiq_or_contracts() -> None:
    payload = build_portal_payload()

    assert "Contoso Moravia" in payload["company"]["name"]
    assert payload["kpis"]["stock_units"] == 3000
    assert payload["kpis"]["daily_consumption_units"] == 600
    assert payload["kpis"]["stock_cover_days"] == 5
    assert payload["kpis"]["net_shortage_units"] == 9600
    assert payload["kpis"]["at_risk_orders_count"] == 6
    assert payload["kpis"]["at_risk_total_czk"] == 21_620_000
    order_by_id = {str(o["id"]).lstrip("#"): o for o in payload["orders"]}
    assert "4711" in order_by_id
    assert order_by_id["4711"]["value_czk"] == 8_900_000
    assert [v["version"] for v in payload["versions"]] == ["v0", "v1", "v2", "v3", "v4"]

    serialized = json.dumps(payload, ensure_ascii=False)
    for forbidden in ("6000", "6 000", "94400", "94 400", "Martina", "Pavel", "Klaus", "písemný souhlas"):
        assert forbidden not in serialized


def test_clawpilot_theme_compliance_in_index_html() -> None:
    html_path = (
        Path(__file__).resolve().parents[1]
        / "src"
        / "miq_demo"
        / "webapp"
        / "static"
        / "index.html"
    )
    html = html_path.read_text(encoding="utf-8")

    assert html.index('new URLSearchParams(window.location.search).get("scoutTheme")') < html.index("<style>")
    assert "prefers-color-scheme" not in html.split("<style>", 1)[0]
    assert 'localStorage.getItem("cm_user_theme")' in html.split("<style>", 1)[0]
    assert ":root {" in html
    assert 'html[data-theme="dark"] {' in html

    style_match = re.search(r"<style>(.*?)</style>", html, flags=re.DOTALL)
    assert style_match is not None
    css = style_match.group(1)

    stripped = re.sub(r":root\s*\{[^}]*\}", "", css, count=1)
    stripped = re.sub(r'html\[data-theme="dark"\]\s*\{[^}]*\}', "", stripped, count=1)

    assert re.search(r"#[0-9a-fA-F]{3,8}\b", stripped) is None
    assert re.search(r"\brgba?\s*\(", stripped) is None
    assert re.search(r"\bhsla?\s*\(", stripped) is None

    app_js = (html_path.parent / "app.js").read_text(encoding="utf-8")
    assert "empty-chat" not in html
    assert "empty-chat" not in app_js


def test_redact_sensitive_scrubs_tokens_cookies_and_callback_params() -> None:
    raw = (
        'GET /auth/callback?code=secretcode123&state=secretstate456 HTTP/1.1 '
        'Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.secret '
        'Cookie: miq_session=s1.sig; miq_oauth_state=st1.sig '
        'client_assertion=my-fic-jwt refresh_token=rt-999'
    )
    cleaned = redact_sensitive(raw)
    assert "secretcode123" not in cleaned
    assert "secretstate456" not in cleaned
    assert "eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9" not in cleaned
    assert "s1.sig" not in cleaned
    assert "my-fic-jwt" not in cleaned
    assert "rt-999" not in cleaned


def test_entra_pkce_and_federated_identity_exchange() -> None:
    cfg = AuthConfig(
        tenant_id="a7b1484c-f66a-496a-b1cf-35631a50396c",
        client_id="app-client-id-123",
        uami_client_id="uami-client-123",
        public_base_url="https://ca-miq-webapp.example.azurecontainerapps.io",
        cookie_secure=True,
    )
    mi = FakeMIProvider(cfg)
    posted_forms: list[dict[str, str]] = []

    captured_nonce: list[str] = []

    def fake_form_post(url: str, data: dict[str, str]) -> tuple[int, dict[str, Any]]:
        posted_forms.append(dict(data))
        id_token = _make_jwt(
            {
                "tid": "a7b1484c-f66a-496a-b1cf-35631a50396c",
                "iss": "https://login.microsoftonline.com/a7b1484c-f66a-496a-b1cf-35631a50396c/v2.0",
                "aud": "app-client-id-123",
                "oid": "jana-oid-001",
                "name": "Jana Králová",
                "preferred_username": "jana.kralova@mngenvmcap372348.onmicrosoft.com",
                "nonce": captured_nonce[0],
                "exp": time.time() + 3600,
            }
        )
        return 200, {
            "access_token": "delegated-foundry-token-jana",
            "refresh_token": "refresh-token-jana",
            "expires_in": 3600,
            "id_token": id_token,
        }

    auth = EntraAuthManager(cfg, mi, form_post=fake_form_post)

    authorize_url, signed_state = auth.start_login("https://ca-miq-webapp.example.azurecontainerapps.io")
    parsed_url = urllib.parse.urlparse(authorize_url)
    qs = urllib.parse.parse_qs(parsed_url.query)
    captured_nonce.append(qs["nonce"][0])

    assert parsed_url.netloc == "login.microsoftonline.com"
    assert "/a7b1484c-f66a-496a-b1cf-35631a50396c/oauth2/v2.0/authorize" in parsed_url.path
    assert qs["code_challenge_method"] == ["S256"]
    assert "https://ai.azure.com/user_impersonation" in qs["scope"][0]

    session, signed_session = auth.complete_login(
        code="auth-code-xyz",
        state=qs["state"][0],
        signed_state_cookie=signed_state,
    )
    assert mi.requested_scopes == ["api://AzureADTokenExchange/.default"]
    assert posted_forms[0]["client_assertion_type"] == "urn:ietf:params:oauth:client-assertion-type:jwt-bearer"
    assert posted_forms[0]["client_assertion"] == "mi-assertion-for-api://AzureADTokenExchange/.default"
    assert "code_verifier" in posted_forms[0]
    assert session.user_oid == "jana-oid-001"
    assert session.user_upn == "jana.kralova@mngenvmcap372348.onmicrosoft.com"

    loaded = auth.get_session(signed_session)
    assert loaded is not None
    assert auth.user_token_provider(loaded)() == "delegated-foundry-token-jana"
    auth.verify_csrf(loaded, loaded.csrf_token)
    with pytest.raises(AuthError):
        auth.verify_csrf(loaded, "wrong-csrf")


def test_version_and_user_isolation_plus_readonly_approval_denial() -> None:
    calls: list[dict[str, Any]] = []

    def fake_transport(
        method: str,
        url: str,
        headers: dict[str, str],
        body: bytes | None,
        timeout: float = 300,
    ) -> tuple[int, dict[str, Any]]:
        parsed_body = json.loads(body.decode("utf-8")) if body else None
        calls.append({"method": method, "url": url, "headers": dict(headers), "body": parsed_body})
        path = urllib.parse.urlparse(url).path

        if method == "POST" and "/agents/karel-v0/endpoint/protocols/openai/responses" in path:
            return 200, {"id": "resp-v0-1", "status": "in_progress", "output": []}

        if method == "GET" and path.endswith("/responses/resp-v0-1"):
            return 200, {
                "id": "resp-v0-1",
                "status": "completed",
                "output": [
                    {
                        "type": "message",
                        "content": [{"type": "output_text", "text": "Obecná odpověď v0 bez firemních dat."}],
                    }
                ],
            }

        if method == "POST" and "/agents/karel-v4/endpoint/protocols/openai/responses" in path:
            assert parsed_body is not None
            if parsed_body.get("previous_response_id") == "resp-v4-approval":
                approval_items = parsed_body.get("input", [])
                assert approval_items[0]["type"] == "mcp_approval_response"
                assert approval_items[0]["approve"] is False
                return 200, {
                    "id": "resp-v4-final",
                    "status": "completed",
                    "output": [
                        {
                            "type": "mcp_call",
                            "server_label": "work_iq",
                            "name": "ask_work_iq",
                            "output": "Tailwind max 6000 ks",
                        },
                        {
                            "type": "message",
                            "content": [
                                {
                                    "type": "output_text",
                                    "text": "Doporučení v4 [ČNB](https://www.cnb.cz/kurz) a [bad](javascript:alert(1))",
                                    "annotations": [
                                        {"type": "url_citation", "url": "javascript:evil()", "title": "Evil"},
                                        {"type": "url_citation", "url": "https://www.cnb.cz/kurz", "title": "ČNB"},
                                        {"type": "file_citation", "filename": "Smlouva_Northwind.pdf"},
                                    ],
                                }
                            ],
                        },
                    ],
                }

            return 200, {
                "id": "resp-v4-approval",
                "status": "completed",
                "output": [
                    {
                        "type": "mcp_approval_request",
                        "id": "apr-1",
                        "server_label": "work_iq",
                        "name": "do_action",
                    }
                ],
            }

        raise AssertionError(f"Unexpected call: {method} {url}")

    service = KarelChatService(
        "https://ais-miq.services.ai.azure.com/api/projects/miq-demo",
        transport=fake_transport,
        poll_interval=0.01,
        sleep_fn=lambda _: None,
    )

    canonical_q = "Northwind posouvá dodávky K-200 o 3 týdny. Co mám udělat?"
    v0_started = service.start_run(
        user_oid="oid-jana",
        version="v0",
        message=canonical_q,
        user_token_fn=lambda: "jana-delegated-jwt",
        run_synchronously=True,
    )
    run_v0 = service.get_run("oid-jana", v0_started["run"]["run_id"])
    assert run_v0["status"] == "completed"

    v0_post = next(c for c in calls if "/agents/karel-v0/" in c["url"] and c["method"] == "POST")
    assert v0_post["body"]["input"] == [{"role": "user", "content": canonical_q}]
    assert "instructions" not in v0_post["body"]
    assert v0_post["headers"]["Authorization"] == "Bearer jana-delegated-jwt"

    with pytest.raises(ChatValidationError) as exc_info:
        service.get_run("oid-other", v0_started["run"]["run_id"])
    assert exc_info.value.status == 404
    assert service.get_conversation_view("oid-other", "v0")["messages"] == []

    v4_started = service.start_run(
        user_oid="oid-jana",
        version="v4",
        message=canonical_q,
        user_token_fn=lambda: "jana-delegated-jwt",
        run_synchronously=True,
    )
    run_v4 = service.get_run("oid-jana", v4_started["run"]["run_id"])
    assert run_v4["status"] == "completed"
    assert len(run_v4["denied_approvals"]) == 1

    all_views = service.get_all_conversations_view("oid-jana")["conversations"]
    assert all_views["v0"]["conversation_id"] != all_views["v4"]["conversation_id"]
    v4_msg = all_views["v4"]["messages"][-1]
    assert "work_iq" in v4_msg["tools_used"]
    web_urls = [c["url"] for c in v4_msg["citations"] if c["url"]]
    assert web_urls == ["https://www.cnb.cz/kurz"]
    assert any(c["title"] == "Smlouva_Northwind.pdf" for c in v4_msg["citations"])

    service.reset_conversation("oid-jana", "v0")
    after_reset = service.get_all_conversations_view("oid-jana")["conversations"]
    assert after_reset["v0"]["messages"] == []
    assert len(after_reset["v4"]["messages"]) == 2

    # Stale conversation_id must return 409 Conflict
    with pytest.raises(ChatValidationError) as stale_exc:
        service.start_run(
            user_oid="oid-jana",
            version="v0",
            message=canonical_q,
            conversation_id="stale-conv-id",
            user_token_fn=lambda: "jana-delegated-jwt",
            run_synchronously=True,
        )
    assert stale_exc.value.status == 409


def test_http_server_enforces_401_and_csrf() -> None:
    cfg = AuthConfig(
        tenant_id="a7b1484c-f66a-496a-b1cf-35631a50396c",
        client_id="client-123",
        uami_client_id="uami-123",
        cookie_secure=False,
    )
    mi = FakeMIProvider(cfg)
    auth = EntraAuthManager(cfg, mi)
    probe = AgentRegistryProbe(
        "https://ais-miq.services.ai.azure.com/api/projects/miq-demo",
        mi.get_foundry_app_token,
        transport=lambda m, u, h, b, **kw: (
            200,
            {"name": "karel-v0", "versions": {"latest": {"version": "8", "definition": {"model": "gpt-6.1-sol"}}}},
        ),
    )
    chat = KarelChatService(
        "https://ais-miq.services.ai.azure.com/api/projects/miq-demo",
        transport=lambda m, u, h, b, **kw: (200, {}),
    )
    from miq_demo.scenario import load_scenario

    ctx = WebAppContext(
        auth_config=cfg,
        mi=mi,
        auth=auth,
        agents=probe,
        chat=chat,
        scenario=load_scenario(),
    )
    server = create_http_server("127.0.0.1", 0, ctx=ctx)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/healthz") as resp:
            assert resp.status == 200
            health = json.loads(resp.read().decode("utf-8"))
            assert health["status"] == "ok"

        for protected in ("/api/portal", "/api/agents", "/api/chat/conversations"):
            with pytest.raises(urllib.error.HTTPError) as exc_info:
                urllib.request.urlopen(f"http://127.0.0.1:{port}{protected}")
            assert exc_info.value.code == 401

        sess, signed_cookie = auth.create_direct_session(
            user_oid="oid-jana",
            user_upn="jana.kralova@mngenvmcap372348.onmicrosoft.com",
            user_name="Jana Králová",
            foundry_access_token="tok",
        )

        req_bad_csrf = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/chat/conversations/reset",
            data=json.dumps({"version": "v0"}).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Cookie": f"miq_session={signed_cookie}",
                "X-CSRF-Token": "wrong",
            },
            method="POST",
        )
        with pytest.raises(urllib.error.HTTPError) as csrf_err:
            urllib.request.urlopen(req_bad_csrf)
        assert csrf_err.value.code == 403

        req_good_csrf = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/chat/conversations/reset",
            data=json.dumps({"version": "v0"}).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Cookie": f"miq_session={signed_cookie}",
                "X-CSRF-Token": sess.csrf_token,
            },
            method="POST",
        )
        with urllib.request.urlopen(req_good_csrf) as ok_resp:
            assert ok_resp.status == 200
    finally:
        server.shutdown()
        server.server_close()


TEAMS_BODY = (
    "Pavle, prosím o schválení nákupu 6 000 ks od Tailwind za 72 000 EUR.\n"
    'Rozhodnutí potřebuji pro poradu vedení; potvrď prosím variantu "A" & termín.\n'
    "<Toto je prostý text, nikoli HTML.>"
)
PAVEL_EVIDENCE = (
    "Pavel Svoboda <pavel@example.test>, 2026-11-26T08:00:00Z: "
    "Zastupuji CFO a schvaluji tento nákup."
)
VERIFIED_TEAMS_CONFIG = TeamsConfig(
    tenant_id="test-tenant", sender_oid="oid-jana", sender_upn="jana@example.test",
    sender_name="Jana Králová", recipient_oid="oid-pavel", recipient_upn="pavel@example.test",
    recipient_name="Pavel Svoboda", chat_id="19:jana-pavel@thread.v2", chat_verified=True,
)


def _v4_draft_answer() -> str:
    return json.dumps({
        "contract": "karel-v4-drafts-v1",
        "answer": "## Rozhodnutí\nNákup musí schválit zástup CFO. 👥 Work IQ",
        "drafts": [
            {"type": "email", "title": "E-mail pro externího partnera",
             "body": "Předmět: Dodávka\nDobrý den, prosím o potvrzení termínu dodávky."},
            {"type": "teams", "title": "Zpráva v Teams pro Pavla Svobodu",
             "recipient": {"name": "Pavel Svoboda", "upn": "pavel@example.test",
                           "evidence": PAVEL_EVIDENCE},
             "body": TEAMS_BODY},
            {"type": "meeting", "title": "Pozvánka na poradu vedení",
             "body": "Porada vedení, termín k potvrzení. Agenda: rizika dodávky a schválení nákupu."},
        ],
    }, ensure_ascii=False)


class WebDemoHTTP:
    """Real application HTTP, with only Entra/Foundry/Graph boundary responses simulated."""

    def __init__(self, *, graph_token: str = "graph-jana",
                 config: TeamsConfig = VERIFIED_TEAMS_CONFIG,
                 user_oid: str = "oid-jana", user_upn: str = "jana@example.test",
                 tenant_id: str = "test-tenant",
                 mi_factory: Callable[[AuthConfig], ManagedIdentityProvider] | None = None,
                 stream: bool = False, user_context_only: bool = False) -> None:
        self.output_text = _v4_draft_answer()
        self.user_context_only = user_context_only
        self.stream_events: list[tuple[str, dict[str, Any]]] | None = None
        self.foundry_http_status = 200
        self.foundry_get_http_status = 200
        self.response_status = "completed"
        self.foundry_calls: list[dict[str, Any]] = []
        self.graph_calls: list[dict[str, Any]] = []
        self.entra_forms: list[dict[str, str]] = []
        self.entra_error: OSError | None = None
        self.login_nonce = ""
        self.login_oid = "oid-jana"
        self.login_upn = "jana@example.test"
        self.login_scope = "ChatMessage.Send"
        self.graph_expires_in = 3600
        self.workiq_status = "completed"
        self.workiq_output = PAVEL_EVIDENCE
        self.foundry_entered = threading.Event()
        self.foundry_release: threading.Event | None = None
        self.graph_response: Callable[[], tuple[int, dict[str, Any]]] = lambda: (201, {"id": "graph-message-1"})
        self.cfg = AuthConfig(tenant_id=tenant_id, client_id="test-client", cookie_secure=False)
        self.mi = FakeMIProvider(self.cfg)
        mi = mi_factory(self.cfg) if mi_factory else self.mi
        self.auth = EntraAuthManager(self.cfg, mi, form_post=self.entra_transport)
        self.session, self.cookie = self.auth.create_direct_session(
            user_oid=user_oid, user_upn=user_upn, user_name="Jana Králová",
            foundry_access_token="foundry-jana",
            graph_access_token=graph_token,
        )
        self.chat = KarelChatService(
            "https://foundry.example.test/api/projects/demo",
            transport=self.foundry_transport, poll_interval=0,
            sse_transport=self.foundry_stream_transport if stream else None,
            teams=TeamsDelivery(config, transport=self.graph_transport),
        )
        from miq_demo.scenario import load_scenario
        ctx = WebAppContext(
            auth_config=self.cfg, mi=mi, auth=self.auth,
            agents=AgentRegistryProbe("", lambda: "unused"),
            chat=self.chat, scenario=load_scenario(),
        )
        self.server = create_http_server("127.0.0.1", 0, ctx=ctx)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"

    def foundry_transport(self, method: str, url: str, headers: dict[str, str],
                          body: bytes | None, **kwargs: Any) -> tuple[int, dict[str, Any]]:
        self.foundry_calls.append({"method": method, "url": url, "headers": headers,
                                   "body": json.loads(body) if body else None})
        if self.foundry_http_status >= 300:
            return self.foundry_http_status, {"error": {"code": "server_error"}}
        if method == "GET" and self.foundry_get_http_status >= 300:
            return self.foundry_get_http_status, {"error": {
                "type": "invalid_request_error", "message": "Private retrieval failure.",
            }}
        request = json.loads(body) if body else {}
        if self.user_context_only and any(
            item.get("role") in ("developer", "system") for item in request.get("input", [])
        ):
            return 400, {"error": {"code": "invalid_request_error",
                                  "message": "Fixture rejects privileged instruction input."}}
        if self.foundry_release is not None:
            self.foundry_entered.set()
            assert self.foundry_release.wait(5)
        return 200, {
            "id": (urllib.parse.urlsplit(url).path.rsplit("/", 1)[-1]
                   if method == "GET" else f"response-{len(self.foundry_calls)}"),
            "status": self.response_status,
            "output": [
                {"type": "mcp_call", "server_label": "work_iq", "name": "fetch",
                 "output": self.workiq_output, "status": self.workiq_status},
                {"type": "message", "content": [
                    {"type": "output_text", "text": self.output_text,
                     "annotations": [{"type": "url_citation", "url": "https://example.test/evidence",
                                      "title": "Podklad pro poradu"}]},
                ]},
            ],
        }

    def foundry_stream_transport(self, method: str, url: str, headers: dict[str, str],
                                 body: bytes | None, **kwargs: Any) -> tuple[int, dict[str, Any]]:
        status, response = self.foundry_transport(method, url, headers, body, **kwargs)
        if status < 300 and self.stream_events is not None:
            lines = [line for kind, payload in self.stream_events for line in (
                f"event: {kind}\n", f"data: {json.dumps(payload)}\n", "\n",
            )]
            return status, read_sse_response(lines, on_event=kwargs["on_event"])
        return status, response

    def graph_transport(self, method: str, url: str, headers: dict[str, str],
                        body: bytes | None, timeout: float) -> tuple[int, dict[str, Any]]:
        self.graph_calls.append({"method": method, "url": url, "headers": headers,
                                 "body": json.loads(body) if body else None})
        return self.graph_response()

    def entra_transport(self, url: str, form: dict[str, str]) -> tuple[int, dict[str, Any]]:
        self.entra_forms.append(dict(form))
        if self.entra_error:
            raise self.entra_error
        return 200, {
            "access_token": "graph-from-refresh" if form["grant_type"] == "refresh_token" else "graph-from-consent",
            "refresh_token": "graph-refresh",
            "scope": self.login_scope,
            "expires_in": self.graph_expires_in,
            "id_token": _make_jwt({
                "tid": "test-tenant", "iss": "https://login.microsoftonline.com/test-tenant/v2.0",
                "aud": "test-client", "oid": self.login_oid, "preferred_username": self.login_upn,
                "name": "Jana Králová", "nonce": self.login_nonce, "exp": time.time() + 3600,
            }),
        }

    def redirect(self, path: str, *, state_cookie: str = "") -> tuple[int, str, Any]:
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, req: Any, fp: Any, code: int, msg: str,
                                 headers: Any, newurl: str) -> None:
                return None
        req = urllib.request.Request(self.base + path, headers={
            "Cookie": f"miq_session={self.cookie}; {state_cookie}",
        })
        try:
            response = urllib.request.build_opener(NoRedirect()).open(req, timeout=5)
        except urllib.error.HTTPError as exc:
            response = exc
        with response:
            return response.status, response.headers.get("Location", ""), response.headers

    def connect_graph(self) -> int:
        status, location, headers = self.redirect("/auth/teams/login")
        assert status == 302
        params = urllib.parse.parse_qs(urllib.parse.urlsplit(location).query)
        self.login_nonce = params["nonce"][0]
        status, _, _ = self.redirect(
            "/auth/callback?" + urllib.parse.urlencode({"code": "graph-code", "state": params["state"][0]}),
            state_cookie=headers.get("Set-Cookie").split(";", 1)[0],
        )
        return status

    def request(self, path: str, body: dict[str, Any] | None = None, *,
                cookie: str | None = None, csrf: str | None = None) -> tuple[int, dict[str, Any]]:
        req = urllib.request.Request(
            self.base + path, method="POST" if body is not None else "GET",
            data=json.dumps(body).encode() if body is not None else None,
            headers={"Content-Type": "application/json",
                     "Cookie": f"miq_session={self.cookie if cookie is None else cookie}",
                     "X-CSRF-Token": self.session.csrf_token if csrf is None else csrf},
        )
        try:
            response = urllib.request.urlopen(req, timeout=5)
        except urllib.error.HTTPError as exc:
            response = exc
        with response:
            return response.status, json.loads(response.read())

    def complete(self, version: str = "v4", *, expected_status: str = "completed") -> dict[str, Any]:
        status, started = self.request("/api/chat/runs", {"version": version, "message": "Podklad pro poradu"})
        assert status == 202
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            status, run = self.request(f"/api/chat/runs/{started['run']['run_id']}")
            assert status == 200
            if run["status"] not in ("queued", "in_progress"):
                assert run["status"] == expected_status, run
                return run
            time.sleep(0.01)
        pytest.fail("Local HTTP fixture did not complete")

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)


@pytest.fixture
def web_demo() -> Iterator[WebDemoHTTP]:
    demo = WebDemoHTTP()
    try:
        yield demo
    finally:
        demo.close()


@pytest.fixture
def web_demo_factory() -> Iterator[Callable[..., WebDemoHTTP]]:
    demos: list[WebDemoHTTP] = []

    def create(**kwargs: Any) -> WebDemoHTTP:
        demo = WebDemoHTTP(**kwargs)
        demos.append(demo)
        return demo
    try:
        yield create
    finally:
        for demo in demos:
            demo.close()


def test_http_v4_completed_answer_preserves_readable_drafts_and_citations(web_demo: WebDemoHTTP) -> None:
    run = web_demo.complete()
    msg = run["assistant_message"]
    assert msg["content"] == "## Rozhodnutí\nNákup musí schválit zástup CFO. 👥 Work IQ"
    assert [d["type"] for d in msg["drafts"]] == ["email", "teams", "meeting"]
    assert msg["drafts"][1]["body"] == TEAMS_BODY
    assert all(d["label"] == "Neodeslaný a neuložený návrh" for d in msg["drafts"])
    assert msg["citations"][0]["url"] == "https://example.test/evidence"
    status, history = web_demo.request("/api/chat/conversations?version=v4")
    assert status == 200
    assert history["messages"][-1] == msg


@pytest.mark.parametrize("unknown_fields", [
    ("upn",), ("name", "upn", "evidence"),
])
def test_http_unknown_teams_identity_keeps_all_complete_drafts_without_send_action(
    web_demo: WebDemoHTTP, unknown_fields: tuple[str, ...],
) -> None:
    payload = json.loads(_v4_draft_answer())
    for name in unknown_fields:
        payload["drafts"][1]["recipient"][name] = None
    web_demo.output_text = json.dumps(payload)
    run = web_demo.complete()
    msg = run["assistant_message"]
    assert [draft["type"] for draft in msg["drafts"]] == ["email", "teams", "meeting"]
    assert [draft["body"] for draft in msg["drafts"]] == [
        draft["body"] for draft in payload["drafts"]
    ]
    assert all(draft["label"] == "Neodeslaný a neuložený návrh" for draft in msg["drafts"])
    assert not any("draft_id" in draft for draft in msg["drafts"])
    assert msg["drafts"][1]["unavailable_reason"]
    assert TEAMS_BODY not in msg["content"]
    status, history = web_demo.request("/api/chat/conversations?version=v4")
    assert status == 200 and history["messages"][-1] == msg
    status, _ = web_demo.request("/api/teams/send", {"draft_id": run["run_id"]})
    assert status == 404 and web_demo.graph_calls == []


@pytest.mark.parametrize("stream", [False, True], ids=["poll", "sse"])
def test_http_fixed_verified_recipient_sends_without_repeat_work_iq_address_proof(
    web_demo_factory: Callable[..., WebDemoHTTP], stream: bool,
) -> None:
    demo = web_demo_factory(stream=stream)
    payload = json.loads(_v4_draft_answer())
    payload["drafts"][1]["recipient"]["evidence"] = None
    demo.output_text = json.dumps(payload)
    demo.workiq_output = "Zástup CFO schvaluje doporučenou variantu nákupu."
    msg = demo.complete()["assistant_message"]
    draft_id = msg["drafts"][1]["draft_id"]
    context = demo.foundry_calls[0]["body"]["input"][0]["content"]
    assert "Pavel Svoboda" in context and "pavel@example.test" in context
    assert VERIFIED_TEAMS_CONFIG.chat_id not in context
    assert "graph-jana" not in context and "oid-pavel" not in context
    status, preview = demo.request(f"/api/teams/drafts/{draft_id}")
    assert status == 200
    assert preview["recipient"] == {"name": "Pavel Svoboda", "upn": "pavel@example.test"}
    assert preview["body"] == TEAMS_BODY and preview["state"] == "ready"
    demo.request("/api/chat/conversations?version=v4")
    assert demo.graph_calls == []
    status, sent = demo.request("/api/teams/send", {"draft_id": draft_id})
    assert status == 200 and sent["state"] == "sent"
    assert demo.graph_calls == [{
        "method": "POST",
        "url": "https://graph.microsoft.com/v1.0/chats/19%3Ajana-pavel%40thread.v2/messages",
        "headers": {"Authorization": "Bearer graph-jana", "Content-Type": "application/json"},
        "body": {"body": {"contentType": "text", "content": TEAMS_BODY}},
    }]
    status, _ = demo.request("/api/teams/send", {"draft_id": draft_id})
    assert status == 409 and len(demo.graph_calls) == 1


@pytest.mark.parametrize("stream", [False, True], ids=["poll", "sse"])
def test_http_v4_format_context_does_not_override_agent_instructions(
    web_demo_factory: Callable[..., WebDemoHTTP], stream: bool,
) -> None:
    demo = web_demo_factory(stream=stream, user_context_only=True)
    for _ in range(2):
        msg = demo.complete()["assistant_message"]
        assert msg["drafts"][1]["body"] == TEAMS_BODY
        assert msg["drafts"][1]["draft_id"]
        assert demo.graph_calls == []
    demo.complete("v0")
    assert demo.foundry_calls[-1]["body"]["input"] == [
        {"role": "user", "content": "Podklad pro poradu"},
    ]


def test_http_v4_stream_error_recovers_stored_answer_without_new_post(
    web_demo_factory: Callable[..., WebDemoHTTP],
) -> None:
    demo = web_demo_factory(stream=True)
    demo.stream_events = [
        ("response.created", {"response": {"id": "response-1", "status": "in_progress"}}),
        ("error", {"type": "error", "code": "server_error", "message": "Fixture stream failure."}),
    ]
    run = demo.complete()
    draft = run["assistant_message"]["drafts"][1]
    assert draft["body"] == TEAMS_BODY
    status, preview = demo.request(f"/api/teams/drafts/{draft['draft_id']}")
    assert status == 200 and preview["body"] == TEAMS_BODY
    assert [call["method"] for call in demo.foundry_calls] == ["POST", "GET"]
    assert "/responses/response-1?" in demo.foundry_calls[1]["url"]
    assert demo.graph_calls == []


def test_http_v4_missing_recovery_preserves_primary_stream_error_and_safe_tool_state(
    web_demo_factory: Callable[..., WebDemoHTTP],
) -> None:
    demo = web_demo_factory(stream=True)
    demo.foundry_get_http_status = 404
    demo.stream_events = [
        ("response.created", {"response": {"id": "response-1", "status": "in_progress"}}),
        ("response.output_item.added", {"output_index": 0, "item": {
            "id": "tool-1", "type": "mcp_call", "server_label": "fabric_iq",
            "name": "query", "arguments": "Private tool arguments.",
        }}),
        ("error", {"type": "error", "code": "server_error",
                   "message": "Private provider message. Bearer private-token"}),
    ]
    run = demo.complete(expected_status="failed")
    assert "server_error" in run["error_message"]
    assert "HTTP 404" not in run["error_message"] and "HTTP 500" not in run["error_message"]
    primary, recovery = run["diagnostics"]
    assert primary["phase"] == "stream_error"
    assert primary["error"] == {"type": "error", "code": "server_error"}
    assert primary["activity"]["label"] == "Vyhledávání ve firemních datech"
    assert primary["steps"][0]["status"] == "in_progress"
    assert recovery["phase"] == "recovery_failed" and recovery["http_status"] == 404
    serialized = json.dumps(run)
    assert "Private" not in serialized and "private-token" not in serialized
    assert run["assistant_message"] is None
    assert [call["method"] for call in demo.foundry_calls] == ["POST", "GET"]
    assert "/responses/response-1?" in demo.foundry_calls[1]["url"]
    assert demo.graph_calls == []


def test_http_v4_stream_diagnostics_do_not_echo_unrecognized_error_fields(
    web_demo_factory: Callable[..., WebDemoHTTP],
) -> None:
    demo = web_demo_factory(stream=True)
    demo.stream_events = [
        ("error", {"type": "error", "error": {
            "code": "private_token_without_punctuation",
            "type": "private_provider_type",
            "message": "Private answer and Authorization: Bearer private-token",
            "param": "Private request",
        }}),
    ]
    run = demo.complete(expected_status="failed")
    serialized = json.dumps(run)
    assert "private_" not in serialized and "Private" not in serialized
    assert "private-token" not in serialized
    assert run["diagnostics"][0]["error"] == {}
    assert run["assistant_message"] is None
    assert [call["method"] for call in demo.foundry_calls] == ["POST"]
    assert demo.graph_calls == []


@pytest.mark.parametrize("failure", ["stored-failure", "no-response-id", "http-rejection"])
def test_http_v4_stream_recovery_does_not_replay_or_pretend_success(
    web_demo_factory: Callable[..., WebDemoHTTP], failure: str,
) -> None:
    demo = web_demo_factory(stream=True)
    demo.stream_events = [
        ("error", {"type": "error", "code": "server_error", "message": "Fixture stream failure."}),
    ]
    if failure != "no-response-id":
        demo.stream_events.insert(
            0, ("response.created", {"response": {"id": "response-1", "status": "in_progress"}}),
        )
    if failure == "stored-failure":
        demo.response_status = "failed"
    if failure == "http-rejection":
        demo.foundry_http_status = 500
    run = demo.complete(expected_status="failed")
    assert run["error_message"] and run["assistant_message"] is None
    expected_methods = ["POST", "GET"] if failure == "stored-failure" else ["POST"]
    assert [call["method"] for call in demo.foundry_calls] == expected_methods
    assert demo.graph_calls == []


@pytest.mark.parametrize("version", ["v0", "v1", "v2", "v3"])
def test_http_v0_v3_stream_error_preserves_existing_no_recovery_behavior(
    web_demo_factory: Callable[..., WebDemoHTTP], version: str,
) -> None:
    demo = web_demo_factory(stream=True)
    demo.stream_events = [
        ("response.created", {"response": {"id": "response-1", "status": "in_progress"}}),
        ("error", {"type": "error", "code": "server_error", "message": "Fixture stream failure."}),
    ]
    run = demo.complete(version, expected_status="failed")
    assert "HTTP 500" in run["error_message"] and run["assistant_message"] is None
    assert [call["method"] for call in demo.foundry_calls] == ["POST"]
    assert demo.graph_calls == []


def test_http_teams_preview_confirm_sends_only_canonical_body_to_fixed_chat(web_demo: WebDemoHTTP) -> None:
    run = web_demo.complete()
    teams = next(d for d in run["assistant_message"]["drafts"] if d["type"] == "teams")
    draft_id = teams["draft_id"]
    assert isinstance(draft_id, str) and draft_id
    assert web_demo.graph_calls == []
    status, preview = web_demo.request(f"/api/teams/drafts/{draft_id}")
    assert status == 200
    assert preview["sender"] == {"name": "Jana Králová", "upn": "jana@example.test"}
    assert preview["recipient"] == {"name": "Pavel Svoboda", "upn": "pavel@example.test"}
    assert preview["body"] == TEAMS_BODY
    assert preview["state"] == "ready"
    web_demo.request("/api/chat/conversations")
    assert web_demo.graph_calls == []
    status, sent = web_demo.request("/api/teams/send", {"draft_id": draft_id})
    assert status == 200
    assert sent["state"] == "sent"
    assert web_demo.graph_calls == [{
        "method": "POST",
        "url": "https://graph.microsoft.com/v1.0/chats/19%3Ajana-pavel%40thread.v2/messages",
        "headers": {"Authorization": "Bearer graph-jana", "Content-Type": "application/json"},
        "body": {"body": {"contentType": "text", "content": TEAMS_BODY}},
    }]
    status, preview = web_demo.request(f"/api/teams/drafts/{draft_id}")
    assert status == 200 and preview["state"] == "sent"
    status, history = web_demo.request("/api/chat/conversations?version=v4")
    assert status == 200
    assert history["messages"][-1]["drafts"][1]["state"] == "sent"


def test_http_separate_secretless_graph_consent_never_sends_on_login_return() -> None:
    demo = WebDemoHTTP(graph_token="")
    try:
        run = demo.complete()
        draft_id = run["assistant_message"]["drafts"][1]["draft_id"]
        status, location, headers = demo.redirect("/auth/teams/login")
        assert status == 302
        params = urllib.parse.parse_qs(urllib.parse.urlsplit(location).query)
        assert params["scope"] == ["openid profile email offline_access https://graph.microsoft.com/ChatMessage.Send"]
        assert params["code_challenge_method"] == ["S256"]
        demo.login_nonce = params["nonce"][0]
        cookie = headers.get("Set-Cookie").split(";", 1)[0]
        status, location, _ = demo.redirect(
            "/auth/callback?" + urllib.parse.urlencode({"code": "graph-auth-code", "state": params["state"][0]}),
            state_cookie=cookie,
        )
        assert status == 302 and location == "/"
        assert demo.graph_calls == []
        assert demo.entra_forms[0]["client_assertion"] == "mi-assertion-for-api://AzureADTokenExchange/.default"
        assert demo.entra_forms[0]["scope"] == params["scope"][0]
        assert "client_secret" not in demo.entra_forms[0]
        status, sent = demo.request("/api/teams/send", {"draft_id": draft_id})
        assert status == 200 and sent["state"] == "sent"
        assert demo.graph_calls[0]["headers"]["Authorization"] == "Bearer graph-from-consent"
        demo.complete("v0")
        assert demo.foundry_calls[-1]["headers"]["Authorization"] == "Bearer foundry-jana"
    finally:
        demo.close()


def test_http_ambiguous_duplicate_body_falls_back_without_send_action(web_demo: WebDemoHTTP) -> None:
    web_demo.output_text = _v4_draft_answer().replace(
        '"body": "Pavle', '"body": "Different body must not be silently discarded.", "body": "Pavle',
    )
    run = web_demo.complete()
    msg = run["assistant_message"]
    assert "Nákup musí schválit" in msg["content"]
    assert TEAMS_BODY in msg["content"]
    assert not msg.get("drafts")
    assert web_demo.graph_calls == []


def test_http_concurrent_and_already_sent_confirmations_never_replay(web_demo: WebDemoHTTP) -> None:
    draft_id = web_demo.complete()["assistant_message"]["drafts"][1]["draft_id"]
    entered, release = threading.Event(), threading.Event()

    def delayed_graph() -> tuple[int, dict[str, Any]]:
        entered.set()
        assert release.wait(5)
        return 201, {"id": "one-message"}
    web_demo.graph_response = delayed_graph
    with ThreadPoolExecutor(max_workers=1) as pool:
        first = pool.submit(web_demo.request, "/api/teams/send", {"draft_id": draft_id})
        try:
            assert entered.wait(3)
            status, in_flight = web_demo.request(f"/api/teams/drafts/{draft_id}")
            assert status == 200 and in_flight["state"] == "sending"
            status, duplicate = web_demo.request("/api/teams/send", {"draft_id": draft_id})
            assert status == 409 and duplicate["state"] == "sending"
            assert len(web_demo.graph_calls) == 1
        finally:
            release.set()
        status, sent = first.result(timeout=5)
        assert status == 200 and sent["state"] == "sent"
    status, duplicate = web_demo.request("/api/teams/send", {"draft_id": draft_id})
    assert status == 409 and duplicate["state"] == "sent"
    assert len(web_demo.graph_calls) == 1


@pytest.mark.parametrize("graph_status,payload", [
    (201, {}), (200, {"id": "not-confirmed"}), (202, {}), (408, {}), (500, {}),
])
def test_http_unconfirmed_graph_result_is_unknown_and_cannot_replay(
    web_demo: WebDemoHTTP, graph_status: int, payload: dict[str, Any],
) -> None:
    web_demo.graph_response = lambda: (graph_status, payload)
    draft_id = web_demo.complete()["assistant_message"]["drafts"][1]["draft_id"]
    status, result = web_demo.request("/api/teams/send", {"draft_id": draft_id})
    assert status == 502 and result["state"] == "unknown"
    assert result["error"]
    status, preview = web_demo.request(f"/api/teams/drafts/{draft_id}")
    assert status == 200 and preview["state"] == "unknown"
    status, repeat = web_demo.request("/api/teams/send", {"draft_id": draft_id})
    assert status == 409 and repeat["state"] == "unknown"
    assert len(web_demo.graph_calls) == 1


def test_http_graph_timeout_is_unknown_without_second_write(web_demo: WebDemoHTTP) -> None:
    def timeout() -> tuple[int, dict[str, Any]]:
        raise TimeoutError("Graph may have accepted the message")
    web_demo.graph_response = timeout
    draft_id = web_demo.complete()["assistant_message"]["drafts"][1]["draft_id"]
    status, result = web_demo.request("/api/teams/send", {"draft_id": draft_id})
    assert status == 502 and result["state"] == "unknown"
    status, repeat = web_demo.request("/api/teams/send", {"draft_id": draft_id})
    assert status == 409 and repeat["state"] == "unknown"
    assert len(web_demo.graph_calls) == 1


@pytest.mark.parametrize("graph_status", [400, 401, 403, 429])
def test_http_graph_rejection_is_visible_and_distinct_from_uncertainty(
    web_demo: WebDemoHTTP, graph_status: int,
) -> None:
    web_demo.graph_response = lambda: (graph_status, {"error": {"message": "Do not echo Graph payload"}})
    draft_id = web_demo.complete()["assistant_message"]["drafts"][1]["draft_id"]
    status, result = web_demo.request("/api/teams/send", {"draft_id": draft_id})
    assert status == 502 and result["state"] == "rejected"
    assert "Do not echo Graph payload" not in result["error"]
    status, repeat = web_demo.request("/api/teams/send", {"draft_id": draft_id})
    assert status == 409 and repeat["state"] == "rejected"
    assert len(web_demo.graph_calls) == 1


def test_http_confirmation_rejects_csrf_foreign_draft_and_client_chosen_arguments(web_demo: WebDemoHTTP) -> None:
    draft_id = web_demo.complete()["assistant_message"]["drafts"][1]["draft_id"]
    for csrf in ("", "wrong"):
        status, _ = web_demo.request("/api/teams/send", {"draft_id": draft_id}, csrf=csrf)
        assert status == 403
    status, _ = web_demo.request("/api/teams/send", {"draft_id": draft_id}, cookie="")
    assert status == 401
    for extra in ({"body": "replace canonical"}, {"sender": "oid-other"}, {"chat_id": "another-chat"},
                  {"recipient": "someone-else"}, {"type": "email"}, {"type": "meeting"}, {"version": "v3"}):
        status, _ = web_demo.request("/api/teams/send", {"draft_id": draft_id, **extra})
        assert status == 400
    for invalid_id in ("foreign-id", "email", "meeting"):
        status, _ = web_demo.request("/api/teams/send", {"draft_id": invalid_id})
        assert status == 404
    other, other_cookie = web_demo.auth.create_direct_session(
        user_oid="oid-other", user_upn="other@example.test", user_name="Other",
        foundry_access_token="other-token", graph_access_token="other-graph",
    )
    status, _ = web_demo.request("/api/teams/send", {"draft_id": draft_id},
                                 cookie=other_cookie, csrf=other.csrf_token)
    assert status == 403
    status, _ = web_demo.request(f"/api/teams/drafts/{draft_id}", cookie=other_cookie)
    assert status == 403
    same, same_cookie = web_demo.auth.create_direct_session(
        user_oid="oid-jana", user_upn="jana@example.test", user_name="Jana Králová",
        foundry_access_token="another-foundry", graph_access_token="another-graph",
    )
    status, _ = web_demo.request("/api/teams/send", {"draft_id": draft_id},
                                 cookie=same_cookie, csrf=same.csrf_token)
    assert status == 404
    status, history = web_demo.request("/api/chat/conversations?version=v4", cookie=same_cookie)
    assert status == 200 and "draft_id" not in history["messages"][-1]["drafts"][1]
    assert web_demo.graph_calls == []


@pytest.mark.parametrize("kwargs", [
    {"user_oid": "other-oid"}, {"user_upn": "other@example.test"}, {"tenant_id": "other-tenant"},
])
def test_http_non_jana_identity_keeps_readable_content_without_write_action(
    web_demo_factory: Callable[..., WebDemoHTTP], kwargs: dict[str, str],
) -> None:
    demo = web_demo_factory(**kwargs)
    msg = demo.complete()["assistant_message"]
    assert msg["drafts"][1]["body"] == TEAMS_BODY and "draft_id" not in msg["drafts"][1]
    status, _ = demo.request("/api/teams/send", {"draft_id": "invented"})
    assert status == 403
    assert demo.graph_calls == []


@pytest.mark.parametrize("config", [
    TeamsConfig(),
    replace(VERIFIED_TEAMS_CONFIG, tenant_id=""),
    replace(VERIFIED_TEAMS_CONFIG, sender_oid=""),
    replace(VERIFIED_TEAMS_CONFIG, sender_upn=""),
    replace(VERIFIED_TEAMS_CONFIG, sender_name=""),
    replace(VERIFIED_TEAMS_CONFIG, recipient_oid=""),
    replace(VERIFIED_TEAMS_CONFIG, recipient_upn=""),
    replace(VERIFIED_TEAMS_CONFIG, recipient_name=""),
    replace(VERIFIED_TEAMS_CONFIG, chat_id=""),
    replace(VERIFIED_TEAMS_CONFIG, chat_verified=False),
])
def test_http_missing_or_unverified_configuration_fails_closed(
    web_demo_factory: Callable[..., WebDemoHTTP], config: TeamsConfig,
) -> None:
    demo = web_demo_factory(config=config)
    msg = demo.complete()["assistant_message"]
    assert msg["drafts"][1]["body"] == TEAMS_BODY and "draft_id" not in msg["drafts"][1]
    status, _ = demo.request("/api/teams/send", {"draft_id": "invented"})
    assert status == 503
    status, _, _ = demo.redirect("/auth/teams/login")
    assert status == 503
    assert demo.graph_calls == [] and demo.entra_forms == []


@pytest.mark.parametrize("problem", [
    "incomplete", "foreign-recipient", "foreign-recipient-no-proof", "foreign-name-no-proof",
    "fabricated-evidence", "malformed", "invalid-unicode",
])
def test_http_unusable_draft_keeps_answer_without_send_action(web_demo: WebDemoHTTP, problem: str) -> None:
    payload = json.loads(_v4_draft_answer())
    if problem == "incomplete":
        payload["drafts"][1]["body"] = "[doplnit]"
    elif problem in ("foreign-recipient", "foreign-recipient-no-proof"):
        payload["drafts"][1]["recipient"]["upn"] = "someone-else@example.test"
        if problem == "foreign-recipient-no-proof":
            payload["drafts"][1]["recipient"]["evidence"] = None
    elif problem == "foreign-name-no-proof":
        payload["drafts"][1]["recipient"].update({"name": "Someone else", "evidence": None})
    elif problem == "fabricated-evidence":
        payload["drafts"][1]["recipient"]["evidence"] = PAVEL_EVIDENCE + " Not returned by Work IQ."
    elif problem == "malformed":
        del payload["drafts"][1]["recipient"]
    else:
        payload["drafts"][1]["body"] = "Pavle, prosím o schválení nákupu.\ud800"
    web_demo.output_text = json.dumps(payload)
    msg = web_demo.complete()["assistant_message"]
    assert "Nákup musí schválit" in msg["content"]
    assert not any("draft_id" in d for d in msg.get("drafts", []))
    assert msg["citations"][0]["url"] == "https://example.test/evidence"
    assert web_demo.graph_calls == []


@pytest.mark.parametrize("version", ["v0", "v1", "v2", "v3"])
def test_http_older_versions_never_offer_draft_actions(web_demo: WebDemoHTTP, version: str) -> None:
    run = web_demo.complete(version)
    assert run["assistant_message"]["content"] == _v4_draft_answer()
    assert not run["assistant_message"].get("drafts")
    status, _ = web_demo.request("/api/teams/send", {"draft_id": run["run_id"]})
    assert status == 404
    assert web_demo.graph_calls == []


def test_http_reset_logout_and_restart_reject_old_ids_without_reconstruction(
    web_demo_factory: Callable[..., WebDemoHTTP],
) -> None:
    demo = web_demo_factory()
    draft_id = demo.complete()["assistant_message"]["drafts"][1]["draft_id"]
    status, _ = demo.request("/api/chat/conversations/reset", {"version": "v4"})
    assert status == 200
    status, _ = demo.request("/api/teams/send", {"draft_id": draft_id})
    assert status == 409
    status, _ = demo.request(f"/api/teams/drafts/{draft_id}")
    assert status == 409
    new_id = demo.complete()["assistant_message"]["drafts"][1]["draft_id"]
    status, _ = demo.request("/auth/logout", {})
    assert status == 200
    status, _ = demo.request("/api/teams/send", {"draft_id": new_id})
    assert status == 401
    restarted = web_demo_factory()
    status, _ = restarted.request("/api/teams/send", {"draft_id": new_id})
    assert status == 404
    assert demo.graph_calls == [] and restarted.graph_calls == []


def test_http_identity_token_failure_is_visible_without_graph_write_or_retry(
    web_demo_factory: Callable[..., WebDemoHTTP],
) -> None:
    demo = web_demo_factory(graph_token="")
    demo.graph_expires_in = 1
    draft_id = demo.complete()["assistant_message"]["drafts"][1]["draft_id"]
    status, location, headers = demo.redirect("/auth/teams/login")
    assert status == 302
    params = urllib.parse.parse_qs(urllib.parse.urlsplit(location).query)
    demo.login_nonce = params["nonce"][0]
    status, _, _ = demo.redirect(
        "/auth/callback?" + urllib.parse.urlencode({"code": "graph-code", "state": params["state"][0]}),
        state_cookie=headers.get("Set-Cookie").split(";", 1)[0],
    )
    assert status == 302
    demo.mi.token_error = TimeoutError("Managed identity token exchange unavailable")
    status, result = demo.request("/api/teams/send", {"draft_id": draft_id})
    assert status == 401 and result["state"] == "rejected"
    assert result["error"]
    status, repeat = demo.request("/api/teams/send", {"draft_id": draft_id})
    assert status == 409 and repeat["state"] == "rejected"
    assert demo.graph_calls == []


def test_http_graph_consent_transport_failure_returns_visible_error_not_success(
    web_demo_factory: Callable[..., WebDemoHTTP],
) -> None:
    demo = web_demo_factory(graph_token="")
    demo.entra_error = TimeoutError("Entra token exchange unavailable")
    assert demo.connect_graph() == 502
    status, session = demo.request("/api/auth/session")
    assert status == 200 and not session["teams"]["connected"]
    assert demo.graph_calls == []


@pytest.mark.parametrize("changed", [
    {"login_oid": "oid-other"}, {"login_upn": "other@example.test"}, {"login_scope": "User.Read"},
])
def test_http_graph_consent_rejects_wrong_identity_or_missing_send_scope(
    web_demo_factory: Callable[..., WebDemoHTTP], changed: dict[str, str],
) -> None:
    demo = web_demo_factory(graph_token="")
    for attr, value in changed.items():
        setattr(demo, attr, value)
    assert demo.connect_graph() == 403
    status, session = demo.request("/api/auth/session")
    assert status == 200 and not session["teams"]["connected"]
    assert demo.graph_calls == []


def test_http_graph_refresh_uses_own_token_only_after_confirmation(
    web_demo_factory: Callable[..., WebDemoHTTP],
) -> None:
    demo = web_demo_factory(graph_token="")
    demo.graph_expires_in = 1
    assert demo.connect_graph() == 302
    assert len(demo.entra_forms) == 1 and demo.graph_calls == []
    demo.graph_expires_in = 3600
    draft_id = demo.complete()["assistant_message"]["drafts"][1]["draft_id"]
    demo.request(f"/api/teams/drafts/{draft_id}")
    demo.request("/api/chat/conversations")
    assert len(demo.entra_forms) == 1 and demo.graph_calls == []
    status, sent = demo.request("/api/teams/send", {"draft_id": draft_id})
    assert status == 200 and sent["state"] == "sent"
    assert demo.entra_forms[1]["grant_type"] == "refresh_token"
    assert demo.entra_forms[1]["refresh_token"] == "graph-refresh"
    assert demo.entra_forms[1]["scope"] == "https://graph.microsoft.com/ChatMessage.Send"
    assert demo.graph_calls[0]["headers"]["Authorization"] == "Bearer graph-from-refresh"
    assert all(c["headers"]["Authorization"] == "Bearer foundry-jana" for c in demo.foundry_calls)


def test_http_missing_graph_token_does_not_use_foundry_or_resend_after_consent(
    web_demo_factory: Callable[..., WebDemoHTTP],
) -> None:
    demo = web_demo_factory(graph_token="")
    draft_id = demo.complete()["assistant_message"]["drafts"][1]["draft_id"]
    status, result = demo.request("/api/teams/send", {"draft_id": draft_id})
    assert status == 401 and result["state"] == "rejected"
    assert demo.graph_calls == []
    assert demo.connect_graph() == 302
    demo.request("/api/chat/conversations")
    assert demo.graph_calls == []
    status, repeat = demo.request("/api/teams/send", {"draft_id": draft_id})
    assert status == 409 and repeat["state"] == "rejected"
    assert demo.graph_calls == []


def test_http_failed_workiq_evidence_cannot_authorize_teams(web_demo: WebDemoHTTP) -> None:
    web_demo.workiq_status = "failed"
    msg = web_demo.complete()["assistant_message"]
    assert msg["drafts"][1]["body"] == TEAMS_BODY
    assert "draft_id" not in msg["drafts"][1]
    assert msg["drafts"][1]["unavailable_reason"]
    assert web_demo.graph_calls == []


def test_http_in_progress_or_reset_before_completion_never_exposes_send_action(web_demo: WebDemoHTTP) -> None:
    release = threading.Event()
    web_demo.foundry_release = release
    status, started = web_demo.request("/api/chat/runs", {"version": "v4", "message": "Podklad pro poradu"})
    assert status == 202
    try:
        assert web_demo.foundry_entered.wait(3)
        status, history = web_demo.request("/api/chat/conversations?version=v4")
        assert status == 200 and len(history["messages"]) == 1
        assert history["active_run"]["assistant_message"] is None
        assert web_demo.graph_calls == []
        status, _ = web_demo.request("/api/chat/conversations/reset", {"version": "v4"})
        assert status == 200
    finally:
        release.set()
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        status, run = web_demo.request(f"/api/chat/runs/{started['run']['run_id']}")
        assert status == 200
        if run["status"] == "completed":
            assert "draft_id" not in run["assistant_message"]["drafts"][1]
            break
        time.sleep(0.01)
    else:
        pytest.fail("Local fake Foundry did not complete")
    status, history = web_demo.request("/api/chat/conversations?version=v4")
    assert status == 200 and history["messages"] == []
    assert web_demo.graph_calls == []


def test_http_azure_sdk_token_failure_rejects_confirmation_without_write(
    web_demo_factory: Callable[..., WebDemoHTTP], monkeypatch: pytest.MonkeyPatch,
) -> None:
    from azure.core.credentials import AccessToken
    from azure.core.exceptions import ClientAuthenticationError

    class FakeSDKCredential:
        def __init__(self, **kwargs: Any) -> None:
            self.calls = 0

        def get_token(self, scope: str) -> AccessToken:
            self.calls += 1
            if self.calls > 1:
                raise ClientAuthenticationError(message="Simulated Managed Identity failure")
            return AccessToken("sdk-assertion", int(time.time()) - 1)

    monkeypatch.setenv("IDENTITY_ENDPOINT", "https://identity.example.test/token")
    monkeypatch.setattr("azure.identity.ManagedIdentityCredential", FakeSDKCredential)
    demo = web_demo_factory(graph_token="", mi_factory=ManagedIdentityProvider)
    demo.graph_expires_in = 1
    assert demo.connect_graph() == 302
    draft_id = demo.complete()["assistant_message"]["drafts"][1]["draft_id"]
    status, result = demo.request("/api/teams/send", {"draft_id": draft_id})
    assert status == 502 and result["state"] == "rejected"
    assert result["error"]
    status, preview = demo.request(f"/api/teams/drafts/{draft_id}")
    assert status == 200 and preview["state"] == "rejected"
    status, repeat = demo.request("/api/teams/send", {"draft_id": draft_id})
    assert status == 409 and repeat["state"] == "rejected"
    assert demo.graph_calls == []


def test_progress_tracker_lifecycle_dedupe_classification_and_sanitization() -> None:
    from miq_demo.webapp.chat_runner import RunJob, _ProgressTracker

    tracker = _ProgressTracker()
    act0, steps0 = tracker.snapshot()
    assert act0["phase"] == "queued"
    assert steps0 == []

    # 1) Response starts -> model thinking, zero steps
    rid = tracker.on_sse_event(0, "response.in_progress", {"response": {"id": "resp-100", "status": "in_progress"}})
    assert rid == "resp-100"
    act1, steps1 = tracker.snapshot()
    assert act1["phase"] == "thinking"
    assert steps1 == []

    # 2) mcp_list_tools is tool discovery (NOT business data reading) and duplicate events dedupe
    list_item = {"id": "mcpl-1", "type": "mcp_list_tools", "server_label": "fabric_iq"}
    tracker.on_sse_event(0, "response.output_item.added", {"item": list_item})
    tracker.on_sse_event(0, "response.output_item.added", {"item": list_item})
    act2, steps2 = tracker.snapshot()
    assert len(steps2) == 1
    assert steps2[0]["id"] == "step_discovery"
    assert steps2[0]["icon"] == "plug"
    assert steps2[0]["status"] == "in_progress"
    assert steps2[0]["count"] == 1
    assert act2["phase"] == "tool"
    assert act2["icon"] == "plug"

    tracker.on_sse_event(0, "response.output_item.done", {"item": list_item})
    act2_done, steps2_done = tracker.snapshot()
    assert steps2_done[0]["status"] == "completed"
    # Once the tool finishes and no other tool is active, current_activity returns to model thinking!
    assert act2_done["phase"] == "thinking"
    assert tracker.observed_tools() == []

    # 3) Ambiguous Fabric call without inventory proof stays general ("step_fabric_general" / "database")
    fab_general = {
        "id": "mcp-fab-1",
        "type": "mcp_call",
        "server_label": "fabric_iq",
        "name": "query_fabric_data",
        "arguments": json.dumps({"question": "Dej mi celkový přehled situace s tokenem Bearer eyJhbGciOi..."}),
    }
    tracker.on_sse_event(0, "response.output_item.added", {"item": {**fab_general, "arguments": ""}})
    _, steps3 = tracker.snapshot()
    assert steps3[-1]["id"] == "step_fabric_general"
    assert steps3[-1]["icon"] == "database"
    assert steps3[-1]["status"] == "in_progress"

    # Now arguments refine to a proven warehouse stock query -> upgrades in-place to warehouse!
    tracker.on_sse_event(
        0,
        "response.mcp_call_arguments.done",
        {
            "item_id": "mcp-fab-1",
            "arguments": json.dumps({"question": "Kolik kusů K-200 je na skladě ve Zlíně a jaká je zásoba?"}),
        },
    )
    act3_inv, steps3_inv = tracker.snapshot()
    assert steps3_inv[-1]["id"] == "step_fabric_inventory"
    assert steps3_inv[-1]["icon"] == "warehouse"
    assert act3_inv["icon"] == "warehouse"

    tracker.on_sse_event(0, "response.output_item.done", {"item": {**fab_general, "arguments": '{"question":"sklad zásoby K-200"}'}})
    act3_done, steps3_done = tracker.snapshot()
    assert steps3_done[-1]["status"] == "completed"
    assert act3_done["phase"] == "thinking"
    assert "fabric_iq" in tracker.observed_tools()

    # 4) Foundry IQ, Web, and Work IQ (including sensitive Graph path/UPN that must NEVER leak)
    tracker.on_sse_event(
        0,
        "response.output_item.added",
        {
            "item": {
                "id": "mcp-doc-1",
                "type": "mcp_call",
                "server_label": "foundry_iq",
                "name": "knowledge_base_retrieve",
                "arguments": '{"query":"smlouva Northwind penále"}',
            }
        },
    )
    assert tracker.snapshot()[1][-1]["icon"] == "document"
    tracker.on_sse_event(
        0,
        "response.output_item.done",
        {"item": {"id": "mcp-doc-1", "type": "mcp_call", "server_label": "foundry_iq", "name": "knowledge_base_retrieve"}},
    )

    tracker.on_sse_event(0, "response.output_item.added", {"item": {"id": "ws-1", "type": "web_search_call"}})
    assert tracker.snapshot()[1][-1]["icon"] == "globe"
    tracker.on_sse_event(0, "response.output_item.done", {"item": {"id": "ws-1", "type": "web_search_call"}})

    work_item = {
        "id": "mcp-wiq-1",
        "type": "mcp_call",
        "server_label": "work_iq",
        "name": "fetch",
        "arguments": json.dumps(
            {
                "url": "https://graph.microsoft.com/v1.0/users/jana.kralova@MngEnvMCAP372348.onmicrosoft.com/messages?$top=10",
                "authorization": "Bearer secret-graph-token-xyz",
            }
        ),
    }
    tracker.on_sse_event(0, "response.output_item.added", {"item": work_item})
    _, steps_wiq = tracker.snapshot()
    assert steps_wiq[-1]["icon"] == "collaboration"
    assert steps_wiq[-1]["status"] == "in_progress"

    # Simulate a second distinct message query -> increments count cleanly instead of duplicating rows
    work_item_2 = {**work_item, "id": "mcp-wiq-2"}
    tracker.on_sse_event(0, "response.output_item.done", {"item": work_item})
    tracker.on_sse_event(0, "response.output_item.added", {"item": work_item_2})
    _, steps_wiq2 = tracker.snapshot()
    assert steps_wiq2[-1]["count"] == 2
    assert steps_wiq2[-1]["status"] == "in_progress"
    tracker.on_sse_event(0, "response.output_item.done", {"item": work_item_2})

    # Simulate tool failure on a subsequent step
    tracker.on_sse_event(
        0,
        "response.output_item.added",
        {
            "item": {
                "id": "mcp-fab-fail",
                "type": "mcp_call",
                "server_label": "fabric_iq",
                "error": {"message": "Fabric capacity fabmiqwpztnyltbku34 is paused"},
            }
        },
    )
    tracker.on_sse_event(0, "response.mcp_call.failed", {"item_id": "mcp-fab-fail"})
    # Even if output_item.done arrives afterward without an inline error field, failed status must stick!
    tracker.on_sse_event(
        0,
        "response.output_item.done",
        {"item": {"id": "mcp-fab-fail", "type": "mcp_call", "server_label": "fabric_iq"}},
    )
    _, steps_fail = tracker.snapshot()
    assert steps_fail[-1]["status"] == "failed"

    # Drafting final message
    tracker.on_sse_event(0, "response.output_item.added", {"item": {"id": "msg-1", "type": "message"}})
    act_msg, final_steps = tracker.snapshot()
    assert act_msg["phase"] == "generating"

    job = RunJob(
        run_id="run-1",
        user_oid="oid-jana",
        version="v4",
        conversation_id="conv-1",
        question="Test",
        current_activity=act_msg,
        steps=final_steps,
    )
    serialized_run = json.dumps(job.to_dict(), ensure_ascii=False)
    for secret_fragment in (
        "graph.microsoft.com",
        "jana.kralova",
        "secret-graph-token-xyz",
        "eyJhbGciOi",
        "mcp-wiq-1",
        "fabmiqwpztnyltbku34",
    ):
        assert secret_fragment not in serialized_run


def test_sse_background_stream_recovers_via_poll_without_duplicate_post() -> None:
    from miq_demo.foundry import StreamError

    post_calls = 0
    get_calls = 0

    def fake_sse_transport(
        method: str,
        url: str,
        headers: dict[str, str],
        body: bytes | None,
        *,
        idle_timeout: float = 180,
        deadline: float = 900,
        on_event: Any = None,
    ):
        nonlocal post_calls
        post_calls += 1
        parsed = json.loads(body.decode("utf-8")) if body else {}
        assert parsed["background"] is True
        assert parsed["stream"] is True
        assert on_event is not None
        if parsed.get("previous_response_id") == "resp-sse-recover-1":
            final_cont = {
                "id": "resp-sse-recover-2",
                "status": "completed",
                "output": [
                    {
                        "type": "mcp_call",
                        "id": "fab-err-1",
                        "server_label": "fabric_iq",
                        "error": {"message": "Capacity fabmiqwpztnyltbku34 is paused"},
                    },
                    {
                        "type": "message",
                        "id": "msg-final",
                        "content": [{"type": "output_text", "text": "Kurz ČNB ověřen po obnovení spojení."}],
                    },
                ],
            }
            on_event(0.1, "response.completed", {"response": final_cont})
            return 200, final_cont

        on_event(0.1, "response.created", {"response": {"id": "resp-sse-recover-1", "status": "queued"}})
        on_event(0.2, "response.output_item.added", {"item": {"id": "ws-live-1", "type": "web_search_call"}})
        # Socket idle TimeoutError must also trigger poll fallback cleanly without re-POSTing
        raise TimeoutError("Simulated socket read timeout mid-SSE stream")

    observed_poll_phases: list[str] = []

    def fake_get_transport(
        method: str,
        url: str,
        headers: dict[str, str],
        body: bytes | None,
        timeout: float = 300,
    ) -> tuple[int, dict[str, Any]]:
        nonlocal post_calls, get_calls
        if method == "POST":
            post_calls += 1
            raise AssertionError("Must NOT re-POST a duplicate request after response.created")
        get_calls += 1
        assert url.endswith("/responses/resp-sse-recover-1") or "/responses/resp-sse-recover-1?" in url
        if get_calls == 1:
            return 200, {"id": "resp-sse-recover-1", "status": "in_progress", "output": []}
        return 200, {
            "id": "resp-sse-recover-1",
            "status": "completed",
            "output": [
                {"type": "web_search_call", "id": "ws-live-1", "status": "completed"},
                {
                    "type": "mcp_approval_request",
                    "id": "mcpr-secret-99",
                    "server_label": "work_iq",
                    "name": "do_action",
                    "arguments": json.dumps(
                        {"url": "https://graph.microsoft.com/v1.0/users/jana.kralova@MngEnvMCAP372348.onmicrosoft.com/sendMail"}
                    ),
                },
            ],
        }

    service: KarelChatService | None = None

    def capture_sleep(_sec: float) -> None:
        assert service is not None
        for r in service._runs.values():
            observed_poll_phases.append(r.current_activity["phase"])

    service = KarelChatService(
        "https://ais-miq.services.ai.azure.com/api/projects/miq-demo",
        transport=fake_get_transport,
        sse_transport=fake_sse_transport,
        poll_interval=0.01,
        sleep_fn=capture_sleep,
    )

    started = service.start_run(
        user_oid="oid-jana",
        version="v3",
        message="Jaký je kurz EUR/CZK?",
        user_token_fn=lambda: "jana-jwt",
        run_synchronously=True,
    )
    # 1 initial POST + 1 approval-denial continuation POST (zero duplicate retry POSTs!)
    assert post_calls == 2
    assert get_calls == 2
    assert "waiting" in observed_poll_phases
    final_run = service.get_run("oid-jana", started["run"]["run_id"])
    assert final_run["status"] == "completed"
    assert final_run["current_activity"]["phase"] == "completed"
    assert any(step["icon"] == "globe" and step["status"] == "completed" for step in final_run["steps"])

    leaked_check = json.dumps(
        {"run": final_run, "convs": service.get_all_conversations_view("oid-jana")},
        ensure_ascii=False,
    )
    for forbidden in (
        "graph.microsoft.com",
        "jana.kralova",
        "mcpr-secret-99",
        "resp-sse-recover",
        "fabmiqwpztnyltbku34",
    ):
        assert forbidden not in leaked_check

