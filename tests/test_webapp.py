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
