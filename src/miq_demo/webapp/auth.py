"""Entra ID OIDC/PKCE authentication with Managed Identity Federated Credential (zero secrets).

Architecture:
- App-to-Foundry metadata/health calls use the Azure Container App's User-Assigned Managed Identity
  for ``https://ai.azure.com/.default``.
- End-user sign-in (Jana Králová) uses OAuth 2.0 Authorization Code + PKCE against the single demo
  Entra tenant. At the confidential token endpoint, the backend authenticates using a JWT assertion
  from its User-Assigned Managed Identity (``api://AzureADTokenExchange/.default``) instead of any
  stored client secret.
- Delegated ``https://ai.azure.com/user_impersonation`` tokens remain strictly in server memory bound
  to the signed-in user's Entra ``oid`` and an HMAC-signed ``HttpOnly`` session cookie.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import http.client
import json
import os
import re
import secrets
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

AI_SCOPE = "https://ai.azure.com/user_impersonation"
AI_MI_SCOPE = "https://ai.azure.com/.default"
AI_RESOURCE = "https://ai.azure.com"
FIC_EXCHANGE_SCOPE = "api://AzureADTokenExchange/.default"
FIC_EXCHANGE_RESOURCE = "api://AzureADTokenExchange"
CLIENT_ASSERTION_TYPE = "urn:ietf:params:oauth:client-assertion-type:jwt-bearer"

LOGIN_SCOPES = f"openid profile email offline_access {AI_SCOPE}"
GRAPH_SCOPE = "https://graph.microsoft.com/ChatMessage.Send"
GRAPH_LOGIN_SCOPES = f"openid profile email offline_access {GRAPH_SCOPE}"
SESSION_COOKIE = "miq_session"
STATE_COOKIE = "miq_oauth_state"
PENDING_AUTH_TTL = 600
MAX_PENDING_AUTH = 256
SESSION_TTL = 8 * 3600
TOKEN_REFRESH_SKEW = 180

_SECRET_PATTERNS = (
    re.compile(r"(/auth/callback\?)[^\s\"']+", re.IGNORECASE),
    re.compile(r"(Bearer\s+)[A-Za-z0-9._~+/=-]+", re.IGNORECASE),
    re.compile(r"((?:access_token|refresh_token|id_token|client_assertion|code|code_verifier|state)[=\"':\s]+)[^\s&\"',}]+",
               re.IGNORECASE),
    re.compile(r"((?:miq_session|miq_oauth_state)=)[^;\s]+", re.IGNORECASE),
)


def redact_sensitive(text: str) -> str:
    """Strip bearer tokens, OAuth codes/assertions, and session cookies before logging or error display."""
    out = str(text)
    for pat in _SECRET_PATTERNS:
        out = pat.sub(r"\1[REDACTED]", out)
    return out


class AuthError(RuntimeError):
    def __init__(self, message: str, status: int = 401):
        super().__init__(redact_sensitive(message))
        self.status = status


@dataclass(frozen=True)
class AuthConfig:
    tenant_id: str
    client_id: str
    uami_client_id: str = ""
    public_base_url: str = ""
    cookie_secure: bool = True
    session_secret: bytes = field(default_factory=lambda: secrets.token_bytes(32), repr=False)
    allow_local_cli_mi: bool = False
    local_cli_config_dir: str | None = None

    @classmethod
    def from_env(cls) -> AuthConfig:
        raw_secret = os.environ.get("MIQ_SESSION_SECRET", "").strip()
        secret_bytes = hashlib.sha256(raw_secret.encode("utf-8")).digest() if raw_secret else secrets.token_bytes(32)
        cookie_secure = os.environ.get("MIQ_COOKIE_SECURE", "true").lower() not in ("0", "false", "no")
        return cls(
            tenant_id=os.environ.get("ENTRA_TENANT_ID", "").strip(),
            client_id=os.environ.get("ENTRA_CLIENT_ID", "").strip(),
            uami_client_id=os.environ.get("AZURE_CLIENT_ID", "").strip(),
            public_base_url=os.environ.get("PUBLIC_BASE_URL", "").strip().rstrip("/"),
            cookie_secure=cookie_secure,
            session_secret=secret_bytes,
            allow_local_cli_mi=os.environ.get("MIQ_LOCAL_DEV_CLI_MI", "").lower() in ("1", "true", "yes"),
            local_cli_config_dir=os.environ.get("AZURE_CONFIG_DIR") or None,
        )

    @property
    def authority(self) -> str:
        return f"https://login.microsoftonline.com/{self.tenant_id}"

    @property
    def authorize_endpoint(self) -> str:
        return f"{self.authority}/oauth2/v2.0/authorize"

    @property
    def token_endpoint(self) -> str:
        return f"{self.authority}/oauth2/v2.0/token"

    @property
    def expected_issuer(self) -> str:
        return f"https://login.microsoftonline.com/{self.tenant_id}/v2.0"

    @property
    def interactive_enabled(self) -> bool:
        return bool(self.tenant_id and self.client_id)


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    padded = segment + "=" * (-len(segment) % 4)
    return base64.urlsafe_b64decode(padded.encode("ascii"))


def decode_jwt_claims_unverified(token: str) -> dict[str, Any]:
    """Decode JWT payload received directly over TLS from Entra's token endpoint (OIDC Core 3.1.3.7)."""
    parts = token.split(".")
    if len(parts) != 3:
        raise AuthError("Neplatný formát OIDC tokenu.", 401)
    try:
        payload = json.loads(_b64url_decode(parts[1]).decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        raise AuthError("Nelze dekódovat OIDC token.", 401) from exc
    if not isinstance(payload, dict):
        raise AuthError("Neplatný obsah OIDC tokenu.", 401)
    return payload


def validate_id_token_claims(claims: dict[str, Any], *, tenant_id: str, client_id: str,
                             expected_nonce: str, now: float | None = None) -> dict[str, str]:
    """Validate issuer, tenant, audience, expiry, nonce, and subject/oid on Entra v2.0 ID token."""
    ts = time.time() if now is None else now
    expected_iss = f"https://login.microsoftonline.com/{tenant_id}/v2.0"
    if claims.get("tid") != tenant_id or claims.get("iss") != expected_iss:
        raise AuthError("Přihlášení zamítnuto: účet nepatří do povoleného demo tenantu.", 403)
    aud = claims.get("aud")
    aud_ok = aud == client_id or (isinstance(aud, list) and client_id in aud)
    if not aud_ok:
        raise AuthError("Přihlášení zamítnuto: nesouhlasí cílová aplikace (aud).", 401)
    if claims.get("nonce") != expected_nonce:
        raise AuthError("Přihlášení zamítnuto: neplatný parametr nonce.", 401)
    exp = claims.get("exp")
    if not isinstance(exp, (int, float)) or exp <= ts - 30:
        raise AuthError("Platnost přihlašovacího tokenu vypršela.", 401)
    oid = str(claims.get("oid") or claims.get("sub") or "").strip()
    if not oid:
        raise AuthError("Přihlášení zamítnuto: v tokenu chybí identifikátor uživatele (oid).", 401)
    upn = str(claims.get("preferred_username") or claims.get("upn") or claims.get("email") or "").strip()
    name = str(claims.get("name") or upn or oid).strip()
    return {"oid": oid, "upn": upn, "name": name, "tid": tenant_id}


class ManagedIdentityProvider:
    """Acquires tokens from Azure Container Apps Managed Identity (with caching)."""

    def __init__(self, config: AuthConfig,
                 http_get: Callable[[str, dict[str, str]], tuple[int, dict[str, Any]]] | None = None):
        self._config = config
        self._http_get = http_get or _default_json_get
        self._lock = threading.Lock()
        self._cache: dict[str, tuple[str, float]] = {}
        self._sdk_credential: Any = None
        if not http_get and (os.environ.get("IDENTITY_ENDPOINT") or os.environ.get("MSI_ENDPOINT")):
            try:
                from azure.identity import ManagedIdentityCredential  # type: ignore[import-not-found]
                self._sdk_credential = ManagedIdentityCredential(client_id=config.uami_client_id or None)
            except Exception:
                self._sdk_credential = None

    @property
    def mode(self) -> str:
        if os.environ.get("IDENTITY_ENDPOINT") or os.environ.get("MSI_ENDPOINT"):
            return "aca-managed-identity"
        if self._config.allow_local_cli_mi:
            return "local-dev-az-cli"
        return "unconfigured"

    def get_token(self, scope_or_resource: str) -> str:
        resource = scope_or_resource.removesuffix("/.default")
        scope = f"{resource}/.default"
        now = time.time()
        with self._lock:
            cached = self._cache.get(resource)
            if cached and cached[1] > now + 120:
                return cached[0]

        if self._sdk_credential is not None:
            from azure.core.exceptions import AzureError  # type: ignore[import-not-found]
            try:
                tok = self._sdk_credential.get_token(scope)
            except AzureError as exc:
                raise AuthError("Managed Identity token se nepodařilo získat. Ověřte konfiguraci identity.", 502) from exc
            with self._lock:
                self._cache[resource] = (tok.token, float(tok.expires_on))
            return tok.token

        endpoint = os.environ.get("IDENTITY_ENDPOINT")
        header = os.environ.get("IDENTITY_HEADER")
        if endpoint and header:
            params: dict[str, str] = {"api-version": "2019-08-01", "resource": resource}
            if self._config.uami_client_id:
                params["client_id"] = self._config.uami_client_id
            url = f"{endpoint}?{urllib.parse.urlencode(params)}"
            status, payload = self._http_get(url, {"X-IDENTITY-HEADER": header})
            if status >= 300 or not isinstance(payload, dict) or not payload.get("access_token"):
                raise AuthError(f"Managed Identity token selhal (HTTP {status}).", 502)
            token = str(payload["access_token"])
            expires_on = float(payload.get("expires_on") or (now + 3300))
            with self._lock:
                self._cache[resource] = (token, expires_on)
            return token

        if self._config.allow_local_cli_mi:
            env = dict(os.environ)
            if self._config.local_cli_config_dir:
                env["AZURE_CONFIG_DIR"] = self._config.local_cli_config_dir
            proc = subprocess.run(
                ["az", "account", "get-access-token", "--resource", resource, "--query", "accessToken", "-o", "tsv"],
                check=False, capture_output=True, text=True, env=env, timeout=20,
            )
            if proc.returncode != 0 or not proc.stdout.strip():
                raise AuthError("Lokální az CLI token pro vývoj není dostupný.", 502)
            token = proc.stdout.strip()
            with self._lock:
                self._cache[resource] = (token, now + 900)
            return token

        raise AuthError("Managed Identity není v tomto prostředí nakonfigurována.", 503)

    def get_foundry_app_token(self) -> str:
        return self.get_token(AI_MI_SCOPE)

    def get_federated_assertion(self) -> str:
        return self.get_token(FIC_EXCHANGE_SCOPE)


def _default_json_get(url: str, headers: dict[str, str]) -> tuple[int, dict[str, Any]]:
    req = urllib.request.Request(url, method="GET", headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(raw)
        except json.JSONDecodeError:
            return e.code, {"error": raw[:400]}


def _default_form_post(url: str, data: dict[str, str]) -> tuple[int, dict[str, Any]]:
    encoded = urllib.parse.urlencode(data).encode("utf-8")
    req = urllib.request.Request(
        url, data=encoded, method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(raw)
        except json.JSONDecodeError:
            return e.code, {"error": raw[:400]}


@dataclass
class PendingAuthFlow:
    state: str
    nonce: str
    code_verifier: str
    redirect_uri: str
    created_at: float
    scopes: str = LOGIN_SCOPES
    session_id: str | None = None


@dataclass
class UserSession:
    session_id: str
    csrf_token: str
    user_oid: str
    user_upn: str
    user_name: str
    tenant_id: str
    foundry_access_token: str = field(repr=False)
    foundry_refresh_token: str = field(default="", repr=False)
    token_expires_at: float = 0.0
    created_at: float = field(default_factory=time.time)
    graph_access_token: str = field(default="", repr=False)
    graph_refresh_token: str = field(default="", repr=False)
    graph_token_expires_at: float = 0.0


class EntraAuthManager:
    """Manages PKCE login flows, Federated Identity token exchange/refresh, and signed session cookies."""

    def __init__(self, config: AuthConfig, mi: ManagedIdentityProvider,
                 form_post: Callable[[str, dict[str, str]], tuple[int, dict[str, Any]]] = _default_form_post,
                 clock: Callable[[], float] = time.time):
        self.config = config
        self.mi = mi
        self._form_post = form_post
        self._clock = clock
        self._lock = threading.Lock()
        self._pending: dict[str, PendingAuthFlow] = {}
        self._sessions: dict[str, UserSession] = {}

    def sign_value(self, value: str) -> str:
        sig = hmac.new(self.config.session_secret, value.encode("utf-8"), hashlib.sha256).hexdigest()
        return f"{value}.{sig}"

    def unsign_value(self, signed: str | None) -> str | None:
        if not signed or "." not in signed:
            return None
        value, sig = signed.rsplit(".", 1)
        expected = hmac.new(self.config.session_secret, value.encode("utf-8"), hashlib.sha256).hexdigest()
        return value if hmac.compare_digest(sig, expected) else None

    def resolve_redirect_uri(self, request_origin: str) -> str:
        base = self.config.public_base_url or request_origin.rstrip("/")
        return f"{base}/auth/callback"

    def start_login(self, request_origin: str, *, graph_session: UserSession | None = None) -> tuple[str, str]:
        """Return ``(authorize_url, signed_state_cookie_value)``."""
        if not self.config.interactive_enabled:
            raise AuthError("Přihlášení Entra ID není nakonfigurováno (chybí ENTRA_CLIENT_ID / ENTRA_TENANT_ID).", 503)
        now = self._clock()
        state = secrets.token_urlsafe(32)
        nonce = secrets.token_urlsafe(32)
        verifier = secrets.token_urlsafe(48)
        challenge = _b64url_encode(hashlib.sha256(verifier.encode("ascii")).digest())
        redirect_uri = self.resolve_redirect_uri(request_origin)
        scopes = GRAPH_LOGIN_SCOPES if graph_session else LOGIN_SCOPES

        with self._lock:
            self._prune_locked(now)
            if len(self._pending) >= MAX_PENDING_AUTH:
                oldest = min(self._pending.values(), key=lambda p: p.created_at)
                self._pending.pop(oldest.state, None)
            self._pending[state] = PendingAuthFlow(
                state=state, nonce=nonce, code_verifier=verifier,
                redirect_uri=redirect_uri, created_at=now,
                scopes=scopes, session_id=graph_session.session_id if graph_session else None,
            )

        params = {
            "client_id": self.config.client_id,
            "response_type": "code",
            "redirect_uri": redirect_uri,
            "response_mode": "query",
            "scope": scopes,
            "state": state,
            "nonce": nonce,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "prompt": "select_account",
        }
        return f"{self.config.authorize_endpoint}?{urllib.parse.urlencode(params)}", self.sign_value(state)

    def complete_login(self, *, code: str, state: str, signed_state_cookie: str | None,
                       signed_session_cookie: str | None = None) -> tuple[UserSession, str]:
        """Exchange a PKCE code for Foundry login or a separate session-bound Graph connection."""
        cookie_state = self.unsign_value(signed_state_cookie)
        if not state or not cookie_state or not hmac.compare_digest(state, cookie_state):
            raise AuthError("Neplatný stav přihlášení (ochrana CSRF). Spusťte přihlášení znovu.", 400)

        now = self._clock()
        with self._lock:
            self._prune_locked(now)
            flow = self._pending.pop(state, None)
        if flow is None or now - flow.created_at > PENDING_AUTH_TTL:
            raise AuthError("Přihlašovací relace vypršela. Přihlaste se prosím znovu.", 400)
        graph_session = None
        if flow.session_id:
            graph_session = self.get_session(signed_session_cookie)
            if graph_session is None or graph_session.session_id != flow.session_id:
                raise AuthError("Připojení Teams patří do jiné nebo zaniklé relace. Přihlaste se znovu.", 401)

        try:
            assertion = self.mi.get_federated_assertion()
            status, payload = self._form_post(self.config.token_endpoint, {
                "client_id": self.config.client_id,
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": flow.redirect_uri,
                "code_verifier": flow.code_verifier,
                "client_assertion_type": CLIENT_ASSERTION_TYPE,
                "client_assertion": assertion,
                "scope": flow.scopes,
            })
        except (OSError, http.client.HTTPException, ValueError) as exc:
            if flow.session_id:
                raise AuthError("Připojení Teams selhalo při výměně tokenu. Nic se neodeslalo; připojení spusťte znovu.", 502) from exc
            raise
        if status >= 300 or not isinstance(payload, dict) or not payload.get("access_token"):
            if flow.session_id:
                raise AuthError("Entra odmítla delegovaný token Teams. Ověřte souhlas ChatMessage.Send; nic se neodeslalo.", 401)
            err = payload.get("error_description") or payload.get("error") or f"HTTP {status}"
            raise AuthError(f"Výměna tokenu Entra ID selhala: {str(err)[:240]}", 401)

        id_token = str(payload.get("id_token") or "")
        if not id_token:
            raise AuthError("Entra ID nevrátila id_token pro ověření identity uživatele.", 401)

        claims = decode_jwt_claims_unverified(id_token)
        principal = validate_id_token_claims(
            claims, tenant_id=self.config.tenant_id, client_id=self.config.client_id,
            expected_nonce=flow.nonce, now=now,
        )
        if graph_session:
            if (principal["oid"] != graph_session.user_oid
                    or principal["upn"].casefold() != graph_session.user_upn.casefold()):
                raise AuthError("Teams musí být připojeny stejným účtem jako aktuální relace Jany.", 403)
            expires_in = self._validate_graph_token_response(payload)
            with self._lock:
                self._prune_locked(self._clock())
                if self._sessions.get(graph_session.session_id) is not graph_session:
                    raise AuthError("Přihlašovací relace během připojení Teams vypršela.", 401)
                graph_session.graph_access_token = str(payload["access_token"])
                graph_session.graph_refresh_token = str(payload.get("refresh_token") or "")
                graph_session.graph_token_expires_at = self._clock() + expires_in
            return graph_session, self.sign_value(graph_session.session_id)
        expires_in = int(payload.get("expires_in") or 3600)
        session = UserSession(
            session_id=secrets.token_urlsafe(32),
            csrf_token=secrets.token_urlsafe(32),
            user_oid=principal["oid"],
            user_upn=principal["upn"],
            user_name=principal["name"],
            tenant_id=principal["tid"],
            foundry_access_token=str(payload["access_token"]),
            foundry_refresh_token=str(payload.get("refresh_token") or ""),
            token_expires_at=now + expires_in,
            created_at=now,
        )
        with self._lock:
            self._sessions[session.session_id] = session
        return session, self.sign_value(session.session_id)

    def get_session(self, signed_session_cookie: str | None) -> UserSession | None:
        sid = self.unsign_value(signed_session_cookie)
        if not sid:
            return None
        now = self._clock()
        with self._lock:
            self._prune_locked(now)
            return self._sessions.get(sid)

    def verify_csrf(self, session: UserSession, header_token: str | None) -> None:
        if not header_token or not hmac.compare_digest(session.csrf_token, header_token):
            raise AuthError("Neplatný nebo chybějící bezpečnostní token (CSRF).", 403)

    def logout(self, signed_session_cookie: str | None) -> str | None:
        sid = self.unsign_value(signed_session_cookie)
        if not sid:
            return None
        with self._lock:
            removed = self._sessions.pop(sid, None)
        return removed.user_oid if removed else None

    def create_direct_session(self, *, user_oid: str, user_upn: str, user_name: str,
                              foundry_access_token: str, expires_in: int = 3600,
                              graph_access_token: str = "") -> tuple[UserSession, str]:
        """Used only in automated unit/integration tests."""
        now = self._clock()
        session = UserSession(
            session_id=secrets.token_urlsafe(32),
            csrf_token=secrets.token_urlsafe(32),
            user_oid=user_oid,
            user_upn=user_upn,
            user_name=user_name,
            tenant_id=self.config.tenant_id or "test-tenant",
            foundry_access_token=foundry_access_token,
            token_expires_at=now + expires_in,
            created_at=now,
            graph_access_token=graph_access_token,
            graph_token_expires_at=now + expires_in if graph_access_token else 0,
        )
        with self._lock:
            self._sessions[session.session_id] = session
        return session, self.sign_value(session.session_id)

    def user_token_provider(self, session: UserSession) -> Callable[[], str]:
        """Return a callable yielding a fresh delegated Foundry bearer token for ``session``."""
        def get_token() -> str:
            now = self._clock()
            if session.token_expires_at > now + TOKEN_REFRESH_SKEW:
                return session.foundry_access_token
            if not session.foundry_refresh_token:
                raise AuthError("Delegovaný token uživatele vypršel. Přihlaste se prosím znovu.", 401)
            with self._lock:
                now = self._clock()
                if session.token_expires_at > now + TOKEN_REFRESH_SKEW:
                    return session.foundry_access_token
                assertion = self.mi.get_federated_assertion()
                status, payload = self._form_post(self.config.token_endpoint, {
                    "client_id": self.config.client_id,
                    "grant_type": "refresh_token",
                    "refresh_token": session.foundry_refresh_token,
                    "client_assertion_type": CLIENT_ASSERTION_TYPE,
                    "client_assertion": assertion,
                    "scope": LOGIN_SCOPES,
                })
                if status >= 300 or not isinstance(payload, dict) or not payload.get("access_token"):
                    raise AuthError("Obnovení delegovaného tokenu selhalo. Přihlaste se prosím znovu.", 401)
                session.foundry_access_token = str(payload["access_token"])
                if payload.get("refresh_token"):
                    session.foundry_refresh_token = str(payload["refresh_token"])
                session.token_expires_at = now + int(payload.get("expires_in") or 3600)
                return session.foundry_access_token
        return get_token

    def graph_token_provider(self, session: UserSession) -> Callable[[], str]:
        """Never substitute a Foundry/app token for the separate delegated Graph token."""
        def get_token() -> str:
            with self._lock:
                now = self._clock()
                self._prune_locked(now)
                if self._sessions.get(session.session_id) is not session:
                    raise AuthError("Přihlašovací relace vypršela.", 401)
                if session.graph_access_token and session.graph_token_expires_at > now + TOKEN_REFRESH_SKEW:
                    return session.graph_access_token
                if not session.graph_refresh_token:
                    raise AuthError("Chybí platný delegovaný token ChatMessage.Send. Připojte Teams; nic se automaticky neodešle.", 401)
                try:
                    assertion = self.mi.get_federated_assertion()
                    status, payload = self._form_post(self.config.token_endpoint, {
                        "client_id": self.config.client_id,
                        "grant_type": "refresh_token",
                        "refresh_token": session.graph_refresh_token,
                        "client_assertion_type": CLIENT_ASSERTION_TYPE,
                        "client_assertion": assertion,
                        "scope": GRAPH_SCOPE,
                    })
                except (OSError, http.client.HTTPException, ValueError) as exc:
                    raise AuthError("Obnovení tokenu Teams nelze potvrdit. Připojte Teams znovu; nic se automaticky neodešle.", 401) from exc
                if status >= 300 or not isinstance(payload, dict) or not payload.get("access_token"):
                    raise AuthError("Obnovení delegovaného tokenu Teams selhalo. Připojte Teams znovu.", 401)
                expires_in = self._validate_graph_token_response(payload)
                session.graph_access_token = str(payload["access_token"])
                if payload.get("refresh_token"):
                    session.graph_refresh_token = str(payload["refresh_token"])
                session.graph_token_expires_at = self._clock() + expires_in
                return session.graph_access_token
        return get_token

    @staticmethod
    def _validate_graph_token_response(payload: dict[str, Any]) -> int:
        scope = payload.get("scope")
        if not isinstance(scope, str) or not {"ChatMessage.Send", GRAPH_SCOPE}.intersection(scope.split()):
            raise AuthError("Entra nepotvrdila delegované oprávnění ChatMessage.Send. Připojte Teams znovu.", 403)
        token = payload.get("access_token")
        expires_in = payload.get("expires_in")
        if (not isinstance(token, str) or not token.strip()
                or not isinstance(expires_in, int) or isinstance(expires_in, bool) or expires_in <= 0
                or not isinstance(payload.get("refresh_token", ""), str)):
            raise AuthError("Entra nevrátila platný delegovaný token Teams. Připojte Teams znovu.", 401)
        return expires_in

    def _prune_locked(self, now: float) -> None:
        expired_flows = [k for k, v in self._pending.items() if now - v.created_at > PENDING_AUTH_TTL]
        for k in expired_flows:
            self._pending.pop(k, None)
        expired_sessions = [k for k, s in self._sessions.items() if now - s.created_at > SESSION_TTL]
        for k in expired_sessions:
            self._sessions.pop(k, None)
