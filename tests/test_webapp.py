from __future__ import annotations

import base64
import json
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

import pytest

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


def _make_jwt(claims: dict[str, Any]) -> str:
    header = base64.urlsafe_b64encode(json.dumps({"alg": "RS256", "typ": "JWT"}).encode()).rstrip(b"=").decode()
    body = base64.urlsafe_b64encode(json.dumps(claims).encode()).rstrip(b"=").decode()
    return f"{header}.{body}.sig"


class FakeMIProvider(ManagedIdentityProvider):
    def __init__(self, config: AuthConfig) -> None:
        super().__init__(config, http_get=lambda u, h: (200, {}))
        self.requested_scopes: list[str] = []

    @property
    def mode(self) -> str:
        return "aca-managed-identity"

    def get_token(self, scope_or_resource: str) -> str:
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

