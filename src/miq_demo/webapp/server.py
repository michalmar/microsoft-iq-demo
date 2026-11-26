"""HTTP server for the Contoso Moravia portal & Karel (v0-v4) demo web application.

Serves both the Clawpilot-themed single-page frontend and the authenticated JSON backend on one port
suitable for a single Azure Container App.
"""
from __future__ import annotations

import http.cookies
import json
import logging
import mimetypes
import os
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

from miq_demo.scenario import Scenario, load_scenario
from miq_demo.webapp.auth import (
    SESSION_COOKIE,
    STATE_COOKIE,
    AuthConfig,
    AuthError,
    EntraAuthManager,
    ManagedIdentityProvider,
    UserSession,
    redact_sensitive,
)
from miq_demo.webapp.chat_runner import AgentRegistryProbe, ChatValidationError, KarelChatService
from miq_demo.webapp.portal_data import build_portal_payload
from miq_demo.webapp.teams import TeamsConfig, TeamsDelivery

STATIC_DIR = Path(__file__).resolve().parent / "static"
MAX_JSON_BODY = 32 * 1024

LOGGER = logging.getLogger("miq_demo.webapp")

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "same-origin",
    "Content-Security-Policy": (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline'; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; "
        "connect-src 'self'; "
        "frame-ancestors 'none'; "
        "base-uri 'self'; "
        "form-action 'self' https://login.microsoftonline.com"
    ),
}


class WebAppContext:
    def __init__(self, *, auth_config: AuthConfig, mi: ManagedIdentityProvider,
                 auth: EntraAuthManager, agents: AgentRegistryProbe,
                 chat: KarelChatService, scenario: Scenario):
        self.auth_config = auth_config
        self.mi = mi
        self.auth = auth
        self.agents = agents
        self.chat = chat
        self.scenario = scenario
        self.portal_payload = build_portal_payload(scenario)

    @classmethod
    def from_env(cls) -> WebAppContext:
        auth_cfg = AuthConfig.from_env()
        endpoint = os.environ.get("AZURE_AI_PROJECT_ENDPOINT", "").strip()
        scenario = load_scenario()
        mi = ManagedIdentityProvider(auth_cfg)
        auth = EntraAuthManager(auth_cfg, mi)
        agents = AgentRegistryProbe(endpoint, mi.get_foundry_app_token)
        chat = KarelChatService(endpoint, scenario=scenario, teams=TeamsDelivery(TeamsConfig.from_env()))
        return cls(auth_config=auth_cfg, mi=mi, auth=auth, agents=agents, chat=chat, scenario=scenario)


def _format_cookie(name: str, value: str, *, max_age: int, secure: bool, http_only: bool = True) -> str:
    parts = [
        f"{name}={value}",
        "Path=/",
        f"Max-Age={max_age}",
        "SameSite=Lax",
    ]
    if http_only:
        parts.append("HttpOnly")
    if secure:
        parts.append("Secure")
    return "; ".join(parts)


def make_handler(ctx: WebAppContext) -> type[BaseHTTPRequestHandler]:
    class PortalRequestHandler(BaseHTTPRequestHandler):
        server_version = "ContosoMoraviaPortal/1.0"

        def log_message(self, fmt: str, *args: Any) -> None:
            raw = fmt % args if args else fmt
            # Strip query strings from request paths so OAuth codes/states never touch stdout logs.
            safe = redact_sensitive(raw)
            LOGGER.info("%s", safe)

        def _parse_cookies(self) -> dict[str, str]:
            raw = self.headers.get("Cookie", "")
            if not raw:
                return {}
            jar = http.cookies.SimpleCookie()
            try:
                jar.load(raw)
            except http.cookies.CookieError:
                return {}
            return {k: morsel.value for k, morsel in jar.items()}

        def _request_origin(self) -> str:
            if ctx.auth_config.public_base_url:
                return ctx.auth_config.public_base_url
            proto = self.headers.get("X-Forwarded-Proto", "").split(",")[0].strip() or "http"
            host = self.headers.get("Host", "localhost:8000").strip()
            if proto not in ("http", "https"):
                proto = "https"
            return f"{proto}://{host}"

        def _current_session(self) -> UserSession | None:
            cookies = self._parse_cookies()
            return ctx.auth.get_session(cookies.get(SESSION_COOKIE))

        def _require_session(self) -> UserSession:
            session = self._current_session()
            if session is None:
                raise AuthError("Pro přístup k podnikovému portálu a agentovi Karlovi se přihlaste účtem Entra ID.", 401)
            return session

        def _send_json(self, status: int, payload: dict[str, Any],
                       extra_headers: list[tuple[str, str]] | None = None) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            for k, v in SECURITY_HEADERS.items():
                self.send_header(k, v)
            for k, v in extra_headers or ():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def _send_redirect(self, location: str, cookies: list[str] | None = None) -> None:
            self.send_response(HTTPStatus.FOUND)
            self.send_header("Location", location)
            self.send_header("Cache-Control", "no-store")
            for k, v in SECURITY_HEADERS.items():
                self.send_header(k, v)
            for c in cookies or ():
                self.send_header("Set-Cookie", c)
            self.end_headers()

        def _serve_static(self, rel_path: str) -> None:
            target = (STATIC_DIR / rel_path).resolve()
            if not str(target).startswith(str(STATIC_DIR)) or not target.is_file():
                self._send_json(404, {"error": "Soubor nenalezen."})
                return
            content = target.read_bytes()
            ctype, _ = mimetypes.guess_type(str(target))
            if target.suffix == ".html":
                ctype = "text/html; charset=utf-8"
            elif target.suffix == ".js":
                ctype = "application/javascript; charset=utf-8"
            elif target.suffix == ".css":
                ctype = "text/css; charset=utf-8"
            self.send_response(200)
            self.send_header("Content-Type", ctype or "application/octet-stream")
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-cache")
            for k, v in SECURITY_HEADERS.items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(content)

        def _read_json_body(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length") or "0")
            if length <= 0:
                return {}
            if length > MAX_JSON_BODY:
                raise ChatValidationError("Požadavek překračuje povolenou velikost.", 413)
            raw = self.rfile.read(length)
            try:
                parsed = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ChatValidationError("Neplatné tělo JSON požadavku.", 400) from exc
            if not isinstance(parsed, dict):
                raise ChatValidationError("Tělo JSON požadavku musí být objekt.", 400)
            return parsed

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlsplit(self.path)
            path = parsed.path
            query = parse_qs(parsed.query)

            try:
                if path == "/api/healthz":
                    self._send_json(200, {
                        "status": "ok",
                        "service": "contoso-moravia-portal",
                        "managed_identity_mode": ctx.mi.mode,
                        "entra_login_configured": ctx.auth_config.interactive_enabled,
                        "foundry_endpoint_configured": bool(ctx.chat.project_endpoint),
                    })
                    return

                if path == "/api/auth/session":
                    session = self._current_session()
                    if session is None:
                        self._send_json(200, {
                            "authenticated": False,
                            "entra_login_configured": ctx.auth_config.interactive_enabled,
                            "tenant_id": ctx.auth_config.tenant_id,
                            "company_name": ctx.portal_payload["company"]["name"],
                            "system_name": ctx.portal_payload["company"]["system_name"],
                        })
                    else:
                        self._send_json(200, {
                            "authenticated": True,
                            "csrf_token": session.csrf_token,
                            "user": {
                                "name": session.user_name,
                                "upn": session.user_upn,
                                "tenant_id": session.tenant_id,
                            },
                            "teams": {
                                "configured": ctx.chat.teams.config.enabled,
                                "allowed": ctx.chat.teams.config.allows(session),
                                "connected": bool(session.graph_access_token or session.graph_refresh_token),
                            },
                        })
                    return

                if path == "/auth/login":
                    auth_url, signed_state = ctx.auth.start_login(self._request_origin())
                    state_cookie = _format_cookie(
                        STATE_COOKIE, signed_state, max_age=600, secure=ctx.auth_config.cookie_secure,
                    )
                    self._send_redirect(auth_url, cookies=[state_cookie])
                    return

                if path == "/auth/teams/login":
                    session = self._require_session()
                    ctx.chat.teams.config.authorize(session)
                    auth_url, signed_state = ctx.auth.start_login(self._request_origin(), graph_session=session)
                    state_cookie = _format_cookie(
                        STATE_COOKIE, signed_state, max_age=600, secure=ctx.auth_config.cookie_secure,
                    )
                    self._send_redirect(auth_url, cookies=[state_cookie])
                    return

                if path == "/auth/callback":
                    if "error" in query:
                        desc = (query.get("error_description") or query.get("error") or ["Přihlášení nebylo dokončeno."])[0]
                        safe_err = urllib_quote_param(redact_sensitive(desc)[:180])
                        clear_state = _format_cookie(
                            STATE_COOKIE, "", max_age=0, secure=ctx.auth_config.cookie_secure,
                        )
                        self._send_redirect(f"/?auth_error={safe_err}", cookies=[clear_state])
                        return

                    code = (query.get("code") or [""])[0]
                    state = (query.get("state") or [""])[0]
                    cookies = self._parse_cookies()
                    _, signed_session = ctx.auth.complete_login(
                        code=code, state=state, signed_state_cookie=cookies.get(STATE_COOKIE),
                        signed_session_cookie=cookies.get(SESSION_COOKIE),
                    )
                    sess_cookie = _format_cookie(
                        SESSION_COOKIE, signed_session, max_age=8 * 3600, secure=ctx.auth_config.cookie_secure,
                    )
                    clear_state = _format_cookie(
                        STATE_COOKIE, "", max_age=0, secure=ctx.auth_config.cookie_secure,
                    )
                    self._send_redirect("/", cookies=[sess_cookie, clear_state])
                    return

                if path == "/api/portal":
                    self._require_session()
                    self._send_json(200, ctx.portal_payload)
                    return

                if path == "/api/agents":
                    self._require_session()
                    force = (query.get("refresh") or ["0"])[0] == "1"
                    info = ctx.agents.inspect_agents(force=force)
                    self._send_json(200, info)
                    return

                if path == "/api/chat/conversations":
                    session = self._require_session()
                    if "version" in query:
                        version = (query.get("version") or ["v0"])[0]
                        view = ctx.chat.get_conversation_view(session.user_oid, version, session.session_id)
                    else:
                        view = ctx.chat.get_all_conversations_view(session.user_oid, session.session_id)
                    self._send_json(200, view)
                    return

                if path.startswith("/api/chat/runs/"):
                    session = self._require_session()
                    run_id = path.removeprefix("/api/chat/runs/").strip("/")
                    run_data = ctx.chat.get_run(session.user_oid, run_id, session.session_id)
                    self._send_json(200, run_data)
                    return

                if path.startswith("/api/teams/drafts/"):
                    session = self._require_session()
                    draft_id = path.removeprefix("/api/teams/drafts/")
                    self._send_json(200, ctx.chat.preview_teams_draft(session, draft_id))
                    return

                if path == "/" or path == "/index.html":
                    self._serve_static("index.html")
                    return

                if path.startswith("/static/"):
                    self._serve_static(path.removeprefix("/static/"))
                    return

                self._send_json(404, {"error": "Cesta nenalezena."})

            except AuthError as exc:
                self._send_json(exc.status, {"error": str(exc)})
            except ChatValidationError as exc:
                self._send_json(exc.status, {"error": str(exc), **exc.extra})

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlsplit(self.path)
            path = parsed.path

            try:
                if path == "/auth/logout":
                    session = self._current_session()
                    if session is not None:
                        ctx.auth.verify_csrf(session, self.headers.get("X-CSRF-Token"))
                        cookies = self._parse_cookies()
                        uid = ctx.auth.logout(cookies.get(SESSION_COOKIE))
                        if uid:
                            ctx.chat.clear_user_state(uid)
                    clear_cookie = _format_cookie(
                        SESSION_COOKIE, "", max_age=0, secure=ctx.auth_config.cookie_secure,
                    )
                    self._send_json(200, {"logged_out": True}, extra_headers=[("Set-Cookie", clear_cookie)])
                    return

                if path == "/api/chat/conversations/reset":
                    session = self._require_session()
                    ctx.auth.verify_csrf(session, self.headers.get("X-CSRF-Token"))
                    body = self._read_json_body()
                    view = ctx.chat.reset_conversation(session.user_oid, str(body.get("version") or ""))
                    self._send_json(200, view)
                    return

                if path == "/api/chat/runs":
                    session = self._require_session()
                    ctx.auth.verify_csrf(session, self.headers.get("X-CSRF-Token"))
                    body = self._read_json_body()
                    started = ctx.chat.start_run(
                        user_oid=session.user_oid,
                        version=str(body.get("version") or ""),
                        message=str(body.get("message") or ""),
                        conversation_id=body.get("conversation_id"),
                        include_run_context=bool(body.get("include_run_context", True)),
                        user_token_fn=ctx.auth.user_token_provider(session),
                        session=session,
                    )
                    self._send_json(202, started)
                    return

                if path == "/api/teams/send":
                    session = self._require_session()
                    ctx.auth.verify_csrf(session, self.headers.get("X-CSRF-Token"))
                    body = self._read_json_body()
                    if set(body) != {"draft_id"} or not isinstance(body["draft_id"], str) or not body["draft_id"]:
                        raise ChatValidationError("Potvrzení smí obsahovat pouze ID konceptu.", 400)
                    result = ctx.chat.send_teams_draft(
                        session, body["draft_id"], ctx.auth.graph_token_provider(session),
                    )
                    self._send_json(200, result)
                    return

                self._send_json(404, {"error": "Cesta nenalezena."})

            except AuthError as exc:
                self._send_json(exc.status, {"error": str(exc)})
            except ChatValidationError as exc:
                self._send_json(exc.status, {"error": str(exc), **exc.extra})

    return PortalRequestHandler


def urllib_quote_param(value: str) -> str:
    from urllib.parse import quote
    return quote(value, safe="")


def create_http_server(host: str = "0.0.0.0", port: int = 8000,
                       ctx: WebAppContext | None = None) -> ThreadingHTTPServer:
    app_ctx = ctx or WebAppContext.from_env()
    handler = make_handler(app_ctx)
    return ThreadingHTTPServer((host, port), handler)


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8000"))
    srv = create_http_server(host=host, port=port)
    LOGGER.info("Starting Contoso Moravia portal on http://%s:%d", host, port)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
