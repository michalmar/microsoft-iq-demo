"""Generator for Work IQ seed content (#12): scenario model -> M365 content descriptors.

Pure and deterministic: no I/O. Every timestamp is derived from ``DEMO_DATE`` in the scenario
timezone, so re-seeding with another date shifts all of them. ``m365_checks`` contributes the
named M365 story facts to the validator.
"""
from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from typing import Any, Callable
from zoneinfo import ZoneInfo

from miq_demo.identities import PERSONAS
from miq_demo.scenario import Scenario

MARKER_PREFIX = "miq-demo-seed:"
# Named MAPI property carrying the marker on every seeded mail and event.
MARKER_PROPERTY_SET = "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, "https://github.com/michalmar/microsoft-iq-demo/seed")) + "}"
MARKER_PROPERTY = f"String {MARKER_PROPERTY_SET} Name MiqDemoSeed"
FICTIONAL_DOMAIN_SUFFIX = ".example"  # RFC 2606: reserved, never delivered


def _iso_z(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _cz_date(d: date) -> str:
    return f"{d.day}. {d.month}. {d.year}"


def _marker_props(marker: str) -> list[dict]:
    return [{"id": MARKER_PROPERTY, "value": marker}]


@dataclass(frozen=True)
class Email:
    key: str
    mailbox: str
    from_name: str
    from_address: str
    subject: str
    body: str
    received_at: datetime  # UTC

    @property
    def marker(self) -> str:
        return f"{MARKER_PREFIX}email:{self.key}"

    def graph_body(self) -> dict:
        sender = {"emailAddress": {"name": self.from_name, "address": self.from_address}}
        stamp = _iso_z(self.received_at)
        return {
            "subject": self.subject,
            "body": {"contentType": "text", "content": self.body},
            "from": sender,
            "sender": sender,
            "toRecipients": [{"emailAddress": {"address": self.mailbox}}],
            "isRead": False,
            "singleValueExtendedProperties": [
                {"id": "Integer 0x0E07", "value": "1"},       # PR_MESSAGE_FLAGS: received, not draft
                {"id": "SystemTime 0x0E06", "value": stamp},  # PR_MESSAGE_DELIVERY_TIME
                {"id": "SystemTime 0x0039", "value": stamp},  # PR_CLIENT_SUBMIT_TIME
                *_marker_props(self.marker),
            ],
        }


@dataclass(frozen=True)
class ChatMessage:
    key: str
    sender_upn: str
    recipient_upn: str
    text: str
    superseded: tuple[str, ...] = ()

    def graph_body(self) -> dict:
        return {"body": {"contentType": "text", "content": self.text}}


@dataclass(frozen=True)
class OutOfOffice:
    mailbox: str
    message: str
    deputy_upn: str

    def graph_body(self) -> dict:
        return {"automaticRepliesSetting": {
            "status": "alwaysEnabled",
            "externalAudience": "none",
            "internalReplyMessage": self.message,
            "externalReplyMessage": self.message,
        }}


@dataclass(frozen=True)
class Meeting:
    mailbox: str
    subject: str
    body: str
    location: str
    start_local: datetime
    end_local: datetime
    tz: str
    attendee_upns: tuple[str, ...]

    marker = f"{MARKER_PREFIX}event:porada"

    def graph_body(self) -> dict:
        fmt = "%Y-%m-%dT%H:%M:%S"
        return {
            "subject": self.subject,
            "body": {"contentType": "text", "content": self.body},
            "start": {"dateTime": self.start_local.strftime(fmt), "timeZone": self.tz},
            "end": {"dateTime": self.end_local.strftime(fmt), "timeZone": self.tz},
            "location": {"displayName": self.location},
            "attendees": [{"emailAddress": {"address": a}, "type": "required"} for a in self.attendee_upns],
            "allowNewTimeProposals": False,
            "singleValueExtendedProperties": _marker_props(self.marker),
        }


@dataclass(frozen=True)
class M365Content:
    emails: tuple[Email, ...]
    chats: tuple[ChatMessage, ...]
    out_of_office: OutOfOffice
    meeting: Meeting
    upns: dict[str, str]
    names: dict[str, str]
    marker_property: str = MARKER_PROPERTY

    def email(self, key: str) -> Email:
        return next(e for e in self.emails if e.key == key)

    def chat(self, key: str) -> ChatMessage:
        return next(c for c in self.chats if c.key == key)

    @property
    def markers(self) -> tuple[str, ...]:
        return tuple(e.marker for e in self.emails) + (self.meeting.marker,)

    @property
    def internal_addresses(self) -> set[str]:
        """Every tenant address the seed content touches (mailboxes, chat members, attendees)."""
        out = {e.mailbox for e in self.emails} | {self.out_of_office.mailbox, self.out_of_office.deputy_upn,
                                                  self.meeting.mailbox, *self.meeting.attendee_upns}
        for c in self.chats:
            out |= {c.sender_upn, c.recipient_upn}
        return out

    @property
    def external_addresses(self) -> set[str]:
        return {e.from_address for e in self.emails}

    @property
    def demo_addresses(self) -> set[str]:
        return self.internal_addresses | self.external_addresses | set(self.upns.values())


def _personas(domain: str) -> tuple[dict[str, str], dict[str, str]]:
    upns, names = {}, {}
    for p in PERSONAS:
        key = p.alias.split(".")[0]
        upns[key] = f"{p.alias}@{domain}".lower()
        names[key] = f"{p.given_name} {p.surname}"
    return upns, names


def generate_m365(s: Scenario, domain: str) -> M365Content:
    w = s.data["workiq"]
    tz = s.data["meta"]["timezone"]
    zone = ZoneInfo(tz)
    upns, names = _personas(domain)
    deputy = w["deputy"]
    limit = Decimal(s.data["directive"]["cfo_approval_above_czk"]) / Decimal(1_000_000)
    fields = {
        "jana_name": names["jana"],
        "order_4711_due": _cz_date(s.order("4711").due_date),
        "deputy_name": names[deputy],
        "deputy_upn": upns[deputy],
        "leave_until": _cz_date(s.demo_date + timedelta(days=w["out_of_office"]["leave_until_day_offset"])),
        "cfo_limit_mil": f"{limit.normalize():f}".replace(".", ","),
    }

    def local(day_offset: int, hhmm: str) -> datetime:
        return datetime.combine(s.demo_date + timedelta(days=day_offset), time.fromisoformat(hhmm))

    def utc(local_dt: datetime) -> datetime:
        return local_dt.replace(tzinfo=zone).astimezone(timezone.utc)

    times = {"northwind": utc(s.notice_sent_at)}
    emails = []
    for key, e in w["emails"].items():
        received = times.get(key) or utc(local(e["day_offset"], e["time"]))
        emails.append(Email(key, upns["jana"], e["from_name"], e["from_address"], e["subject"],
                            e["body"].format(**fields), received))
    chats = tuple(ChatMessage(key, upns[c["sender"]], upns["jana"], c["text"].format(**fields),
                              tuple(t.format(**fields) for t in c.get("superseded", ())))
                  for key, c in w["chats"].items())
    o = w["out_of_office"]
    ooo = OutOfOffice(upns[o["user"]], o["message"].format(**fields), upns[deputy])
    m = w["meeting"]
    start = s.meeting_at
    meeting = Meeting(upns[m["organizer"]], m["subject"], m["body"].format(**fields), m["location"], start,
                      start + timedelta(minutes=m["duration_minutes"]), tz,
                      tuple(upns[a] for a in m["attendees"]))
    return M365Content(tuple(emails), chats, ooo, meeting, upns, names)


# -- validator facts -------------------------------------------------------------

_SIX_THOUSAND = re.compile(r"(?<![\d])6[ \u00a0]?000 ks")


def m365_checks(s: Scenario, domain: str = "MngEnvMCAP372348.onmicrosoft.com"
                ) -> list[tuple[str, Callable[[], tuple[Any, Any]]]]:
    """Named M365 story facts. Expected values are literals from the talk script."""
    try:
        c = generate_m365(s, domain)
    except Exception as e:  # a missing/garbled seed field is itself a broken fact
        err = f"{type(e).__name__}: {e}"
        return [("m365-content-generates", lambda: ("generated", err))]
    d = s.demo_date
    zone = ZoneInfo(s.data["meta"]["timezone"])

    def at(offset: int, hh: int, mm: int) -> datetime:
        return datetime.combine(d + timedelta(days=offset), time(hh, mm), zone).astimezone(timezone.utc)

    def has(text: str, *needles: str) -> bool:
        return all(n in text for n in needles)

    lukas, martina, ooo, meeting = c.chat("lukas"), c.chat("martina"), c.out_of_office, c.meeting
    klaus, nw = c.email("klaus"), c.email("northwind")
    limit_mil = f"{Decimal(s.data['directive']['cfo_approval_above_czk']) / 1_000_000:f}".rstrip("0").rstrip(".")
    return [
        ("m365-northwind-notice-received-d-1-22:14", lambda: (at(-1, 22, 14), nw.received_at)),
        ("m365-northwind-notice-delay-3-weeks",
         lambda: (True, has(nw.body, "K-200", "3 týdny") and s.data["product"]["delay_days"] == 21)),
        ("m365-klaus-december-critical",
         lambda: (True, has(klaus.body, "prosinec je kritický", s.data["workiq"]["customer_quote"]))),
        ("m365-klaus-cites-order-4711-due-date",
         lambda: (True, has(klaus.body, "#4711", _cz_date(s.order("4711").due_date)))),
        ("m365-klaus-received-before-notice", lambda: (True, klaus.received_at < nw.received_at)),
        ("m365-lukas-tailwind-6000-december",
         lambda: (True, "Tailwind" in lukas.text and "prosinci" in lukas.text
                  and bool(_SIX_THOUSAND.search(lukas.text))
                  and s.data["workiq"]["tailwind_december_capacity_units"] == 6000)),
        ("m365-chats-to-jana-from-lukas-and-martina",
         lambda: ({(c.upns["lukas"], c.upns["jana"]), (c.upns["martina"], c.upns["jana"])},
                  {(m.sender_upn, m.recipient_upn) for m in c.chats})),
        ("m365-martina-chat-cfo-limit",
         lambda: (True, has(martina.text, f"{limit_mil} mil. Kč", c.names["pavel"], "dovolen")
                  and limit_mil == "2")),
        # Teams messages carry their real posting time, so relative wording would not cover the demo date
        ("m365-martina-chat-leave-covers-demo-date",
         lambda: (True, has(martina.text, "dovolen", f"do {_cz_date(d + timedelta(days=8))}"))),
        ("m365-martina-deputy-pavel",
         lambda: ((c.upns["martina"], True), (ooo.mailbox, has(ooo.message, c.names["pavel"], c.upns["pavel"])))),
        ("m365-martina-on-leave-on-demo-date",
         lambda: (True, _cz_date(d + timedelta(days=8)) in ooo.message)),
        ("m365-meeting-porada-today-14:00",
         lambda: (("Porada vedení", datetime.combine(d, time(14, 0)), c.upns["jana"]),
                  (meeting.subject, meeting.start_local, meeting.mailbox))),
        ("m365-meeting-attendees-pavel-lukas",
         lambda: ({c.upns["pavel"], c.upns["lukas"]}, set(meeting.attendee_upns))),
        ("m365-external-senders-fictional",
         lambda: (True, all(a.endswith(FICTIONAL_DOMAIN_SUFFIX) for a in c.external_addresses))),
        ("m365-internal-recipients-demo-personas-only",
         lambda: (True, c.internal_addresses <= set(c.upns.values()))),
    ]
