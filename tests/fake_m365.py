"""In-memory fake of the Graph mail/calendar/Teams boundary used by the Work IQ seed stage.

Behaves like Graph where the stage depends on it: MAPI 0x0E06/0x0E07 decide received vs draft,
messages are found by marker filter, 1:1 chats are unique per member pair, chat messages carry
the sender of the token that posted them, and soft-deleted messages keep ``deletedDateTime``.
"""
from __future__ import annotations

import itertools
import re
import urllib.parse

from miq_demo.identities import ApiError
from miq_demo.m365_content import MARKER_PROPERTY
from miq_demo.workiq_seed import AuthRequired

GRAPH = "https://graph.microsoft.com/v1.0"


class FakeM365:
    def __init__(self, upns, *, chat_tokens=True):
        self.ids = (f"id-{n}" for n in itertools.count(1))
        self.upns = {u.lower() for u in upns}
        self.messages: dict[str, dict] = {}   # id -> message (with "mailbox", "folder")
        self.events: dict[str, dict] = {}
        self.settings = {u: {"automaticRepliesSetting": {"status": "disabled", "internalReplyMessage": ""}}
                         for u in self.upns}
        self.chats: dict[str, dict] = {}
        self.calls: list[tuple[str, str, str]] = []
        self.chat_tokens = chat_tokens

    # -- helpers for tests ------------------------------------------------
    def inbox(self, upn):
        return [m for m in self.messages.values() if m["mailbox"] == upn]

    def add_draft(self, upn, to, subject="Návrh"):
        mid = next(self.ids)
        self.messages[mid] = {"id": mid, "mailbox": upn, "folder": "drafts", "isDraft": True, "subject": subject,
                              "toRecipients": [{"emailAddress": {"address": a}} for a in to],
                              "ccRecipients": [], "bccRecipients": [], "props": {}}
        return mid

    def add_event(self, upn, subject, attendees, is_draft=False):
        eid = next(self.ids)
        self.events[eid] = {"id": eid, "mailbox": upn, "subject": subject, "isDraft": is_draft,
                            "attendees": [{"emailAddress": {"address": a}} for a in attendees], "props": {},
                            "start": {"dateTime": "2026-11-26T09:00:00.0000000", "timeZone": "UTC"}}
        return eid

    def chat_between(self, a, b):
        return next((c for c in self.chats.values() if c["members"] == {a, b}), None)

    def live_chat_messages(self, a, b):
        c = self.chat_between(a, b)
        return [] if c is None else [m for m in c["messages"] if m["deletedDateTime"] is None]

    # -- the HTTP boundary ---------------------------------------------------
    def __call__(self, method, url, body=None, token="graph"):
        assert url.startswith(GRAPH + "/"), url
        path, _, query = urllib.parse.unquote(url[len(GRAPH):]).partition("?")
        self.calls.append((method, path, token))
        if token.startswith("user:") and not self.chat_tokens:
            raise AuthRequired(token)
        for pattern, handler in self.routes:
            m = re.fullmatch(pattern, path)
            if m and handler.__name__.startswith(method.lower() + "_"):
                return handler(self, body, token, query, *m.groups())
        raise AssertionError(f"unrouted {method} {path}")

    def _mailbox(self, upn):
        upn = upn.lower()
        if upn not in self.upns:
            raise ApiError(404, "ErrorInvalidUser", upn)
        return upn

    @staticmethod
    def _marker_from(query):
        m = re.search(r"ep/value eq '([^']+)'", query)
        assert m and MARKER_PROPERTY in query, query
        return m.group(1)

    # mail
    def get_messages(self, body, token, query, upn):
        assert token == "app"
        marker = self._marker_from(query)
        return {"value": [self._public(m) for m in self.messages.values()
                          if m["mailbox"] == self._mailbox(upn) and m["props"].get(MARKER_PROPERTY) == marker]}

    def get_drafts(self, body, token, query, upn):
        assert token == "app"
        return {"value": [self._public(m) for m in self.messages.values()
                          if m["mailbox"] == self._mailbox(upn) and m["folder"] == "drafts"]}

    def post_inbox(self, body, token, query, upn):
        assert token == "app"
        props = {p["id"]: p["value"] for p in body.get("singleValueExtendedProperties", [])}
        received = props.get("SystemTime 0x0E06")
        mid = next(self.ids)
        self.messages[mid] = dict(body, id=mid, mailbox=self._mailbox(upn), folder="inbox", props=props,
                                  isDraft=props.get("Integer 0x0E07") != "1", receivedDateTime=received,
                                  sentDateTime=props.get("SystemTime 0x0039"))
        return self._public(self.messages[mid])

    def post_permanent_delete(self, body, token, query, upn, mid):
        assert token == "app"
        if self.messages.get(mid, {}).get("mailbox") != self._mailbox(upn):
            raise ApiError(404, "ErrorItemNotFound", mid)
        del self.messages[mid]
        return {}

    @staticmethod
    def _public(m):
        return {k: v for k, v in m.items() if k not in ("props", "mailbox", "folder")}

    # mailbox settings
    def get_settings(self, body, token, query, upn):
        assert token == "app"
        return self.settings[self._mailbox(upn)]

    def patch_settings(self, body, token, query, upn):
        assert token == "app"
        self.settings[self._mailbox(upn)]["automaticRepliesSetting"].update(body["automaticRepliesSetting"])
        return {}

    # calendar
    def get_events(self, body, token, query, upn):
        assert token == "app"
        upn = self._mailbox(upn)
        evs = [e for e in self.events.values() if e["mailbox"] == upn]
        if "singleValueExtendedProperties" in query:
            marker = self._marker_from(query)
            evs = [e for e in evs if e["props"].get(MARKER_PROPERTY) == marker]
        return {"value": [self._public(e) for e in evs]}

    def post_events(self, body, token, query, upn):
        assert token == "app"
        eid = next(self.ids)
        props = {p["id"]: p["value"] for p in body.get("singleValueExtendedProperties", [])}
        start = body["start"]
        utc = _prague_to_utc(start["dateTime"])
        self.events[eid] = dict(body, id=eid, mailbox=self._mailbox(upn), props=props, isDraft=False,
                                organizer={"emailAddress": {"address": upn}},
                                start={"dateTime": utc + ".0000000", "timeZone": "UTC"})
        return self._public(self.events[eid])

    def delete_event(self, body, token, query, upn, eid):
        assert token == "app"
        if self.events.get(eid, {}).get("mailbox") != self._mailbox(upn):
            raise ApiError(404, "ErrorItemNotFound", eid)
        del self.events[eid]
        return {}

    # Teams (delegated only)
    def post_chats(self, body, token, query):
        assert token.startswith("user:")
        members = {re.search(r"users\('([^']+)'\)", m["user@odata.bind"]).group(1).lower() for m in body["members"]}
        assert body["chatType"] == "oneOnOne" and len(members) == 2
        for upn in members:
            self._mailbox(upn)
        existing = self.chat_between(*members)
        if existing:
            return {"id": existing["id"]}
        cid = f"19:{next(self.ids)}@unq.gbl.spaces"
        self.chats[cid] = {"id": cid, "members": members, "messages": []}
        return {"id": cid}

    def _sender(self, token):
        return token.split(":", 1)[1].lower()

    def get_chat_messages(self, body, token, query, cid):
        assert token.startswith("user:") and self._sender(token) in self.chats[cid]["members"]
        return {"value": list(reversed(self.chats[cid]["messages"]))}

    def post_chat_messages(self, body, token, query, cid):
        sender = self._sender(token)
        assert sender in self.chats[cid]["members"]
        msg = {"id": next(self.ids), "body": body["body"], "deletedDateTime": None,
               "from": {"user": {"userIdentityType": "aadUser", "id": f"oid-{sender}", "displayName": sender}},
               "createdDateTime": "2026-11-10T22:00:00Z", "upn": sender}
        self.chats[cid]["messages"].append(msg)
        return msg

    def post_soft_delete(self, body, token, query, upn, cid, mid):
        sender = self._sender(token)
        assert upn.lower() == sender
        msg = next(m for m in self.chats[cid]["messages"] if m["id"] == mid)
        assert msg["upn"] == sender, "only the sender may delete its own message"
        msg["deletedDateTime"] = "2026-11-10T23:00:00Z"
        return {}

    def get_me(self, body, token, query):
        # the seeder asks only for Chat scopes, so real Graph refuses /me (no User.Read)
        raise ApiError(403, "Authorization_RequestDenied", "Insufficient privileges to complete the operation.")

    def get_user(self, body, token, query, upn):
        assert token == "app"
        upn = self._mailbox(upn)
        return {"id": f"oid-{upn}", "userPrincipalName": upn}

    routes = [
        (r"/users/([^/]+)/messages", get_messages),
        (r"/users/([^/]+)/mailFolders/drafts/messages", get_drafts),
        (r"/users/([^/]+)/mailFolders/inbox/messages", post_inbox),
        (r"/users/([^/]+)/messages/([^/]+)/permanentDelete", post_permanent_delete),
        (r"/users/([^/]+)/mailboxSettings", get_settings),
        (r"/users/([^/]+)/mailboxSettings", patch_settings),
        (r"/users/([^/]+)/events", get_events),
        (r"/users/([^/]+)/events", post_events),
        (r"/users/([^/]+)/events/([^/]+)", delete_event),
        (r"/chats", post_chats),
        (r"/chats/([^/]+)/messages", get_chat_messages),
        (r"/chats/([^/]+)/messages", post_chat_messages),
        (r"/users/([^/]+)/chats/([^/]+)/messages/([^/]+)/softDelete", post_soft_delete),
        (r"/me", get_me),
        (r"/users/([^/?]+)", get_user),
    ]


def _prague_to_utc(local: str) -> str:
    from datetime import datetime, timezone
    from zoneinfo import ZoneInfo
    dt = datetime.fromisoformat(local[:19]).replace(tzinfo=ZoneInfo("Europe/Prague"))
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
