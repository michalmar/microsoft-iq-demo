"""Work IQ seed stage (#12): seed, verify and reset Jana's demo mail, Teams chats and calendar.

    python3 -m miq_demo.workiq_seed seed   [--date YYYY-MM-DD] [--root DIR] [--non-interactive]
    python3 -m miq_demo.workiq_seed verify [--date YYYY-MM-DD] [--root DIR]
    python3 -m miq_demo.workiq_seed reset  [--date YYYY-MM-DD] [--root DIR]
    python3 -m miq_demo.workiq_seed auth   [lukas martina]          # device-code sign-in, caches tokens

Mail, Martina's auto-reply and the 14:00 meeting use the seeder app token. Teams 1:1 messages are
posted with the *sender's* delegated token (ROPC on the seeder public client, then a device-code
fallback that tells the operator exactly what to do). Every write passes :func:`scoped`: it only
touches the four demo personas, only lets fictional ``.example`` or persona addresses appear in
bodies, and refuses any send/reply/forward/accept action. Reset deletes only items carrying the seed
marker, seeded chat texts posted by their sender, Jana's drafts addressed solely to demo addresses
(Karel's finale drafts) and Martina's seeded auto-reply.
"""
from __future__ import annotations

import argparse
import base64
import html
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Mapping, MutableMapping
from datetime import date, datetime, timezone
from pathlib import Path

from miq_demo.identities import ApiError, LiveTransport, SecretFile
from miq_demo.m365_content import MARKER_PROPERTY, M365Content, generate_m365

GRAPH = "https://graph.microsoft.com/v1.0"
Transport = Callable[..., dict]
CHAT_SCOPES = "https://graph.microsoft.com/Chat.ReadWrite https://graph.microsoft.com/ChatMessage.Send offline_access"


class AuthRequired(RuntimeError):
    """A persona's delegated token needs a human sign-in (device code); the message says how."""


class ScopeViolation(RuntimeError):
    pass


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _q(v: str) -> str:
    return urllib.parse.quote(v, safe="@")


def _text(content: str) -> str:
    """Graph may return chat/auto-reply text as HTML; compare on the visible text."""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", content or "")).split())


# -- scope guard -------------------------------------------------------------------

_WRITE_ROUTES = [
    ("POST", r"/users/([^/]+)/mailFolders/inbox/messages"),
    ("POST", r"/users/([^/]+)/messages/[^/]+/permanentDelete"),
    ("PATCH", r"/users/([^/]+)/mailboxSettings"),
    ("POST", r"/users/([^/]+)/events"),
    ("DELETE", r"/users/([^/]+)/events/[^/]+"),
    ("POST", r"/chats"),
    ("POST", r"/chats/[^/]+/messages"),
    ("POST", r"/users/([^/]+)/chats/[^/]+/messages/[^/]+/softDelete"),
]


def _addresses(node) -> list[str]:
    if isinstance(node, dict):
        out = [node["address"]] if isinstance(node.get("address"), str) else []
        bind = node.get("user@odata.bind")
        if isinstance(bind, str):
            out += re.findall(r"users\('([^']+)'\)", bind)
        return out + [a for v in node.values() for a in _addresses(v)]
    if isinstance(node, list):
        return [a for v in node for a in _addresses(v)]
    return []


def scoped(http: Transport, content: M365Content) -> Transport:
    """Wrap a transport so writes can only touch demo personas and demo addresses, and never send."""
    personas = set(content.upns.values())
    allowed = {a.lower() for a in content.demo_addresses}

    def call(method: str, url: str, body: dict | None = None, token: str = "graph") -> dict:
        if method != "GET":
            if not url.startswith(GRAPH + "/"):
                raise ScopeViolation(f"{method} outside Graph: {url}")
            path = urllib.parse.unquote(url[len(GRAPH):].split("?")[0])
            route = next((m for verb, pat in _WRITE_ROUTES if verb == method
                          for m in [re.fullmatch(pat, path)] if m), None)
            if route is None:
                raise ScopeViolation(f"{method} {path} is not a permitted seed/reset action")
            if route.re.groups and route.group(1).lower() not in personas:
                raise ScopeViolation(f"{route.group(1)} is not a demo persona")
            if token.startswith("user:") and token[5:].lower() not in personas:
                raise ScopeViolation(f"delegated token for non-persona {token[5:]}")
            stray = {a.lower() for a in _addresses(body or {})} - allowed
            if stray:
                raise ScopeViolation(f"non-demo addresses in {method} {path}: {sorted(stray)}")
            if path == "/chats" and {a.lower() for a in _addresses(body or {})} - personas:
                raise ScopeViolation("chat members must be demo personas")
        return http(method, url, body, token)

    return call


# -- Graph helpers ---------------------------------------------------------------------

def _marker_filter(marker: str) -> str:
    f = f"singleValueExtendedProperties/Any(ep: ep/id eq '{MARKER_PROPERTY}' and ep/value eq '{marker}')"
    return urllib.parse.quote(f, safe="")


def _find_marked(http: Transport, upn: str, collection: str, marker: str, select: str) -> list[dict]:
    url = f"{GRAPH}/users/{_q(upn)}/{collection}?$filter={_marker_filter(marker)}&$select={select}"
    return http("GET", url, None, "app").get("value", [])


def _list_all(http: Transport, url: str, token: str = "app") -> list[dict]:
    out: list[dict] = []
    while url:
        page = http("GET", url, None, token)
        out += page.get("value", [])
        url = page.get("@odata.nextLink", "")
    return out


def _delete_message(http: Transport, upn: str, mid: str) -> None:
    http("POST", f"{GRAPH}/users/{_q(upn)}/messages/{mid}/permanentDelete", None, "app")


def _delete_event(http: Transport, upn: str, eid: str) -> None:
    http("DELETE", f"{GRAPH}/users/{_q(upn)}/events/{eid}", None, "app")


def _event_start_utc(ev: dict) -> str:
    start = ev.get("start") or {}
    assert start.get("timeZone", "UTC") == "UTC", start
    return start.get("dateTime", "")[:19] + "Z"


def _one_on_one(http: Transport, sender: str, recipient: str) -> str:
    member = "#microsoft.graph.aadUserConversationMember"
    body = {"chatType": "oneOnOne", "members": [
        {"@odata.type": member, "roles": ["owner"], "user@odata.bind": f"{GRAPH}/users('{u}')"}
        for u in (sender, recipient)]}
    return http("POST", f"{GRAPH}/chats", body, f"user:{sender}")["id"]


def _me(http: Transport, upn: str) -> dict:
    """The sender's directory id. Delegated tokens carry only Chat scopes, so the app token resolves it;
    DelegatedAuth already proved the token's upn and verify() checks each message's from.user.id."""
    me = http("GET", f"{GRAPH}/users/{_q(upn)}?$select=id,userPrincipalName", None, "app")
    if me.get("userPrincipalName", "").lower() != upn.lower():
        raise ScopeViolation(f"{upn} resolved to {me.get('userPrincipalName')}")
    return me


def _sender_messages(http: Transport, chat_id: str, sender: str, sender_id: str, *texts: str) -> list[dict]:
    wanted = {_text(t) for t in texts}
    msgs = http("GET", f"{GRAPH}/chats/{chat_id}/messages?$top=50", None, f"user:{sender}").get("value", [])
    return [m for m in msgs if m.get("deletedDateTime") is None
            and ((m.get("from") or {}).get("user") or {}).get("id") == sender_id
            and _text((m.get("body") or {}).get("content", "")) in wanted]


def _soft_delete(http: Transport, msg: ChatMessage, chat_id: str, found: list[dict]) -> None:
    for x in found:
        http("POST", f"{GRAPH}/users/{_q(msg.sender_upn)}/chats/{chat_id}/messages/{x['id']}/softDelete",
             None, f"user:{msg.sender_upn}")


def _ooo_is_ours(setting: Mapping, content: M365Content) -> bool:
    return f"({content.out_of_office.deputy_upn})" in _text(setting.get("internalReplyMessage", "")).lower()


def _demo_only(recipients: list[dict], allowed: set[str]) -> bool:
    addrs = {a.lower() for a in _addresses(recipients)}
    return bool(addrs) and addrs <= allowed


# -- seed ------------------------------------------------------------------------------

def seed(http: Transport, c: M365Content, only: str | None = None) -> list[dict]:
    """Seed every story item, or with ``only="chat:<key>"`` just that Teams message (its superseded seeded texts
    soft-deleted first); no mail, automatic reply or calendar write then happens."""
    if only is not None:
        if only not in {f"chat:{m.key}" for m in c.chats}:
            raise ValueError(f"--only supports a seeded chat (chat:<key>), not {only!r}")
        return _seed_chats(http, [m for m in c.chats if f"chat:{m.key}" == only])
    report = []
    for e in c.emails:
        found = _find_marked(http, e.mailbox, "messages", e.marker, "id,subject,receivedDateTime,isDraft")
        same = [m for m in found if m.get("receivedDateTime") == _iso(e.received_at)
                and m.get("subject") == e.subject and not m.get("isDraft")]
        if len(found) == 1 and same:
            report.append({"item": f"email:{e.key}", "status": "unchanged", "id": found[0]["id"]})
            continue
        for m in found:
            _delete_message(http, e.mailbox, m["id"])
        made = http("POST", f"{GRAPH}/users/{_q(e.mailbox)}/mailFolders/inbox/messages", e.graph_body(), "app")
        report.append({"item": f"email:{e.key}", "status": "replaced" if found else "created", "id": made["id"],
                       "receivedDateTime": made.get("receivedDateTime")})

    o = c.out_of_office
    current = http("GET", f"{GRAPH}/users/{_q(o.mailbox)}/mailboxSettings", None, "app")["automaticRepliesSetting"]
    if current.get("status") == "alwaysEnabled" and _text(current.get("internalReplyMessage", "")) == _text(o.message):
        report.append({"item": "ooo:martina", "status": "unchanged"})
    else:
        http("PATCH", f"{GRAPH}/users/{_q(o.mailbox)}/mailboxSettings", o.graph_body(), "app")
        report.append({"item": "ooo:martina", "status": "set"})

    m = c.meeting
    start = _iso(m.start_local.replace(tzinfo=_zone(m.tz)))
    found = _find_marked(http, m.mailbox, "events", m.marker, "id,subject,start")
    if len(found) == 1 and _event_start_utc(found[0]) == start and found[0].get("subject") == m.subject:
        report.append({"item": "meeting:porada", "status": "unchanged", "id": found[0]["id"]})
    else:
        for ev in found:
            _delete_event(http, m.mailbox, ev["id"])
        made = http("POST", f"{GRAPH}/users/{_q(m.mailbox)}/events", m.graph_body(), "app")
        report.append({"item": "meeting:porada", "status": "replaced" if found else "created", "id": made["id"]})

    return report + _seed_chats(http, c.chats)


def _seed_chats(http: Transport, chats) -> list[dict]:
    report = []
    for msg in chats:
        item = f"chat:{msg.key}"
        try:
            me = _me(http, msg.sender_upn)
            chat_id = _one_on_one(http, msg.sender_upn, msg.recipient_upn)
            stale = _sender_messages(http, chat_id, msg.sender_upn, me["id"], *msg.superseded) if msg.superseded else []
            _soft_delete(http, msg, chat_id, stale)
            extra = {"superseded": len(stale)} if stale else {}
            if _sender_messages(http, chat_id, msg.sender_upn, me["id"], msg.text):
                report.append({"item": item, "status": "unchanged", "chatId": chat_id, **extra})
                continue
            made = http("POST", f"{GRAPH}/chats/{chat_id}/messages", msg.graph_body(), f"user:{msg.sender_upn}")
            report.append({"item": item, "status": "created", "chatId": chat_id, "id": made.get("id"), **extra})
        except AuthRequired as err:
            report.append({"item": item, "status": "auth-required", "detail": str(err)})
    return report


def _zone(tz: str):
    from zoneinfo import ZoneInfo
    return ZoneInfo(tz)


# -- verify ----------------------------------------------------------------------------

def verify(http: Transport, c: M365Content) -> list[dict]:
    """Read back what Jana (and the senders) actually have; one named fact per story item."""
    out = []

    def fact(name: str, ok: bool, **detail) -> None:
        out.append({"fact": name, "ok": bool(ok), **detail})

    for e in c.emails:
        found = _find_marked(http, e.mailbox, "messages", e.marker,
                             "id,subject,from,receivedDateTime,sentDateTime,isDraft")
        got = found[0] if len(found) == 1 else {}
        sender = ((got.get("from") or {}).get("emailAddress") or {}).get("address", "")
        fact(f"email:{e.key}", got and not got.get("isDraft") and sender.lower() == e.from_address
             and got.get("receivedDateTime") == _iso(e.received_at) and got.get("sentDateTime") == _iso(e.received_at),
             count=len(found), isDraft=got.get("isDraft"), sender=sender, receivedDateTime=got.get("receivedDateTime"),
             sentDateTime=got.get("sentDateTime"), expected=_iso(e.received_at))

    o = c.out_of_office
    s = http("GET", f"{GRAPH}/users/{_q(o.mailbox)}/mailboxSettings", None, "app")["automaticRepliesSetting"]
    fact("ooo:martina", s.get("status") == "alwaysEnabled" and _ooo_is_ours(s, c)
         and _text(o.message) == _text(s.get("internalReplyMessage", "")), status=s.get("status"))

    m = c.meeting
    start = _iso(m.start_local.replace(tzinfo=_zone(m.tz)))
    found = _find_marked(http, m.mailbox, "events", m.marker, "id,subject,start,attendees,organizer,isDraft")
    ev = found[0] if len(found) == 1 else {}
    attendees = {a.lower() for a in _addresses(ev.get("attendees", []))}
    organizer = ((ev.get("organizer") or {}).get("emailAddress") or {}).get("address", "").lower()
    fact("meeting:porada", ev and ev.get("subject") == m.subject and _event_start_utc(ev) == start
         and attendees == set(m.attendee_upns) and organizer == m.mailbox,
         count=len(found), start=ev and _event_start_utc(ev), expected=start, attendees=sorted(attendees),
         organizer=organizer)

    for msg in c.chats:
        try:
            me = _me(http, msg.sender_upn)
            chat_id = _one_on_one(http, msg.sender_upn, msg.recipient_upn)
            live = _sender_messages(http, chat_id, msg.sender_upn, me["id"], msg.text)
            fact(f"chat:{msg.key}", len(live) == 1, count=len(live), sender=msg.sender_upn, chatId=chat_id,
                 createdDateTime=live[0].get("createdDateTime") if live else None)
        except AuthRequired as err:
            fact(f"chat:{msg.key}", False, detail=f"auth-required: {err}")
    return out


# -- reset -----------------------------------------------------------------------------

def reset(http: Transport, c: M365Content) -> list[dict]:
    report = []
    allowed = {a.lower() for a in c.demo_addresses}
    jana = c.meeting.mailbox

    for e in c.emails:
        found = _find_marked(http, e.mailbox, "messages", e.marker, "id")
        for m in found:
            _delete_message(http, e.mailbox, m["id"])
        report.append({"item": f"email:{e.key}", "status": "deleted" if found else "absent", "count": len(found)})

    drafts = _list_all(http, f"{GRAPH}/users/{_q(jana)}/mailFolders/drafts/messages"
                             "?$select=id,subject,isDraft,toRecipients,ccRecipients,bccRecipients&$top=100")
    karel = [d for d in drafts if d.get("isDraft")
             and _demo_only(d.get("toRecipients", []) + d.get("ccRecipients", []) + d.get("bccRecipients", []), allowed)]
    for d in karel:
        _delete_message(http, jana, d["id"])
    report.append({"item": "drafts:demo-recipients", "status": "deleted" if karel else "absent",
                   "count": len(karel), "subjects": [d.get("subject") for d in karel]})

    m = c.meeting
    found = _find_marked(http, m.mailbox, "events", m.marker, "id")
    for ev in found:
        _delete_event(http, m.mailbox, ev["id"])
    report.append({"item": "meeting:porada", "status": "deleted" if found else "absent", "count": len(found)})

    events = _list_all(http, f"{GRAPH}/users/{_q(jana)}/events?$select=id,subject,isDraft,attendees&$top=100")
    invite_drafts = [ev for ev in events if ev.get("isDraft") and _demo_only(ev.get("attendees", []), allowed)]
    for ev in invite_drafts:
        _delete_event(http, jana, ev["id"])
    report.append({"item": "drafts:meeting-invites", "status": "deleted" if invite_drafts else "absent",
                   "count": len(invite_drafts)})

    o = c.out_of_office
    s = http("GET", f"{GRAPH}/users/{_q(o.mailbox)}/mailboxSettings", None, "app")["automaticRepliesSetting"]
    if s.get("status") != "disabled" and _ooo_is_ours(s, c):
        http("PATCH", f"{GRAPH}/users/{_q(o.mailbox)}/mailboxSettings",
             {"automaticRepliesSetting": {"status": "disabled"}}, "app")
        report.append({"item": "ooo:martina", "status": "disabled"})
    else:
        report.append({"item": "ooo:martina", "status": "absent"})

    for msg in c.chats:
        item = f"chat:{msg.key}"
        try:
            me = _me(http, msg.sender_upn)
            chat_id = _one_on_one(http, msg.sender_upn, msg.recipient_upn)
            mine = _sender_messages(http, chat_id, msg.sender_upn, me["id"], msg.text, *msg.superseded)
            _soft_delete(http, msg, chat_id, mine)
            report.append({"item": item, "status": "deleted" if mine else "absent", "count": len(mine)})
        except AuthRequired as err:
            report.append({"item": item, "status": "auth-required", "detail": str(err)})
    return report


# -- delegated auth (ROPC, then device code) --------------------------------------------------

def _jwt_upn(token: str) -> str:
    try:
        payload = token.split(".")[1]
        claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    except (IndexError, ValueError):
        return ""
    return str(claims.get("upn") or claims.get("preferred_username") or "").lower()


def _post_form(url: str, form: Mapping[str, str]) -> tuple[int, dict]:
    req = urllib.request.Request(url, data=urllib.parse.urlencode(form).encode())
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except ValueError:
            return e.code, {}


class DelegatedAuth:
    """Sender tokens for Teams seeding. Order: cached refresh token -> ROPC -> device code.

    Tokens are accepted only if they belong to the expected persona. Refresh tokens are cached in a
    gitignored file so rehearsals and reset don't prompt again.
    """

    def __init__(self, tenant_id: str, client_id: str, passwords: Mapping[str, str],
                 cache: MutableMapping[str, str], *, interactive: bool = True,
                 post: Callable[[str, Mapping[str, str]], tuple[int, dict]] = _post_form,
                 notify: Callable[[str], None] = lambda s: print(s, file=sys.stderr, flush=True),
                 sleep: Callable[[float], None] = time.sleep, clock: Callable[[], float] = time.monotonic):
        self.base = f"https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0"
        self.client_id, self.passwords, self.cache = client_id, passwords, cache
        self.interactive, self.post, self.notify, self.sleep, self.clock = interactive, post, notify, sleep, clock
        self.attempts: list[str] = []

    @staticmethod
    def _key(upn: str, kind: str) -> str:
        return f"MIQ_{upn.split('.')[0].upper()}_{kind}"

    def _accept(self, upn: str, body: dict, via: str) -> str:
        token = body["access_token"]
        got = _jwt_upn(token)
        if got != upn.lower():
            raise ScopeViolation(f"{via} sign-in returned a token for {got or 'unknown'}, expected {upn}")
        if body.get("refresh_token"):
            self.cache[self._key(upn, "SEED_REFRESH_TOKEN")] = body["refresh_token"]
        self.attempts.append(f"{upn}:{via}:ok")
        return token

    def token(self, upn: str) -> str:
        upn = upn.lower()
        token_url = f"{self.base}/token"
        refresh = self.cache.get(self._key(upn, "SEED_REFRESH_TOKEN"))
        if refresh:
            status, body = self.post(token_url, {"client_id": self.client_id, "grant_type": "refresh_token",
                                                 "refresh_token": refresh, "scope": CHAT_SCOPES})
            if status == 200:
                return self._accept(upn, body, "refresh")
            self.cache.pop(self._key(upn, "SEED_REFRESH_TOKEN"), None)
            self.attempts.append(f"{upn}:refresh:{body.get('error')}")
        password = self.passwords.get(self._key(upn, "PASSWORD"))
        ropc_error = "no password in .env.users"
        if password:
            status, body = self.post(token_url, {"client_id": self.client_id, "grant_type": "password",
                                                 "username": upn, "password": password, "scope": CHAT_SCOPES})
            if status == 200:
                return self._accept(upn, body, "ropc")
            codes = body.get("error_codes") or []
            ropc_error = f"{body.get('error')} AADSTS{codes[0] if codes else '?'}"
            self.attempts.append(f"{upn}:ropc:{ropc_error}")
        return self._device_code(upn, ropc_error)

    def _device_code(self, upn: str, why: str) -> str:
        how = (f"ROPC for {upn} is blocked ({why}). Device-code sign-in is required: run "
               f"`python3 -m miq_demo.workiq_seed auth {upn.split('.')[0]}` in a terminal, open the URL it prints, "
               f"enter the code and sign in as {upn} (password in .env.users; complete MFA registration if asked).")
        if not self.interactive:
            raise AuthRequired(how)
        status, dc = self.post(f"{self.base}/devicecode", {"client_id": self.client_id, "scope": CHAT_SCOPES})
        if status != 200:
            raise AuthRequired(f"{how} Device-code request failed: {dc.get('error')}")
        self.notify(f"[{upn}] ROPC blocked ({why}). Sign in AS {upn}: {dc['message']}")
        deadline = self.clock() + int(dc.get("expires_in", 900))
        interval = int(dc.get("interval", 5))
        while self.clock() < deadline:
            self.sleep(interval)
            status, body = self.post(f"{self.base}/token", {
                "client_id": self.client_id, "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
                "device_code": dc["device_code"]})
            if status == 200:
                return self._accept(upn, body, "device-code")
            err = body.get("error")
            if err == "slow_down":
                interval += 5
            elif err != "authorization_pending":
                raise AuthRequired(f"{how} Device-code sign-in failed: {err}")
        raise AuthRequired(f"{how} The device code expired before sign-in completed.")


class SeedTransport(LiveTransport):
    """LiveTransport plus ``user:<upn>`` token kinds backed by :class:`DelegatedAuth`."""

    def __init__(self, tenant_id: str, config_dir: str, app_credentials, delegated: DelegatedAuth):
        super().__init__(tenant_id, config_dir, app_credentials)
        self.delegated = delegated
        self.failed: dict[str, AuthRequired] = {}

    def token(self, kind: str) -> str:
        if not kind.startswith("user:"):
            return super().token(kind)
        cached = self.tokens.get(kind)
        if cached and cached[1] > time.monotonic():
            return cached[0]
        if kind in self.failed:  # don't prompt twice for the same persona in one run
            raise self.failed[kind]
        try:
            value = self.delegated.token(kind[5:])
        except AuthRequired as e:
            self.failed[kind] = e
            raise
        self.tokens[kind] = (value, time.monotonic() + 40 * 60)
        return value


# -- CLI ---------------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    from miq_demo.config import (TENANT_DOMAIN, TENANT_ID, ConfigError, current_account, load_environment,
                                 load_settings, verify_target)
    from miq_demo.scenario import load_scenario
    from miq_demo.validate import validate

    p = argparse.ArgumentParser(prog="miq_demo.workiq_seed", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=("seed", "verify", "reset", "auth"))
    p.add_argument("personas", nargs="*", help="auth only: lukas, martina (default both)")
    p.add_argument("--date", help="DEMO_DATE (default: $DEMO_DATE or the scenario default)")
    p.add_argument("--root", type=Path, default=Path.cwd(), help="checkout holding the azd env and .env.* files")
    p.add_argument("--only", help="seed only: one Teams message, e.g. chat:martina (no mail/calendar writes)")
    p.add_argument("--non-interactive", action="store_true",
                   help="never wait for device-code sign-in; report what the operator must do instead")
    args = p.parse_args(argv)
    if args.only is not None:
        if args.command != "seed":
            p.error(f"--only applies to seed only, not {args.command}")
        keys = {f"chat:{m.key}" for m in generate_m365(load_scenario(), TENANT_DOMAIN).chats}
        if args.only not in keys:
            p.error(f"--only must name a seeded chat ({', '.join(sorted(keys))}), not {args.only!r}")
    root = args.root.resolve()
    try:
        env = load_environment(root)
        settings = load_settings(env)
        for k in ("MIQ_SEEDER_APP_ID",):
            if not env.get(k):
                raise ConfigError(f"{k} missing from the azd env: run `python3 -m miq_demo.identities` first")
        account = current_account(settings.azure_config_dir)
        verify_target(account)
    except (ConfigError, subprocess.CalledProcessError) as e:
        print(f"workiq_seed refused: {e}", file=sys.stderr)
        return 2
    demo_date = args.date or env.get("DEMO_DATE")
    scenario = load_scenario(date.fromisoformat(demo_date) if demo_date else None)
    failures = validate(scenario)
    if failures:
        print("\n".join(map(str, failures)), file=sys.stderr)
        print("workiq_seed refused: scenario facts are broken", file=sys.stderr)
        return 2
    content = generate_m365(scenario, TENANT_DOMAIN)
    users, apps = SecretFile(root / ".env.users"), SecretFile(root / ".env.apps")
    tokens = SecretFile(root / ".env.seed-tokens")
    auth = DelegatedAuth(TENANT_ID, env["MIQ_SEEDER_APP_ID"], users, tokens,
                         interactive=args.command == "auth" or not args.non_interactive)
    live = SeedTransport(TENANT_ID, settings.azure_config_dir,
                         lambda: (env["MIQ_SEEDER_APP_ID"], apps["MIQ_SEEDER_CLIENT_SECRET"]), auth)
    http = scoped(live, content)
    out: dict = {"demoDate": scenario.demo_date.isoformat(), "command": args.command}
    code = 0
    try:
        # every write uses the seeder app or a sender's own token, so the tenant is checked with the app token
        org = http("GET", f"{GRAPH}/organization?$select=id", None, "app")["value"]
        if [o["id"].lower() for o in org] != [TENANT_ID.lower()]:
            raise ScopeViolation(f"seeder app token is not for the demo tenant {TENANT_ID}")
        out["operator"] = account["user"]["name"]
        if args.command == "auth":
            wanted = args.personas or ["lukas", "martina"]
            out["auth"] = []
            for key in wanted:
                upn = content.upns[key]
                live.token(f"user:{upn}")
                out["auth"].append({"persona": upn, "me": _me(http, upn)["userPrincipalName"]})
        elif args.command == "seed":
            out["seed"] = seed(http, content, only=args.only)
            out["verify"] = verify(http, content)
        elif args.command == "verify":
            out["verify"] = verify(http, content)
        else:
            out["reset"] = reset(http, content)
        if any(not f["ok"] for f in out.get("verify", [])) or any(
                r.get("status") == "auth-required" for r in out.get("seed", []) + out.get("reset", [])):
            code = 3
    except (ApiError, AuthRequired, ScopeViolation, subprocess.CalledProcessError) as e:
        print(f"workiq_seed {args.command} failed: {e}", file=sys.stderr)
        code = 1
    finally:
        tokens.save()
        out["delegatedAuth"] = auth.attempts
    print(json.dumps(out, ensure_ascii=False, indent=2))
    for r in out.get("seed", []) + out.get("reset", []):
        if r.get("status") == "auth-required":
            print(f"ACTION NEEDED: {r['detail']}", file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
