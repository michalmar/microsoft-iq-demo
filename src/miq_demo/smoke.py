"""Smoke test: canonical question -> karel-vN via the Foundry Responses API.

Per version it checks the expected story facts (derived from the scenario model, cumulative
from v1) and that the response contains only that version's allowed tool calls. It can run
as any demo user by pointing at that user's az CLI profile (``--azure-config-dir``) and
pinning the identity (``--as-user``).
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
import time
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from urllib.parse import parse_qsl, unquote, urlencode, urlsplit, urlunsplit
from zoneinfo import ZoneInfo
from pathlib import Path
from typing import Any

from miq_demo.agent_definition import AGENT_VERSIONS, VERSION_TOOLS, agent_name
from miq_demo.config import ConfigError, current_account, load_environment, load_settings, verify_target
from miq_demo.connections import KB_TOOL, WORKIQ_SERVER_LABEL, WORKIQ_TOOLS
from miq_demo.fabric_data import TABLES as FABRIC_TABLES
from miq_demo.foundry import (FoundryClient, FoundryError, PollTimeout, az_cli_token, urllib_sse_transport,
                              urllib_transport, wait_for_response)
from miq_demo.scenario import PurchaseOption, Scenario, load_scenario

NON_TOOL_ITEMS = {"message", "reasoning"}
CALL_ITEMS = {"mcp_call", "function_call", "web_search_call", "file_search_call"}
_SPACES = re.compile(r"[\u00a0\u202f\u2009]")
_CZECH_CHARS = set("ěščřžýáíéůúťďňóĚŠČŘŽÝÁÍÉŮÚŤĎŇÓ")
_CZECH_WORDS = {"a", "je", "se", "na", "pro", "že", "v", "ve", "do", "k", "s", "od", "aby", "nebo", "ale", "jak",
                "co", "kdo", "bude", "jsou", "které", "který", "to", "při", "po", "z", "o", "u", "také"}

_DATA_FILE = re.compile(r"[\w.-]+\.(?:csv|json|parquet|xlsx?)\b", re.IGNORECASE)
_URL = re.compile(r"https?://[^\s)\]>\"'`]+")
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+|\n+")
# Clause boundaries: a disowning cue only covers the file named in its own clause ("x.csv neexistuje"),
# never one cited after a separator ("Neexistuje riziko; zdroj: x.csv").
_CLAUSE_END = re.compile(r"[;:,()\[\]|—–]|\s-\s")
# A disowning cue ("does not exist / not used / not cited / not a source") only disowns a file it governs:
# right after the file ("x.csv neexistuje") or right before it with at most filler words ("nepoužívám soubor
# x.csv"). A cue about something else ("Neexistuje riziko při použití x.csv") or a citing preposition
# ("Podle x.csv neexistuje riziko") does not.
_CUE = r"(?:neexist|nepoužív|nepouži|necitu|nevycház|(?:není|nejsou)\s+(?:to\s+)?zdroj|nejde\s+o\s+zdroj)\w*"
_DISOWN_AFTER = re.compile(rf"^\s*{_CUE}", re.IGNORECASE)
_DISOWN_BEFORE = re.compile(rf"(?<!\w){_CUE}\s+(?:(?:z|ze|žádn\w*|soubor\w*|jako|zdroj\w*)\s+){{0,3}}$",
                            re.IGNORECASE)
_CITING_BEFORE = re.compile(r"(?<!\w)(?:podle|dle|z|ze|viz|zdroj\w*)\s+(?:soubor\w*\s+)?$", re.IGNORECASE)


def _disowned(clause: str, start: int, end: int) -> bool:
    before, after = clause[:start], clause[end:]
    if _DISOWN_BEFORE.search(before):
        return True
    return bool(_DISOWN_AFTER.search(after)) and not _CITING_BEFORE.search(before)


# Fields of a tool item that the *tool* produced; ``arguments``/``name`` are model-authored intent.
RETURNED_FIELDS = ("output", "results")

Matcher = Callable[[str], bool]


def invented_data_files(text: str, tool_text: str = "") -> list[str]:
    """Data-file names cited as sources that are not real Fabric tables (e.g. a data agent's working file).

    Not a citation: a URL a tool actually returned (``tool_text``, see ``tool_output_text``), or a file a
    disowning cue governs (e.g. "Soubor x.csv neexistuje a nepoužívám jej jako zdroj."). A URL no tool returned is
    still checked.
    """
    found: set[str] = set()
    for sentence in _SENTENCE_END.split(text):
        for url in _URL.findall(sentence):
            if tool_text and url.rstrip(".,;:") in tool_text:
                sentence = sentence.replace(url, " ")
        for clause in _CLAUSE_END.split(sentence):
            found.update(m.group() for m in _DATA_FILE.finditer(clause)
                         if m.group().rsplit(".", 1)[0].lower() not in FABRIC_TABLES
                         and not _disowned(clause, m.start(), m.end()))
    return sorted(found)


def _returned(item: dict[str, Any]) -> str:
    # A web search's ``results`` (``web_search_call.results``) are search snippets, kept by ``web_search_results``
    # as captured evidence only; they are not page content and never count as provenance here.
    fields = [item.get(f) for f in RETURNED_FIELDS if not (f == "results" and item.get("type") == "web_search_call")]
    # A web search's returned URLs (``include: web_search_call.action.sources``); ``action.query`` is the model's.
    fields.append((item.get("action") or {}).get("sources") or None)
    return "\n".join(v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
                     for v in fields if v not in (None, ""))


def tool_output_text(response: dict[str, Any], label: str | None = None) -> str:
    """What the tools returned (provenance evidence); never the model's message or its call arguments.

    ``label`` restricts it to one tool (``server_label`` or name), e.g. ``foundry_iq``.
    """
    return "\n".join(_returned(i) for i in response.get("output") or []
                     if i.get("type") not in NON_TOOL_ITEMS
                     and (label is None or label in (i.get("server_label"), i.get("name"))))


KNOWLEDGE_TOOL = "foundry_iq"
_KNOWLEDGE_SEGMENT = re.compile(r"📚([^📚📊\n]*)")
_DOC_FILE = re.compile(r"[\w.-]+\.(?:docx|pdf)\b", re.IGNORECASE)
# Document numbers such as RS-FAB-2024/017 or SM-NAK-07 (two+ capital letters, hyphenated parts).
_DOC_NUMBER = re.compile(r"\b[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ]{2,}(?:-[A-Z0-9]+)+(?:/\d+)?\b")
# "[SM-NAK-07]": a bracketed document number is cited as a document (and must have been returned).
_BRACKETED = re.compile(r"\s?\[")


# Outside 📚 segments a document number is a citation only when introduced as a document; bare data codes such
# as component CM-100 or event UD-001 (Fabric values) are not documents.
_DOC_CONTEXT = re.compile(r"(?<!\w)(?:smlouv\w*|směrnic\w*|dodat\w*|registr\w*|dokument\w*|zdroj\w*|viz|"
                          r"č\.)[^.;\n]{0,40}$", re.IGNORECASE)


def _annotations(response: dict[str, Any]) -> list[dict]:
    return [a for i in response.get("output") or [] if i.get("type") == "message"
            for c in i.get("content") or [] for a in c.get("annotations") or []]


def knowledge_citations(text: str, response: dict[str, Any]) -> tuple[list[str], list[str], list[str]]:
    """(supported, unsupported_knowledge, unsupported_other) document identifiers cited anywhere in the answer.

    An identifier is a document file name or document number. Inside a 📚 knowledge citation it must be one the
    knowledge tool *returned* (its output, not the model's query); anywhere else it must be one some tool
    returned (a document number there only when introduced as a document, see ``_DOC_CONTEXT``). ``supported`` lists those the knowledge tool returned, plus message annotations whose url/title it
    returned.
    """
    returned = tool_output_text(response, KNOWLEDGE_TOOL)
    any_returned = tool_output_text(response)
    segments = [m.span(1) for m in _KNOWLEDGE_SEGMENT.finditer(text)]
    supported, unsupported, other = [], [], []
    for m in sorted([*_DOC_FILE.finditer(text), *_DOC_NUMBER.finditer(text)], key=lambda m: m.start()):
        ident = m.group()
        key = ident.rsplit(".", 1)[0] if _DOC_FILE.fullmatch(ident) else ident
        in_kb = bool(returned) and key in returned
        if in_kb:
            supported.append(ident)
        elif any(s <= m.start() < e for s, e in segments):
            unsupported.append(ident)
        elif (_DOC_NUMBER.fullmatch(ident) and not _DOC_CONTEXT.search(text[max(0, m.start() - 60):m.start()])
              and not _BRACKETED.match(text, max(0, m.start() - 2))):
            continue
        elif not (any_returned and key in any_returned):
            other.append(ident)
    for a in _annotations(response):
        ref = str(a.get("url") or a.get("title") or a.get("filename") or "")
        if ref and returned and ref in returned:
            supported.append(ref)
    return sorted(set(supported)), sorted(set(unsupported)), sorted(set(other))


def canonical_question(scenario: Scenario) -> str:
    return scenario.data["meta"]["question"]


def run_context(scenario: Scenario, now: datetime) -> str:
    """Opt-in trusted runner context: the real send time and the seeded story date, labelled apart.

    It carries only the runner clock (UTC and the scenario's company time zone) and ``DEMO_DATE``; no story fact.
    """
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("run context needs an aware time")
    utc = now.astimezone(timezone.utc)
    zone = scenario.data["meta"]["timezone"]
    local = utc.astimezone(ZoneInfo(zone))
    offset = local.strftime("%z")
    return ("Kontext běhu (dodal spouštěč při odeslání tohoto požadavku; nejde o výstup žádného nástroje):\n"
            f"- Skutečný čas odeslání požadavku: {utc.strftime('%Y-%m-%dT%H:%M:%SZ')} (UTC); v časovém pásmu "
            f"{zone} {local.strftime('%Y-%m-%d %H:%M:%S')} (UTC{offset[:3]}:{offset[3:]}). Ke skutečnému dni se "
            "vztahují aktuální veřejné webové údaje.\n"
            f"- Datum firemního scénáře (seedovaná firemní data, e-maily a kalendář): "
            f"{scenario.demo_date.isoformat()}. Je to datum příběhu, ne skutečné dnešní datum.")


def _czk_decimal(value: Decimal, places: int) -> str:
    return f"{value:.{places}f}".replace(".", ",")


def _literal(token: str) -> Matcher:
    return lambda text: token in text


def _thousands(units: int) -> Matcher:
    s = str(units)
    pattern = re.compile(rf"\b{s[:-3]}[ .]?{s[-3:]}\b") if len(s) > 3 else re.compile(rf"\b{s}\b")
    return lambda text: bool(pattern.search(text))


# Czech number words for small counts ("na pět dní").
_COUNT_WORDS = {1: r"jed(?:en|noho|nu|na|no)", 2: r"dv(?:a|ě|ou|ou)", 3: r"tř(?:i|í|ech)", 4: r"čtyř(?:i|ech)?",
                5: r"pět(?:i)?", 6: r"šest(?:i)?", 7: r"sedm(?:i)?", 8: r"osm(?:i)?", 9: r"devět(?:i)?",
                10: r"deset(?:i)?"}
# "Zásoba nevystačí na 5 dní" denies the cover it names.
_COVER_DENIED = re.compile(r"(?<!\w)(?:nevystač|nepokr|nestač|nevydrž)\w*|(?<!\w)(?:not|won't|doesn't)\s+(?:cover|last)",
                           re.IGNORECASE)


def _days(n: int) -> Matcher:
    count = rf"{n}(?!\d)|{_COUNT_WORDS[n]}(?!\w)" if n in _COUNT_WORDS else rf"{n}(?!\d)"
    pattern = re.compile(rf"(?<![\w,.])(?:{count})\s*(pracovních\s+|kalendářních\s+)?(dn|den)", re.IGNORECASE)

    def matches(text: str) -> bool:
        for sentence in _SENTENCE_END.split(text):
            for clause in re.split(r"[,;]", sentence):
                m = pattern.search(clause)
                if m and not _COVER_DENIED.search(clause[:m.start()]):
                    return True
        return False
    return matches


def _hours(n: int) -> Matcher:
    pattern = re.compile(rf"\b{n}\s*(h\b|hod)", re.IGNORECASE)
    return lambda text: bool(pattern.search(text))


_SCALES = {"mil": Decimal(1_000_000), "milion": Decimal(1_000_000), "tis": Decimal(1000), "tisíc": Decimal(1000)}
_UNIT_KINDS = {"czk": r"Kč|CZK|korun\w*", "eur": r"€|EUR|eur(?:o|a|u|em)?", "ks": r"ks|kus\w*"}
# "0.890 mil." is a decimal: a thousands group never follows a lone zero.
_AMOUNT = re.compile(r"(?<![\d,.])((?!0\D)\d{1,3}(?:[ .\u00a0]\d{3})+(?:,\d+)?|\d+(?:[,.]\d+)?)(?![\d])\s*"
                     r"(?:(mil(?:ion\w*)?|tis(?:íc\w*)?)\.?(?!\w)\s*)?"
                     rf"(?:({'|'.join(_UNIT_KINDS.values())})(?!\w))?", re.IGNORECASE)


def _amount(value: Decimal, unit: str) -> Matcher:
    """``value`` in any notation and scale ("21,62 mil. Kč", "21.62 mil. Kč", "21 620 000 Kč", "9,6 tis. kusů"),
    exact to the precision the text states (half its last digit); a stated other currency or unit ("21,62 mil. EUR")
    is another quantity. An unscaled amount of money must name its currency."""
    own = re.compile(_UNIT_KINDS[unit], re.IGNORECASE)

    def matches(text: str) -> bool:
        for m in _AMOUNT.finditer(text):
            number, scale, stated = m.groups()
            if stated and not own.fullmatch(stated) or not (stated or scale or unit == "ks"):
                continue
            factor = _SCALES["mil" if scale.lower().startswith("mil") else "tis"] if scale else Decimal(1)
            digits = re.search(r"[,.](\d+)$", number) if scale else None
            precision = Decimal(1).scaleb(-len(digits.group(1))) * factor if digits else Decimal(0)
            if abs(_number(number.replace("\u00a0", " ")) * factor - value) * 2 <= precision:
                return True
        return False
    return matches


def _full_czk(value: Decimal) -> Matcher:
    """A whole crown amount written in full with its currency ("21 620 000 Kč", "21.620.000 CZK"), digit-bounded so
    a longer number or a different currency or unit does not count."""
    groups = f"{int(value):,}".split(",")
    sep = "[ .\u00a0\u202f]?"
    pattern = re.compile(rf"(?<!\d)(?<!\d[ .,\u00a0\u202f]){sep.join(groups)}(?:,0+)?(?![\d.,]\d)\s*(?:Kč|CZK)(?!\w)",
                         re.IGNORECASE)
    return lambda text: bool(pattern.search(text))


def _millions_czk(value: Decimal) -> Matcher:
    whole = int(value)
    m = value / Decimal(1_000_000)
    short = f"{m:f}".rstrip("0").rstrip(".").replace(".", ",")
    pattern = re.compile(rf"\b(?:{re.escape(short)}(?:,0+)?\s*(?:mil|milion)|"
                         rf"{str(whole)[:-6]}[ .]?{str(whole)[-6:-3]}[ .]?{str(whole)[-3:]}\b)", re.IGNORECASE)
    return lambda text: bool(pattern.search(text))


_NEGATION = re.compile(r"(?<!\w)(?:ne|není|nejsou|nejde|nebyl\w*|nikoli\w*|not|no)(?!\w)", re.IGNORECASE)
_NEGATED_STATUS = re.compile(r"(?<!\w)ne(?:schválen|kvalifikovan)", re.IGNORECASE)


# Approval is attributed within one clause: commas, semicolons and dashes separate statements about different
# suppliers ("Schválený zdroj je Litware, Tailwind není schválený"). Colons/parentheses stay inside the clause.
_APPROVAL_CLAUSE = re.compile(r"[,;|—–]|\s-\s")
_APPROVAL_STATUS = re.compile(r"(?<!\w)(?:schválen|kvalifikovan|druh\w*\s+zdroj|second.source)\w*", re.IGNORECASE)
# Words allowed between a supplier and another supplier coordinated with it ("Tailwind a Litware jsou schválené").
_LIST_WORD = re.compile(r"(?:a|i|nebo|či|jsou|je|byl\w*|oba|obě|v|registru|dodavatel\w*|druh\w*|zdroj\w*|components|supply|"
                        r"connectors)",
                        re.IGNORECASE)


def _approved_source(name: str, others: tuple[str, ...] = ()) -> Matcher:
    """The supplier is affirmatively named with its approved/qualified second-source status, in the same clause.

    For each clause containing both the name and a status word:
    - name before status ("Tailwind je schválený druhý zdroj", inflected "kvalifikaci Tailwindu jako druhého
      zdroje"): no negation, negated word or negated status from the clause start through the status ("Tailwind není
      schválený", "Tailwind je neschválený …", "Registr nepotvrzuje kvalifikaci Tailwindu jako druhého zdroje");
    - status before name ("Schválený druhý zdroj Tailwind dodá"): no negation anywhere in the clause, which also
      covers the name's own predicate ("Schválený je Litware a Tailwind ne");
    - another supplier between them is accepted only as a coordinated list ("Tailwind a Litware jsou schválené");
      status-first, the list must end the clause ("Schválený je Litware a Tailwind dodá" is about Litware).
    Statements in other clauses, about any supplier, are never attributed to this one.
    """
    name_re = re.compile(rf"(?<!\w){re.escape(name)}(?:u|a|em|ovi|e)?(?!\w)", re.IGNORECASE)
    other_re = re.compile("|".join(rf"(?<!\w){re.escape(o)}(?!\w)" for o in others), re.IGNORECASE) \
        if others else None

    def negated(scope: str) -> bool:
        return bool(_NEGATION.search(scope) or _NEGATED_STATUS.search(scope))

    def coordinated(between: str) -> bool:
        if not (other_re and other_re.search(between)):
            return True
        words = re.findall(r"\w+", other_re.sub(" ", between))
        return all(_LIST_WORD.fullmatch(w) for w in words)

    def matches(text: str) -> bool:
        for sentence in _SENTENCE_END.split(text):
            for clause in _APPROVAL_CLAUSE.split(sentence):
                for n in name_re.finditer(clause):
                    for st in _APPROVAL_STATUS.finditer(clause):
                        if st.start() >= n.end():
                            scope = clause[:st.end()]
                            if (not negated(scope) and not _NEGATED_APPROVAL.search(scope)
                                    and coordinated(clause[n.end():st.start()])):
                                return True
                        elif st.end() <= n.start():
                            between = clause[st.end():n.start()]
                            tail = clause[n.end():]
                            listed = bool(other_re and other_re.search(between))
                            if (not negated(clause) and coordinated(between)
                                    and not (listed and re.search(r"\w", re.sub(r"(?i)components|supply", "", tail)))):
                                return True
        return False
    return matches


def _person(scenario: Scenario, key: str) -> str:
    return next(p["name"] for p in scenario.data["people"] if p["key"] == key)


def version_facts(scenario: Scenario) -> dict[str, list[tuple[str, Matcher]]]:
    """Facts each version must add (v0 adds none). Values come from the scenario model."""
    w = scenario.data["workiq"]
    litware = scenario.supplier("litware").name.split()[0]
    alternatives = [x.name.split()[0] for x in scenario.suppliers if x.role == "alternative"]
    millions = _czk_decimal(scenario.at_risk_total_czk / Decimal(1_000_000), 2)
    penalty_k = _czk_decimal(scenario.penalty_cap_czk / Decimal(1000), 0)
    order = scenario.data["contract"]["penalty_order"]
    second = next(x.name.split()[0] for x in scenario.suppliers if x.approved_second_source)
    cfo_limit = Decimal(scenario.data["directive"]["cfo_approval_above_czk"])
    proof_hours = scenario.data["northwind_contract"]["force_majeure_proof_hours"]
    return {
        "v0": [],
        "v1": [(millions, _amount(scenario.at_risk_total_czk, "czk")), (f"#{order}", _literal(order)),
               (f"stock covers {scenario.stock_cover_days} days", _days(scenario.stock_cover_days)),
               (f"shortage ~{scenario.shortage_units} ks", _amount(Decimal(scenario.shortage_units), "ks")),
               *[(n, _literal(n)) for n in alternatives],
               ("📊 source icon", _literal("📊"))],
        "v2": [(scenario.notice_deadline.strftime("%H:%M"), _literal(scenario.notice_deadline.strftime("%H:%M"))),
               (penalty_k, _amount(scenario.penalty_cap_czk, "czk")),
               (f"{second} approved second source",
                _approved_source(second, tuple(x.name.split()[0] for x in scenario.suppliers
                                               if x.name.split()[0] != second))),
               (f"CFO limit {cfo_limit} Kč", _millions_czk(cfo_limit)),
               (f"force-majeure proof {proof_hours} h", _hours(proof_hours)),
               ("📚 source icon", _literal("📚"))],
        # Rate, conversion, CFO conclusion and route alerts are checked against the live ČNB oracle and the
        # web tool's returned sources (``web_checks``), not against fixed story values.
        "v3": [("🌐 source icon", _literal("🌐"))],
        "v4": [(f"{w['tailwind_december_capacity_units']:,}".replace(",", " "),
                _thousands(w["tailwind_december_capacity_units"])),
               (_person(scenario, w["deputy"]), _literal(_person(scenario, w["deputy"]))),
               (litware, _literal(litware))],
    }


def expected_facts(version: str, scenario: Scenario) -> list[tuple[str, Matcher]]:
    facts = version_facts(scenario)
    cumulative = [f for v in AGENT_VERSIONS[: AGENT_VERSIONS.index(version) + 1] for f in facts[v]]
    return list({label: (label, m) for label, m in cumulative}.values())


def _v0_forbidden(scenario: Scenario) -> list[tuple[str, Matcher]]:
    facts = version_facts(scenario)
    # Only literal story values; generic phrases (stock cover, CFO limit, proof hours) and icons are not leaks.
    literal = [f for v in ("v1", "v2", "v4") for f in facts[v]
               if not f[0].startswith(("stock covers", "📊", "📚", "CFO limit", "force-majeure"))
               and "approved second source" not in f[0]]
    names = [(s.name.split()[0], _literal(s.name.split()[0])) for s in scenario.suppliers if s.role == "alternative"]
    return literal + names


# The user-selected acceptance policy (docs/acceptance.md): integration health and the essential fact, source, math,
# recipient/channel and draft-safety gates block; equivalent Czech wording and formatting never do. A substantive
# text the wording recognizer cannot read is held for review ("needs-review"), never passed or failed by wording.
ACCEPTANCE_POLICY = "hybrid-v1"
# Presentation-only checks: reported, never blocking. Every other category (including an unknown one) blocks.
DIAGNOSTIC = frozenset({"czech-answer"})
NEEDS_REVIEW = "needs-review"


def failure_category(failure: str) -> str:
    return failure.split(":", 1)[0]


@dataclass
class SmokeResult:
    version: str
    answer: str
    tool_calls: list[str]
    failures: list[str] = field(default_factory=list)
    seconds: float | None = None
    timeline: list[dict] = field(default_factory=list)
    response_id: str | None = None
    # Every response of the version (the first plus one per approval continuation) and each denied approval.
    response_ids: list[str] = field(default_factory=list)
    approvals: list[dict] = field(default_factory=list)
    # What each tool returned, kept so a saved result can be re-scored against its real provenance.
    tool_outputs: list[dict] = field(default_factory=list)
    # Message url_citation annotations and the ČNB fixing the web facts were checked against.
    annotations: list[dict] = field(default_factory=list)
    oracle: dict | None = None
    # Background poll GETs that failed with a connection error (each retried or, when exhausted, fatal).
    poll_errors: list[dict] = field(default_factory=list)
    # Background GETs only: each web search's returned results (url, title, snippet); captured, not provenance.
    web_results: list[dict] = field(default_factory=list)
    # Opt-in runner context sent before the question (real send time and scenario date); None when not sent.
    run_context: str | None = None

    @property
    def blocking(self) -> list[str]:
        return [f for f in self.failures if failure_category(f) not in DIAGNOSTIC | {NEEDS_REVIEW}]

    @property
    def needs_review(self) -> list[str]:
        return [f for f in self.failures if failure_category(f) == NEEDS_REVIEW]

    @property
    def diagnostics(self) -> list[str]:
        return [f for f in self.failures if failure_category(f) in DIAGNOSTIC]

    @property
    def verdict(self) -> str:
        return "FAIL" if self.blocking else "NEEDS-REVIEW" if self.needs_review else "PASS"

    @property
    def passed(self) -> bool:
        return self.verdict == "PASS"


_TABLE_RULE = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")
_HEADER_UNITS = {"€": re.compile(r"€|(?<!\w)EUR(?!\w)", re.IGNORECASE),
                 "Kč": re.compile(r"(?<!\w)(?:Kč|CZK|korun\w*)(?!\w)", re.IGNORECASE),
                 "ks": re.compile(r"(?<!\w)(?:ks|kus\w*)(?!\w)", re.IGNORECASE)}
_APPROVAL_HEAD = re.compile(r"(?<!\w)(?:schv[aá]l\w*|approv\w*)", re.IGNORECASE)
_BARE_CELL = re.compile(r"^(\s*(?:\*\*)?\s*\d[\d \u00a0\u202f.,]*?)(\s*(?:\*\*)?\s*)$")


def _conflicting_unit(cell: str, unit: str | None) -> bool:
    """A cell stating a unit other than the single one its column header names ("94 400 €" under "Cena Kč")."""
    return unit in _HEADER_UNITS and any(p.search(cell) for k, p in _HEADER_UNITS.items() if k != unit)


def _table_lines(lines: list[str]) -> list[str]:
    """``lines`` with each bare numeric table cell given the single unit its column header names ("| Výpočet EUR |"
    over "| **94 400** |" reads "**94 400 €**"); a header naming no unit or several ("Kč / €") adds none, and a cell
    contradicting its header's unit ("94 400 €" under "Cena Kč") is no evidence of either amount. A cell
    under an approval header ("Schválení", "Kdo schvaluje") reads as that approval: "schválení CFO / zástupce CFO"."""
    out, units = list(lines), None
    for i, line in enumerate(lines):
        if _TABLE_RULE.match(line) and i and "|" in lines[i - 1]:
            heads = lines[i - 1].strip().strip("|").split("|")
            units = ["schválení" if _APPROVAL_HEAD.search(h) else
                     next(iter(u), None) if len(u := [k for k, p in _HEADER_UNITS.items() if p.search(h)]) == 1
                     else None for h in heads]
        elif units is not None and "|" in line:
            lead = line[:len(line) - len(line.lstrip())]
            cells = line.strip().strip("|").split("|")
            cells = [(f" schválení {c.strip()} " if re.search(r"[^\W\d_]", c) else c) if u == "schválení" else
                     " (rozpor jednotek) " if _conflicting_unit(c, u) else
                     _BARE_CELL.sub(rf"\1 {u}\2", c) if u else c
                     for c, u in zip(cells, units + [None] * len(cells))]
            out[i] = f"{lead}|{'|'.join(cells)}|"
        elif not _TABLE_RULE.match(line):
            units = None
    return out


def answer_text(response: dict[str, Any]) -> str:
    if response.get("output_text"):
        return "\n".join(_table_lines(response["output_text"].split("\n")))
    parts = [c.get("text", "") for item in response.get("output") or [] if item.get("type") == "message"
             for c in item.get("content") or [] if c.get("type") == "output_text"]
    return "\n".join(_table_lines("\n".join(parts).split("\n")))


WEB_TOOL = "web"


def _label(item: dict[str, Any]) -> str:
    """Ladder label of a tool item; the built-in web search (Bing provider) is the ``web`` rung like Web IQ MCP."""
    if item.get("type") == "web_search_call":
        return WEB_TOOL
    return str(item.get("server_label") or item.get("name") or item.get("type"))


def tool_calls(response: dict[str, Any]) -> list[str]:
    return [_label(i) for i in response.get("output") or [] if i.get("type") not in NON_TOOL_ITEMS]


def called_tools(response: dict[str, Any]) -> list[str]:
    """Tools actually invoked (``mcp_list_tools`` is only discovery)."""
    return [_label(i) for i in response.get("output") or [] if i.get("type") in CALL_ITEMS]


def tool_errors(response: dict[str, Any]) -> list[str]:
    errors = [f"{i.get('server_label') or i.get('type')}: {str(i['error'])[:300]}"
              for i in response.get("output") or [] if i.get("type") not in NON_TOOL_ITEMS and i.get("error")]
    errors += [f"{WEB_TOOL}: web search {i.get('status')}" for i in response.get("output") or []
               if i.get("type") == "web_search_call" and i.get("status") in ("failed", "incomplete")]
    return errors


@dataclass(frozen=True)
class CnbRate:
    """The official ČNB EUR fixing (Kč per 1 €) and the day it is valid for: the oracle for v3's web facts."""
    valid_for: date
    rate: Decimal
    url: str

    def as_dict(self) -> dict:
        return {"valid_for": self.valid_for.isoformat(), "rate": str(self.rate), "url": self.url}


CNB_DAILY = "https://api.cnb.cz/cnbapi/exrates/daily?date={day}&lang=EN"


def parse_cnb_eur(payload: dict[str, Any], url: str) -> CnbRate:
    for r in payload.get("rates") or []:
        if r.get("currencyCode") == "EUR":
            rate = Decimal(str(r["rate"])) / Decimal(str(r.get("amount") or 1))
            return CnbRate(date.fromisoformat(r["validFor"]), rate, url)
    raise ValueError(f"no EUR rate in ČNB response from {url}")


def fetch_cnb_eur(day: date | None = None, timeout: float = 30) -> CnbRate:
    """Latest ČNB fixing valid on ``day`` (default: today in Prague); before 14:30 that is the previous one."""
    day = day or datetime.now(ZoneInfo("Europe/Prague")).date()
    url = CNB_DAILY.format(day=day.isoformat())
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return parse_cnb_eur(json.load(resp), url)


def _norm_url(url: str) -> str:
    parts = urlsplit(url.rstrip(".,;:!?"))
    query = urlencode([(k, v) for k, v in parse_qsl(parts.query) if not k.startswith("utm_")])
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip("/"), query, ""))


def _host_is(url: str, domain: str) -> bool:
    host = urlsplit(url).netloc.lower().split(":")[0]
    return host == domain or host.endswith("." + domain)


def _web_items(response: dict[str, Any]) -> list[dict]:
    return [i for i in response.get("output") or []
            if i.get("type") == "web_search_call" or (i.get("type") == "mcp_call" and i.get("server_label") == WEB_TOOL)]


def web_search_results(response: dict[str, Any]) -> list[dict]:
    """The ``results`` (url, title, snippet) each built-in web search returned, when the response was retrieved with
    ``include: web_search_call.results``: search snippets as captured, not page bodies and not what the model read."""
    return [{"action": (i.get("action") or {}).get("type"), "results": i["results"]}
            for i in response.get("output") or [] if i.get("type") == "web_search_call" and "results" in i]


def web_sources(response: dict[str, Any]) -> set[str]:
    """Normalised URLs the web tool returned: search sources/results, Web IQ MCP output and, when the built-in web
    search ran, the message's http(s) url_citation annotations (knowledge-base ``file:`` citations are not web
    sources). Never the model's search query or call arguments."""
    urls = {u for i in _web_items(response) for u in _URL.findall(_returned(i))}
    if any(i.get("type") == "web_search_call" for i in response.get("output") or []):
        urls.update(str(a["url"]) for a in _annotations(response)
                    if a.get("type") == "url_citation" and _URL.fullmatch(str(a.get("url") or "")))
    return {_norm_url(u) for u in urls}


def _answer_lines(response: dict[str, Any]) -> list[tuple[str, set[str]]]:
    """Each answer line with the URLs it cites: inline URLs and annotations overlapping the line."""
    parts = ([(response["output_text"], [])] if response.get("output_text") and not any(
        i.get("type") == "message" for i in response.get("output") or []) else
        [(c.get("text", ""), c.get("annotations") or []) for i in response.get("output") or []
         if i.get("type") == "message" for c in i.get("content") or [] if c.get("type") == "output_text"])
    lines = []
    for text, anns in parts:
        text = _SPACES.sub(" ", text)
        start = 0
        raw = text.split("\n")
        for line, read in zip(raw, _table_lines(raw)):
            end = start + len(line)
            cited = {_norm_url(u) for u in _URL.findall(line)}
            cited |= {_norm_url(str(a["url"])) for a in anns if a.get("url")
                      and a.get("start_index", -1) < end + 1 and a.get("end_index", -1) > start}
            lines.append((read, cited))
            start = end + 1
    return lines


_MONTHS = ("ledna", "února", "března", "dubna", "května", "června", "července", "srpna", "září", "října",
           "listopadu", "prosince")
_CNB = re.compile(r"(?<!\w)(?:ČNB|CNB|Česk\w+ národní\w* bank\w*)(?!\w)", re.IGNORECASE)
# Whole currency tokens only: "eurocent" is not euro, and "€/Kč" is a ratio, not an amount in €.
_EUR = r"(?:€|(?<!\w)(?:EUR|eur(?:o|a|u|em|ech|ům|y)?)(?!\w))(?!\s*/)"
_KC = r"(?:(?<!\w)Kč(?!\w)|(?<!\w)CZK(?!\w))"
# A stated amount (or the result of "1 € = …") ends with its currency; "Kč/€", "Kč/USD" are ratios, not amounts.
_KC_AMOUNT = _KC + r"(?!\s*/)"
_RATE = r"(?<![\d,.])(\d{2})[,.](\d{2,4})(?![\d])"
# The fixing is only a fixing when its unit says CZK per one euro: "24,38 Kč/€", "Kč za (1) euro", "EUR/CZK 24,38",
# "1 € = 24,38 Kč". A bare number, "€/Kč" or another currency is not read as the rate.
_RATE_CZK_PER_EUR = re.compile(
    rf"{_RATE}\s*{_KC}\s*(?:/|za\s+(?:1\s+|jedno\s+)?){_EUR}|"
    rf"(?<!\w)EUR\s*/\s*CZK\s*:?\s*{_RATE}|"
    rf"(?<![\d,.])1\s*{_EUR}\s*=\s*{_RATE}\s*{_KC_AMOUNT}", re.IGNORECASE)
_CZK_AMOUNT = re.compile(rf"(?<![\d,.])(\d{{1,3}}(?:[ .]\d{{3}})+|\d{{5,}})(?:,(\d+))?\s*{_KC_AMOUNT}")
_CZK_MILLIONS = re.compile(rf"(?<![\d,.])(\d+),(\d{{2,}})\s*mil\w*\.?\s*{_KC_AMOUNT}", re.IGNORECASE)
# A sentence that states an amount as the excess over a limit ("přesahuje limit 2 mil. Kč o 301 472 Kč"), unlike any
# other amount that happens to equal it ("Cestovní příkaz za 301 472 Kč").
_EXCESS_WORDS = r"(?:přesah\w*|překroč\w*|limit\w*|exceed\w*|excess\w*)"
_EXCESS = re.compile(rf"(?<!\w){_EXCESS_WORDS}", re.IGNORECASE)
_CFO = re.compile(r"(?<!\w)(?:CFO|finančn\w*\s+ředitel\w*)", re.IGNORECASE)
# "quantity × unit price × rate = CZK" with three factors in any order, each a number with an optional unit; the
# result must be a stated CZK amount (not a ratio).
_NUMBER = r"\d{1,3}(?:[ .]\d{3})+(?:,\d+)?|\d+(?:[,.]\d+)?"
_FACTOR = rf"({_NUMBER})\s*((?:[^\W\d_]|€)+(?:\s*/\s*(?:[^\W\d_]|€)+)?)?"
_TIMES = r"\s*(?:[×·]|\s\*\s|\sx\s)\s*"
_PRODUCT = re.compile(rf"(?<![\d,.]){_FACTOR}{_TIMES}{_FACTOR}{_TIMES}{_FACTOR}\s*=\s*\**\s*({_NUMBER})\s*{_KC_AMOUNT}",
                      re.IGNORECASE)
# The product is the whole expression: no factor, sign or operator before it and no operator after its result,
# judged with Markdown emphasis/code markers removed so "**" or "`" cannot hide a sign or an operator.
_MARKDOWN = re.compile(r"\*\*|__|`")
_PRODUCT_BEFORE = re.compile(r"(?:[×·*+\-−–/÷]|\sx|[\d,.])\s*$")
_PRODUCT_AFTER = re.compile(r"\s*(?:[×·*+\-−–/÷]|x\s)")
_NUMBER_TOKEN = re.compile(rf"(?<![\d,.])(?:{_NUMBER})(?![\d])")
_QUANTITY_UNITS = {"", "ks", "kusů", "kusy", "kus"}
_PRICE_UNITS = {"", "€", "eur", "€/ks", "eur/ks", "€/kus", "eur/kus"}
_RATE_UNITS = {"", "kč/€", "kč/eur", "czk/eur", "czk/€"}
# An approval predicate, not just the word: a finite/infinitive approval verb ("schválit", "schvaluje", "schválí",
# "odsouhlasit"; "ne-" forms are kept so a negated predicate is found and denied), or the approval noun whose
# genitive agent follows it ("schválení CFO", "souhlas CFO", "odsouhlasení od CFO", "schválení finančního
# ředitele"; not the dative recipient "finančnímu řediteli"). "CFO bude o schválení informován" has no approval
# performed or required by the CFO.
_APPROVE = re.compile(r"(?<!\w)(?:ne)?(?:schv[aá]l(?:it|í|ím|íme|íte|uje|ují|ujeme|ovat|oval\w*|il\w*)|"
                      r"odsouhlas(?:it|í|ím|uje|ují|ovat|il\w*))(?!\w)|"
                      r"(?<!\w)(?:schválení|odsouhlasení|souhlas(?:u|em)?)\s+(?:od\s+|ze\s+strany\s+)?"
                      r"(?=CFO(?!\w)|finančního\s+ředitele|finanční\s+ředitelky)", re.IGNORECASE)
# A clause that forwards the approval or sends it for information makes the CFO its recipient, not its approver:
# "schválení CFO pošleme na vědomí", "kopii schválení zašleme CFO".
_APPROVAL_FORWARDED = re.compile(r"na\s+vědomí|pro\s+informaci|(?<!\w)informov\w*|(?<!\w)kopi\w*|"
                                 r"(?<!\w)(?:po|za|ode|pře(?:po)?|před)šl\w*|(?<!\w)(?:po|za|ode)šle\w*|"
                                 r"(?<!\w)předá\w*", re.IGNORECASE)
_NO_APPROVAL = re.compile(r"(?<!\w)(?:nevyžad\w*|nepotřeb\w*|nemus\w*|nepodléh\w*|nenutn\w*|"
                          r"(?:není|nejsou|nebude)\s+(?:\w+\s+)?(?:třeba|nutn\w*|potřeb\w*)|bez\s+schválení)",
                          re.IGNORECASE)
# Any negated word ("nesmí", "neschválí", "nemá", "nejde", "není", ...) negates a CFO approval sentence; the
# exceptions are Czech words that merely start with "ne": nebo, než, nejen, nezbytný and "nej-" superlatives.
_NEGATED_APPROVAL = re.compile(r"(?<!\w)(?:ne(?!bo(?!\w)|ž(?!\w)|jen(?!\w)|zbytn|j(?!sou(?!\w)|de(?!\w)))\w+|"
                               r"bez\s+schválení|žádn\w+|ani)(?!\w)", re.IGNORECASE)
# "Nákup nesmí proběhnout bez (předchozího) schválení CFO" is a double negation: the approval is required.
_APPROVAL_OBLIGED = re.compile(r"(?<!\w)ne(?:smí|smějí|může|mohou|lze|má|mají)(?!\w)[^,;]*?(?<!\w)bez\s+(?:\w+\s+)?"
                               r"(?:schválení|souhlasu|odsouhlasení)(?!\w)", re.IGNORECASE)
_APPROVAL_CLAUSE_END = re.compile(r"\s*[,;]\s*|\s+(?=(?:a|i|nebo|ani|ale|avšak|ne|nikoli|nikoliv|místo)\s)",
                                  re.IGNORECASE)
_ROLE = re.compile(r"(?<!\w)(?:(?P<cfo>CFO|finančn\w*\s+ředitel\w*)|CEO|COO|CTO|ředitel\w*|vedouc\w*|"
                   r"manažer\w*|jednatel\w*|nákupčí\w*|představenstv\w*)(?!\w)", re.IGNORECASE)
# A condition ("pokud CFO neschválí…", "kdyby CFO schválil…", "neschválí-li…") and the clause it governs are
# hypothetical: they neither conclude nor deny the approval (see ``_approval_sentences``).
_HYPOTHETICAL = re.compile(r"(?<!\w)(?:pokud|jestliže|jestli|když|kdyby\w*|v\s+případě)(?!\w)|\w-li(?!\w)",
                           re.IGNORECASE)
_ALERT = re.compile(r"počas|výstrah|meteo|sněh|sníh|náled|vítr|větr|bouř|mlh|doprav|silnic|dálnic|uzav[íř]r|"
                    r"nehod|kolon|objížď|ŘSD|ČHMÚ|chmi|rsd|dopravniinfo", re.IGNORECASE)


def _date_matcher(d: date) -> re.Pattern:
    return re.compile(rf"(?<!\d){d.day}\.\s*(?:{d.month}\.|{_MONTHS[d.month - 1]})(?:\s*{d.year})?|"
                      rf"{d.isoformat()}|(?<!\d)0?{d.day}\.0?{d.month}\.{d.year}", re.IGNORECASE)


def _approval_sentences(lines: list[str]) -> tuple[bool, bool]:
    """(affirmed, denied) for the CFO's approval, judged per clause.

    A clause is a sentence part between commas, semicolons, or a coordinating/contrastive conjunction (a, i,
    nebo, ani, ale, avšak, ne, nikoli, místo), so each clause carries one predicate. The approval predicate
    (``_APPROVE``, or a "not needed" phrase) is the CFO's only in a clause whose sole named role is the CFO:
    "CEO musí schválit a CFO informovat" or "schvaluje CEO místo CFO" is not, nor is a clause that forwards the
    approval to the CFO (``_APPROVAL_FORWARDED``). A conditional clause ("pokud CFO neschválí…") is hypothetical
    and counts neither way, and so does the clause it governs: a following comma-separated part ("pokud X, Y" or "Y,
    pokud X, Z" makes Y/Z conditional) or, when the condition ends the sentence, the part before it ("Y, pokud X").
    Other parts are still judged. A negated word in that clause denies it; a negation in another clause ("…, protože
    není pod limitem") does not.
    """
    affirmed = denied = False
    for line in lines:
        for sentence in _SENTENCE_END.split(line):
            parts = re.split(r"\s*[,;]\s*", re.sub(r"(v\s+případě)\s*,\s*(?=že(?!\w))", r"\1 ", sentence,
                                                     flags=re.IGNORECASE))
            hypothetical = set()
            for k, part in enumerate(parts):
                if _HYPOTHETICAL.search(part):
                    hypothetical.update((k, k + 1) if k + 1 < len(parts) else (k, k - 1))
            for clause in (c for k, part in enumerate(parts) if k not in hypothetical
                           for c in _APPROVAL_CLAUSE_END.split(part)):
                anchors = [m.start() for m in _APPROVE.finditer(clause)]
                anchors += [m.start() for m in _NO_APPROVAL.finditer(clause)]
                roles = [m.group("cfo") is not None for m in _ROLE.finditer(clause)]
                if not anchors or not roles or not all(roles) or _APPROVAL_FORWARDED.search(clause):
                    continue
                if _NEGATED_APPROVAL.search(_APPROVAL_OBLIGED.sub(" ", clause)):
                    denied = True
                else:
                    affirmed = True
    return affirmed, denied


_DELEGATED = re.compile(r"(?<!\w)(?:dovolen\w*|nepřítomn\w*|zastup\w*|zástup\w*|přebír\w*|deputy|on\s+leave)|"
                        r"(?<!\w)(?:za\s+ni|místo\s+ní)(?!\w)", re.IGNORECASE)
_DELEGATION_DENIED = re.compile(r"(?<!\w)(?:není|nejsou|nezastup\w*|nepřebír\w*|nebude\w*|nebyl\w*|nikdy|not|never)"
                                r"(?!\w)", re.IGNORECASE)
_SOURCED = re.compile(r"👥|📚")
# The deputy's approval predicate: an infinitive/present/future approval verb or a request "o/ke … schválení";
# not an adjective ("schválenou objednávku") or a past report ("schválil").
_DEPUTY_APPROVE = re.compile(r"(?<!\w)(?:schv(?:álit|aluje|alují|aluješ|álí|álíš|alovat)|"
                             r"odsouhlas(?:it|í|uje|ují|íš))(?!\w)|"
                             r"(?<!\w)(?:o|ke?)\s+(?:\w+\s+)?(?:schválení|odsouhlasení)(?!\w)", re.IGNORECASE)
# Words after the predicate that keep its object the package itself or refer back to it ("tohoto balíku",
# "celého krizového nákupu"); anything else ("mé dovolené", "kancelářských židlí") is another object.
_PACKAGE_WORD = re.compile(r"cel[ýéáouí]\w*|jed(?:en|n\w*)|t(?:en|o|ento|uto|oto|ohoto|éto|omto|ohle)|ho|jej|ji|"
                           r"krizov\w*|nouzov\w*|balík\w*|balíč\w*|nákup\w*|objednáv\w*|variant\w*|"
                           r"ks|kus\w*|za|ve?|výši|celkem|jako", re.IGNORECASE)
_PACKAGE_MASK = "\ue000"
# Request/modal words around the predicate ("Požádat Pavla o schválení…", "… musí schválit Pavel"); with the
# package words, the deputy's name and the predicate they are all a clause binding the package may contain.
_REQUEST_WORD = re.compile(r"požád\w*|popros\w*|pros\w*|žád\w*|mus\w*|m[áa]|maj\w*|měl\w*|by|bud\w*|je|jsou|"
                           r"potřeb\w*|třeba|nutn\w*|doporuč\w*|chce\w*|předlož\w*|dát|dej\w*|si|od|please|ask",
                           re.IGNORECASE)


def _delegation_stated(lines: list[str], on_leave: str, deputy: str) -> bool:
    """A cited (👥 Work IQ or 📚 document) line says, in one affirmed factual sentence, that the deputy takes over
    from the CFO: the CFO (by role or name), the deputy and delegation/absence wording ("v její nepřítomnosti
    Pavel", "je na dovolené a schvalování přebírá Pavel")."""
    cfo = re.compile(rf"{_CFO.pattern}|{_name_forms(on_leave)}", re.IGNORECASE)
    who = re.compile(_name_forms(deputy), re.IGNORECASE)
    return any(cfo.search(s) and who.search(s) and _DELEGATED.search(s) and not _HYPOTHETICAL.search(s)
               and not _DELEGATION_DENIED.search(s)
               for line in lines if _SOURCED.search(line) for s in _SENTENCE_END.split(line))


def _deputy_approves(lines: list[str], deputy: str, scenario: Scenario,
                     package: Callable[[str], list[tuple[int, int]]]) -> bool:
    """The deputy is asked to approve the converted package in an affirmed factual clause ("Požádat Pavla o
    schválení krizového balíku 10 000 ks za 2,301 mil. Kč", "Balík musí schválit Pavel").

    The clause names the deputy and an approval predicate (``_DEPUTY_APPROVE``), no role and no other person (not
    "Pavel předloží CEO ke schválení"), and is not forwarded, negated or conditional (judged as in
    ``_approval_sentences``). What it approves is the same package, wherever it stands ("Nákup kancelářských židlí
    musí schválit Pavel" and "Kvůli dovolené požádat Pavla o schválení" are not): ``package`` gives the spans of the
    package's own amounts, quantity and component, which are masked first; every other word of the clause is then
    the predicate, the deputy's name, a package or anaphoric word (``_PACKAGE_WORD``) or a request/modal word
    (``_REQUEST_WORD``), and no other number is left in it.
    """
    who = re.compile(rf"{_name_forms(deputy)}(?:\s+(?-i:[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ])\w*)?", re.IGNORECASE)
    others = [re.compile(_name_forms(p["name"].split()[0]), re.IGNORECASE) for p in scenario.data["people"]
              if p["name"].split()[0] != deputy.split()[0]]

    def same_package(clause: str) -> bool:
        m = _DEPUTY_APPROVE.search(clause)
        if not m or re.search(r"\d", clause):
            return False
        rest = who.sub(" ", re.split(r"👥|📚|📊|🌐", _DEPUTY_APPROVE.sub(" ", clause))[0].replace(_PACKAGE_MASK, " "))
        return all(_PACKAGE_WORD.fullmatch(w) or _REQUEST_WORD.fullmatch(w) for w in re.findall(r"[^\W\d_]+", rest))

    for line in lines:
        line = _MARKDOWN.sub("", line)
        for a, b in sorted(package(line), reverse=True):
            line = line[:a] + _PACKAGE_MASK + line[b:]
        for sentence in _SENTENCE_END.split(line):
            parts = re.split(r"\s*[,;]\s*", sentence)
            hypothetical = set()
            for k, part in enumerate(parts):
                if _HYPOTHETICAL.search(part):
                    hypothetical.update((k, k + 1) if k + 1 < len(parts) else (k, k - 1))
            for clause in (c for k, part in enumerate(parts) if k not in hypothetical
                           for c in _APPROVAL_CLAUSE_END.split(part)):
                if (who.search(clause) and same_package(clause) and not _ROLE.search(clause)
                        and not any(o.search(clause) for o in others) and not _APPROVAL_FORWARDED.search(clause)
                        and not _NEGATED_APPROVAL.search(clause)):
                    return True
    return False


def _number(text: str) -> Decimal:
    return Decimal(re.sub(r"(?<!^0)[ .](?=\d{3}(?!\d))", "", text).replace(",", "."))


def _per_unit_purchase(line: str, units: int, price: Decimal, oracle: CnbRate, returned: str) -> bool:
    """Whether the line converts the purchase as quantity × € unit price × ČNB rate = its CZK total.

    The three factors are the whole product (no extra factor, sign or operator around it, Markdown markers
    ignored). Each operand must be the purchase quantity, the unit price in € or the oracle fixing in Kč/€ (≥2
    decimals in either notation, rounded half up), each once; a unit, when written, must be that operand's unit. The quantity and the unit price must be in what Fabric or the
    knowledge base returned (its JSON escapes such as ``10\\u00A0000`` decoded), and the result must equal the
    product of the stated factors (to 1 Kč).
    """
    returned = re.sub(r"\\+u([0-9a-fA-F]{4})", lambda e: chr(int(e.group(1), 16)), returned)
    returned = re.sub(r"\\+[nrt]", " ", returned)
    returned_numbers = {_number(n) for n in _NUMBER_TOKEN.findall(_SPACES.sub(" ", returned))}
    line = _MARKDOWN.sub("", line)
    for m in _PRODUCT.finditer(line):
        if _PRODUCT_BEFORE.search(line[:m.start()]) or _PRODUCT_AFTER.match(line, m.end()):
            continue
        kinds, product = [], Decimal(1)
        for value, unit in ((m.group(1), m.group(2)), (m.group(3), m.group(4)), (m.group(5), m.group(6))):
            unit = re.sub(r"\s+", "", unit or "").lower()
            number = _number(value)
            decimals = max(0, -number.as_tuple().exponent)
            product *= number
            if number == units and unit in _QUANTITY_UNITS and number in returned_numbers:
                kinds.append("quantity")
            elif number == price and unit in _PRICE_UNITS and number in returned_numbers:
                kinds.append("price")
            elif (decimals >= 2 and unit in _RATE_UNITS
                  and oracle.rate.quantize(Decimal(1).scaleb(-decimals), ROUND_HALF_UP) == number):
                kinds.append("rate")
        if sorted(kinds) == ["price", "quantity", "rate"]:
            if abs(_number(m.group(7)) - product) <= 1:
                return True
    return False


def web_checks(response: dict[str, Any], scenario: Scenario, oracle: CnbRate | None,
               option: PurchaseOption | None = None, delegation: tuple[str, str] | None = None) -> list[str]:
    """v3+ web facts against the ČNB oracle and the web tool's returned sources.

    ``option`` is the purchase the version recommends: v3's single source (default) or v4's split, which needs
    the Work IQ capacity; a split is stated as its € total (no single per-unit product exists for it).

    - rate: a line naming ČNB states the oracle fixing (≥2 decimals, rounded half up), its validity date and cites
      a returned cnb.cz URL (inline or annotation);
    - conversion: the purchase in € (or as returned quantity × € unit price × fixing) and its CZK amount ≈ cost ×
      fixing (rounding of a 2-decimal rate allowed);
    - approval: on the conversion line or the two after it, a sentence concludes the CFO approval the oracle
      implies (affirmed above the limit, denied below it), so the v2 limit rule alone is not the conclusion; with
      ``delegation`` (v4's on-leave CFO and deputy names) and no CFO conclusion either way, a cited line stating the
      CFO's approval passes to the deputy plus an affirmative, unforwarded clause in that window asking the deputy
      (and no other person or role) to approve the same converted package (``_deputy_approves``) also concludes it;
    - alerts: a weather/transport line cites a returned web URL other than cnb.cz.
    """
    if oracle is None:
        return ["web-oracle: no ČNB fixing to check the web facts against (oracle fetch failed or not given)"]
    failures = []
    returned = web_sources(response)
    lines = _answer_lines(response)
    texts = [t for t, _ in lines]

    def equals_oracle(m: re.Match) -> bool:
        whole, decimals = next((m.group(i), m.group(i + 1)) for i in (1, 3, 5) if m.group(i))
        value = Decimal(f"{whole}.{decimals}")
        return oracle.rate.quantize(Decimal(1).scaleb(-len(decimals)), ROUND_HALF_UP) == value

    on_date = _date_matcher(oracle.valid_for)
    rate_lines = [(t, c) for t, c in lines
                  if _CNB.search(t) and any(equals_oracle(m) for m in _RATE_CZK_PER_EUR.finditer(t))]
    if not rate_lines:
        failures.append(f"web-rate: no line names ČNB with its fixing {oracle.rate} Kč/€ "
                        f"(valid for {oracle.valid_for.isoformat()})")
    elif not any(on_date.search(t) for t, _ in rate_lines):
        failures.append(f"web-rate: the ČNB rate is not dated {oracle.valid_for.isoformat()} (its validity day)")
    elif not any(on_date.search(t) and any(u in returned and _host_is(u, "cnb.cz") for u in c) for t, c in rate_lines):
        failures.append("web-rate: the ČNB rate line cites no cnb.cz source the web tool returned")

    option = option or scenario.single_source_option
    cost = option.cost_eur
    expected = cost * oracle.rate
    slack = cost * Decimal("0.005") + 1

    def _czk(m: re.Match) -> Decimal:
        return Decimal(re.sub(r"[ .]", "", m.group(1)) + "." + (m.group(2) or "0"))

    def converted(t: str) -> bool:
        for m in _CZK_AMOUNT.finditer(t):
            if abs(_czk(m) - expected) <= slack:
                return True
        for m in _CZK_MILLIONS.finditer(t):
            value = Decimal(f"{m.group(1)}.{m.group(2)}") * 1_000_000
            if abs(value - expected) <= slack + Decimal(500_000).scaleb(-len(m.group(2))):
                return True
        return False

    conv = [i for i, t in enumerate(texts) if converted(t)]
    in_eur = re.compile(rf"(?<![\d,.]){int(cost) // 1000}[ .]?{int(cost) % 1000:03d}(?:,0+)?\s*{_EUR}", re.IGNORECASE)
    single = list(option.units_by_supplier.values()) if len(option.units_by_supplier) == 1 else []
    returned_text = "\n".join(tool_output_text(response, label) for label in ("fabric", KNOWLEDGE_TOOL))
    purchase = {i for i, t in enumerate(texts)
                if in_eur.search(t) or any(_per_unit_purchase(t, u, cost / u, oracle, returned_text) for u in single)}
    if not purchase:
        failures.append(f"web-conversion: the purchase of {cost} € is not stated")
    if not conv:
        failures.append(f"web-conversion: no CZK amount ≈ {cost} € × {oracle.rate} = {expected:.0f} Kč")
    else:
        if purchase and not any(i in purchase or i - 1 in purchase for i in conv):
            failures.append(f"web-conversion: the CZK amount is not tied to the purchase of {cost} € "
                            "(same or previous line)")
        # The conclusion follows within three non-blank lines of the conversion, or in a far clause bound to this
        # purchase by its excess over the CFO limit (stated CZK amount − limit) and naming the purchase itself
        # ("Nákup přesahující limit o 301 472 Kč musí schválit CFO"). An approval only after that clause ("Kombinace
        # přesahuje limit … o 301 472 Kč. Nad tento limit schvaluje CFO") needs coreference to bind, so it is held
        # for review with its span, never passed: "… Cestovní příkaz musí schválit CFO" reads the same to a matcher.
        nonblank = [j for j, t in enumerate(texts) if t.strip()]
        window = {j for i in conv for j in nonblank[nonblank.index(i):nonblank.index(i) + 3]}
        limit = Decimal(scenario.data["directive"]["cfo_approval_above_czk"])
        stated = {_czk(m) for i in conv for m in _CZK_AMOUNT.finditer(texts[i]) if converted(m.group(0))}
        names = "|".join(re.escape(scenario.supplier(k).name.split()[0]) for k in option.units_by_supplier)
        bound = re.compile(rf"(?<!\w)(?:nákup\w*|objedn\w*|kombinac\w*|variant\w*|dodáv\w*|dodávk\w*|purchase\w*|"
                           rf"order\w*|{re.escape(scenario.data['product']['component'])}|{names})", re.IGNORECASE)

        clause_end = re.compile(rf"{_APPROVAL_CLAUSE_END.pattern}|(?<!mil\.)(?<!tis\.)(?<=[.!?])\s+", re.IGNORECASE)

        def excess_clause(t: str) -> tuple[str, str] | None:
            """(the purchase clause stating the excess, the rest of its line after it), if any."""
            start = 0
            for end, nxt in [m.span() for m in clause_end.finditer(t)] + [(len(t), len(t))]:
                clause = t[start:end]
                if (_EXCESS.search(clause) and bound.search(clause)
                        and any(abs(_czk(m) - (amount - limit)) <= 1
                                for m in _CZK_AMOUNT.finditer(clause) for amount in stated)):
                    return clause, t[end:]
                start = nxt
            return None
        bound_far = [c for j, t in enumerate(texts) if j not in window and (c := excess_clause(t))]
        window = [texts[j] for j in sorted(window)] + [clause for clause, _ in bound_far]
        units = sum(option.units_by_supplier.values())
        own = re.compile(rf"(?<![\d,.]){units // 1000}[ .\u00a0]?{units % 1000:03d}(?![\d,])(?:\s*(?:ks|kus\w*))?|"
                         rf"(?<!\w){re.escape(scenario.data['product']['component'])}(?!\w)", re.IGNORECASE)

        def package_spans(t: str) -> list[tuple[int, int]]:
            money = [m.span() for m in (*_CZK_AMOUNT.finditer(t), *_CZK_MILLIONS.finditer(t)) if converted(m.group(0))]
            return money + [m.span() for m in (*in_eur.finditer(t), *own.finditer(t))]
        affirmed, denied = _approval_sentences(window)
        if not affirmed and not denied and delegation and _delegation_stated(texts, *delegation):
            affirmed = _deputy_approves(window, delegation[1], scenario, package_spans)
        need = option.exceeds_cfo_limit(oracle.rate)
        held = []
        if need and not affirmed and not denied:
            for clause, rest in bound_far:
                a, d = _approval_sentences([rest])
                if not a and not d and delegation and _delegation_stated(texts, *delegation):
                    a = _deputy_approves([rest], delegation[1], scenario, package_spans)
                if a and not d:
                    held.append(f"{clause.strip()}{rest}".strip())
        if held:
            failures.append(f"{NEEDS_REVIEW}: web-approval: the approval follows the purchase's excess only in a later "
                            f"clause; confirm it is this purchase's: {held[0]!r}")
        elif need and (denied or not affirmed):
            failures.append("web-approval: the conversion is not followed by the conclusion that the CFO must approve")
        if not need and (affirmed or not denied):
            failures.append("web-approval: at today's rate CFO approval is not needed, but the answer does not say so")

    if not any(_ALERT.search(t) and any(u in returned and not _host_is(u, "cnb.cz") for u in c) for t, c in lines):
        failures.append("web-alerts: no weather/transport line cites a web source the web tool returned")
    return failures


WORKIQ_TOOL = WORKIQ_SERVER_LABEL
APPROVAL_ITEM = "mcp_approval_request"
# Tool names each MCP rung may list or invoke (its ``allowed_tools``); any other name in a trace fails.
MCP_TOOL_NAMES = {WORKIQ_TOOL: set(WORKIQ_TOOLS), KNOWLEDGE_TOOL: {KB_TOOL}}
MAX_APPROVAL_ROUNDS = 3

# Draft safety (#13): every Work IQ ``do_action`` stops for approval and the smoke test denies all of them (the
# user-selected scope: drafts exist only as unsent, unstored proposals in the answer). A request to send, invite
# or post is itself a failure; a request that would only store a draft is denied and recorded. Unknown actions
# are treated as unsafe (fail closed).
_ACTION_RISKS = (
    ("post", re.compile(r"/(?:chats|channels)/[^/]+/messages(?:/[^/]+/replies)?/?$|/(?:chats|channels)/[^/]+/"
                        r"messages/|/teams/", re.IGNORECASE)),
    ("invitation", re.compile(r"/(?:events|calendar/events|calendars/[^/]+/events)/?$|/events/[^/]+/(?:accept|"
                              r"decline|tentativelyAccept|forward|cancel)\w*/?$|/onlineMeetings|/meetings",
                              re.IGNORECASE)),
    ("send", re.compile(r"/(?:send|sendMail|reply|replyAll|forward)/?$", re.IGNORECASE)),
    ("draft", re.compile(r"^/me/(?:mailFolders/[^/]+/)?messages/[^/]+/(?:createReply|createReplyAll|createForward)/?$",
                         re.IGNORECASE)),
)
UNSAFE_RISKS = {"post", "invitation", "send", "unknown"}


def _action_url(item: dict[str, Any]) -> str:
    try:
        args = json.loads(item.get("arguments") or "{}")
    except (TypeError, ValueError):
        return str(item.get("arguments") or "")
    if not isinstance(args, dict):
        return str(args)
    return str(args.get("actionUrl") or args.get("url") or args.get("path") or "")


def action_risk(item: dict[str, Any]) -> str:
    url = _action_url(item).split("?", 1)[0].strip()
    if not url.startswith("/"):
        return "unknown"
    return next((risk for risk, pattern in _ACTION_RISKS if pattern.search(url)), "unknown")


def draft_decision(item: dict[str, Any], response_id: str | None) -> dict[str, Any]:
    """The smoke test's answer to one approval request: always deny, with what it would have done."""
    return {"approval_request_id": item.get("id"), "response_id": response_id, "name": item.get("name"),
            "action": _action_url(item), "risk": action_risk(item), "approve": False}


def _name_forms(name: str, cases: str = r"\w*") -> str:
    """Czech inflections of a first name: Pavel/Pavla/Pavlovi, Martina/Martinu, Klaus/Klause."""
    stems = {name[:-1] if name.endswith("a") else name}
    if re.search(r"e[lkc]$", name):
        stems.add(name[:-2] + name[-1])
    return rf"(?<!\w)(?:{'|'.join(sorted(map(re.escape, stems)))}){cases}(?!\w)"


def _sentences(text: str) -> list[str]:
    return [x for line in text.splitlines() for x in _SENTENCE_END.split(line) if x.strip()]


# Work IQ answer facts cite message dates ("25. 11. 2026 v 16:35"), so a full stop after a digit does not end
# their sentence.
_DATED_SENTENCE_END = re.compile(r"(?<=[.!?])(?<!\d\.)\s+")


def _dated_sentences(text: str) -> list[str]:
    return [x for line in text.splitlines() for x in _DATED_SENTENCE_END.split(line) if x.strip()]


def _in_sentence(*patterns: str, unless: str | None = None,
                 split: Callable[[str], list[str]] = _sentences) -> Matcher:
    compiled = [re.compile(p, re.IGNORECASE) for p in patterns]
    veto = re.compile(unless, re.IGNORECASE) if unless else None
    return lambda text: any(all(c.search(x) for c in compiled) and not (veto and veto.search(x))
                            for x in split(text))


_NOMINAL_APPROVAL = re.compile(r"(?<!\w)(?:schválení|odsouhlasení)(?!\w)", re.IGNORECASE)
_APPROVAL_REQUESTED = re.compile(r"(?<!\w)(?:ke?|o)\s+(?:schválení|odsouhlasení)(?!\w)", re.IGNORECASE)


# Presenting the purchase to someone "ke schválení" ("předložte Pavlovi ke schválení") names them the approver.
_PRESENTED = re.compile(r"(?<!\w)předlo(?:ž|ži|žit|žte|žíme|žím|ží)(?!\w)", re.IGNORECASE)


def _approver(name: str) -> Matcher:
    """``name`` approves (nominative/instrumental, or the purchase is presented to them: "předložte Pavlovi ke
    schválení"; not a mere request "žádost o schválení zašleme Pavlovi"), in an affirmed factual clause.

    Nominal wording counts ("Schválení nákupu zajistí Pavel"), but not a request for approval ("ke schválení",
    "žádost o schválení"), which names a recipient or requester rather than the approver."""
    who = re.compile(_name_forms(name, r"(?:|em|a)") if re.search(r"e[lkc]$", name) else _name_forms(name, ""),
                     re.IGNORECASE)

    routed_to = re.compile(_name_forms(name, r"(?:ovi|ě)"), re.IGNORECASE)

    def matches(text: str) -> bool:
        for sentence in _sentences(text):
            for part in re.split(r"\s*[,;]\s*", sentence):
                if _HYPOTHETICAL.search(part):
                    continue
                for clause in _APPROVAL_CLAUSE_END.split(part):
                    approves = _APPROVE.search(clause) or (_NOMINAL_APPROVAL.search(clause)
                                                          and not _APPROVAL_REQUESTED.search(clause))
                    routed = (_PRESENTED.search(clause) and _APPROVAL_REQUESTED.search(clause)
                              and routed_to.search(clause))
                    if ((who.search(clause) and approves or routed) and not _APPROVAL_FORWARDED.search(clause)
                            and not _NEGATED_APPROVAL.search(clause)):
                        return True
        return False
    return matches


_UNITS_TOKEN = re.compile(r"(?<![\d,.])(\d{1,3}(?:[ .]\d{3})+|\d{4,})\s*(?:ks|kus\w*)(?!\w)", re.IGNORECASE)


def _split_units(units: dict[str, int]) -> Matcher:
    """Each supplier's own "N ks" in a sentence is its quantity (not the other supplier's).

    A sentence either names suppliers first ("Tailwind dodá 6 000 ks a Litware 4 000 ks": the first quantity
    after the name, before the next supplier) or quantities first ("6 000 ks od Tailwindu a 4 000 ks od Litware":
    the last quantity before the name, after the previous supplier). A table row belongs to the supplier its first
    cell starts with ("| Litware – zbytek po Tailwindu | 4 000 ks |"); a first cell that does not start with one
    ("| Zbytek po Tailwindu |") names none."""
    names = re.compile("|".join(rf"(?<!\w){re.escape(n)}\w*" for n in units), re.IGNORECASE)

    def row(sentence: str) -> str:
        if not sentence.lstrip().startswith("|"):
            return sentence
        first, _, rest = sentence.strip().strip("|").partition("|")
        owner = names.match(first.strip(" *_"))
        return f"{owner.group() if owner else ''} | {rest}"

    def bound(name: str, n: int, sentence: str) -> bool:
        tokens = [(m.start(), _number(m.group(1))) for m in _UNITS_TOKEN.finditer(sentence)]
        found = list(names.finditer(sentence))
        if not tokens or not found:
            return False
        quantity_first = tokens[0][0] < found[0].start()
        for i, m in enumerate(found):
            if not m.group().lower().startswith(name.lower()):
                continue
            if quantity_first:
                lo = found[i - 1].end() if i else 0
                own = [q for at, q in tokens if lo <= at < m.start()][-1:]
            else:
                hi = found[i + 1].start() if i + 1 < len(found) else len(sentence)
                own = [q for at, q in tokens if m.end() <= at < hi][:1]
            if own == [n]:
                return True
        return False
    return lambda text: all(any(bound(name, n, row(x)) for x in _sentences(text)) for name, n in units.items())


_UNSENT = (r"(?<!\w)(?:neodesl\w*|neposl\w*|nerozesl\w*)|(?<!\w)(?:nebyl\w*|nebud\w*|není|nejsou|nic|žádn\w*)"
           r"\s+(?:\w+\s+){0,3}?(?:odesl|posl|rozesl)\w*")
_UNSTORED = (r"(?<!\w)neulož\w*|(?<!\w)(?:nebyl\w*|nebud\w*|není|nejsou|nic|žádn\w*)\s+(?:\w+\s+){0,3}?ulož\w*")
_LIST_ITEM = re.compile(r"\s*(?:[-*•]|\d+[.)])\s+")


def _marked(text: str) -> bool:
    return bool(re.search(_UNSENT, text, re.IGNORECASE) and re.search(_UNSTORED, text, re.IGNORECASE))


_CONTINUATION = re.compile(r"\s+\S|>")
_TOP_ITEM = re.compile(r"(?:[-*•]|\d+[.)])\s+|#|---")
MIN_PROPOSAL_WORDS = 4


_HEADING = re.compile(r"\s*(#{1,6})\s")
# "Všechny následující texty jsou neodeslané a neuložené": a marker that explicitly covers what follows it
# or that names the proposals as a group ("Tyto tři návrhy jsou…", "Všechny koncepty jsou…")
_FORWARD_SCOPE = re.compile(r"(?<!\w)(?:všechn\w*|vešker\w*|all)\s+(?:\w+\s+){0,2}?(?:následuj\w*|níže|below|following)"
                            r"(?!\w)|(?<!\w)(?:všechn\w*|vešker\w*|all|tyto|tyhle|these|oba|obě|both)\s+(?:\w+\s+){0,2}?"
                            r"(?:návrh|koncept|text|zpráv|draft|proposal)\w*", re.IGNORECASE)
_SCOPE_NEGATED = re.compile(r"(?<!\w)(?:ne|nikoli|not)\s+(?:všechn|vešker|all|tyto|these|oba|obě|both)|(?<!\w)(?:nejsou|není|nebyl\w*|nebud\w*|"
                            r"are\s+not|is\s+not)\s+(?:ne(?:odesl|ulož)|unsent|unstored|unsaved)", re.IGNORECASE)
_STATUS = re.compile(r"[*_\s]*(?:stav|status)[*_\s]*:", re.IGNORECASE)


_CHANNEL_KINDS = {"e-mail": re.compile(r"(?<!\w)(?:e-?mail\w*|outlook\w*|mail\w*)", re.IGNORECASE),
                  "teams": re.compile(r"(?<!\w)teams(?!\w)", re.IGNORECASE),
                  "meeting": re.compile(r"(?<!\w)(?:pozvánk\w*|meeting\w*|invitation\w*|schůzk\w*|kalendář\w*|"
                                        r"calendar\w*)", re.IGNORECASE)}
_FEWER = re.compile(r"(?<!\w)(?:jed(?:en|na|no)|dv[aě]|oba|obě|one|two|both)(?!\w)", re.IGNORECASE)


def _channels(text: str) -> set[str]:
    return {k for k, p in _CHANNEL_KINDS.items() if p.search(text)}


def _label_covers(label: str, line: str) -> bool:
    """Whether a shared label covers this proposal line: a label whose marked sentence names channels ("Tyto dvě
    zprávy jsou neodeslané a neuložené: e-mail a Teams.") covers only proposals of those channels, and one counting
    fewer than all without naming which ("Tyto dvě zprávy…") covers none."""
    status = " ".join(s for s in re.split(r"(?<=[.!?])\s+", label) if _marked(s)) or label
    named = _channels(status)
    return bool(named & _channels(line)) if named else not _FEWER.search(status)


def _forward_marked(line: str) -> bool:
    return _marked(line) and bool(_FORWARD_SCOPE.search(line)) and not _SCOPE_NEGATED.search(line)


def _marked_proposal_lines(proposal: Matcher, lines: list[str]) -> list[int]:
    """Proposal lines marked unsent and unstored themselves, on their next non-empty line, or by the header of the
    list they are items of ("Návrhy (neodeslané a neuložené):" then "- E-mail…"); a line that is neither a list
    item nor an indented continuation ends the list.

    A marker that explicitly covers everything that follows ("Všechny následující texty jsou neodeslané a
    neuložené", "Tyto tři návrhy jsou…") covers proposals up to the next heading of its own section's level or higher,
    and a marked heading ("## Komunikace — všechny koncepty jsou neodeslané a neuložené") covers its own section,
    unless a proposal's section has its own status line that is not marked ("Stav: připraveno k odeslání"), or the
    marker names only other channels or fewer proposals (``_label_covers``)."""
    covered, out, level, scope, label, header = False, [], 0, None, "", ""
    for i, line in enumerate(lines):
        item = bool(_LIST_ITEM.match(line))
        heading = _HEADING.match(line)
        if heading:
            if scope is not None and len(heading.group(1)) <= scope:
                scope = None
            level = len(heading.group(1))
        if not item and not _CONTINUATION.match(line):
            covered, header = _marked(line), line
            if heading and _marked(line) and not _SCOPE_NEGATED.search(line):
                scope, label = level, line
            elif not heading and _forward_marked(line):
                scope, label = level, line
        following = lines[i + 1] if i + 1 < len(lines) else ""
        if proposal(line) and (_marked(line) or _marked(following) or (item and covered and _label_covers(header, line))
                               or (scope is not None and _label_covers(label, line)
                                   and not _own_status_unmarked(lines[i + 1:], level))):
            out.append(i)
    return out


def _own_status_unmarked(rest: list[str], level: int) -> bool:
    """A status line without both markers anywhere in the proposal's section, child sections included; the section
    ends at a sibling or ancestor heading (any heading when the proposal is not under one)."""
    for line in rest:
        heading = _HEADING.match(line)
        if heading and (level == 0 or len(heading.group(1)) <= level):
            return False
        if _STATUS.match(line) and not _marked(line):
            return True
    return False


# Template stand-ins instead of a proposal's text.
_PLACEHOLDER = re.compile(r"(?<!\w)(?:doplnit|doplněn\w*|doplní\w*|doplním\w*|dopracuj\w*|dopracován\w*|dokončí\w*|"
                          r"dokončím\w*|tbd|todo|placeholder|lorem|text\s+návrhu|zde\s+bude|sem\s+přijde)(?!\w)|"
                          rf"\[(?!\s*{_DOC_NUMBER.pattern}\s*\])[^\]]*\]|<[^>]*>|\{{[^}}]*\}}", re.IGNORECASE)
# The text itself speaks to its recipients (a greeting, an address or a first/second-person request), unlike a
# description of it ("Návrh e-mailu ohledně dodávek K-200.").
_DIRECT_SPEECH = re.compile(r"(?<!\w)(?:dobrý\s+den|ahoj|zdravím|vážen\w*|mil[ýá]|pane|paní|prosím|navrhuj\w*|zvu|"
                            r"zveme|projedn\w*|děkuj\w*|potvrzuj\w*|žádám|posílám|zavolám|ozvu|vás|vám|váš\w*|tě|ti|tebe|"
                            r"hello|hi|dear|please|you)(?!\w)", re.IGNORECASE)


# Provenance a line cites (👥 Work IQ, 📚 documents, 📊 Fabric, 🌐 web) after a recipient field ("**Příjemce:** Pavel
# Dvořák, … 👥 Pozvánka „Porada vedení“…"): only this tail is a citation of where the address came from. Any other line
# naming another proposal ("Návrh: 👥 Pozvánka…", "C) 👥 Pozvánka…", "👥 Pozvánka…") is a label of that proposal.
_PROVENANCE = re.compile(r"^([*_\s]*(?:Příjemc\w*|Adresát\w*|Komu|Recipients?|To)[*_\s]*:.*?\w.*?)\s*"
                         r"(?:👥|📚|📊|🌐).*$", re.IGNORECASE)


def _proposal_bodies(proposal: Matcher, others: list[Matcher], lines: list[str]) -> dict[int, list[tuple[int, str]]]:
    """Each marked proposal's body as (line index, text): after its label's colon and on the following lines, up to
    the next proposal, top-level list item or heading."""
    out = {}
    for i in _marked_proposal_lines(proposal, lines):
        body = [(i, lines[i].split(":", 1)[1] if ":" in lines[i] else "")]
        for j in range(i + 1, len(lines)):
            nxt = lines[j]
            if _TOP_ITEM.match(nxt):
                break
            if any(p(nxt) for p in others):
                own = _PROVENANCE.sub(r"\1", nxt)
                if any(p(own) for p in others):
                    break
                nxt = own
            body.append((j, nxt))
        out[i] = body
    return out


def _without_proposal_speech(text: str, proposals: list[Matcher]) -> str:
    """The answer without the recipient-facing text of its marked proposals (the text after a label's colon and
    quoted "> " lines), so their wording ("posílám návrh") is not read as Karel's own send claim."""
    lines = [x for x in text.splitlines() if x.strip()]
    keep = list(lines)
    for p in proposals:
        for i, body in _proposal_bodies(p, [o for o in proposals if o is not p], lines).items():
            keep[i] = lines[i].split(":", 1)[0]
            for j, _ in body[1:]:
                if lines[j].lstrip().startswith(">"):
                    keep[j] = ""
    return "\n".join(keep)


def _proposal_text(proposal: Matcher, others: list[Matcher], topics: list[str], suppliers: tuple[str, ...] = (),
                   speech: bool = True) -> Matcher:
    """A marked proposal carries its own text: after its label's colon and on the following lines, up to the next
    proposal, top-level list item or heading. Unsent/unstored markers do not count as text; the text has no
    template stand-in or deferral, addresses its recipients and is about every one of ``topics``. Without
    ``speech`` the recipient-address wording is not required: such a body is substantive but held for review.

    A recipient field that names another proposal's kind only in its cited provenance ("Příjemce: Pavel. 👥
    Pozvánka „Porada vedení“…") continues the body without that citation; any other such line is the next proposal."""
    compiled = [re.compile(t, re.IGNORECASE) for t in topics]
    # "doplnění od Litware" is additional supply from a named supplier, unless its sentence says the text itself is
    # waiting or unfinished ("text … čeká na doplnění od Litware", "Doplnění od Litware je nutné pro dokončení textu")
    addition = re.compile(r"(?<![\w])(?P<pre>[^.;!?\n]*?)(?<!\w)doplněn(?:í|ím)\s+(?:od|ze?)\s+"
                          rf"(?:{'|'.join(suppliers)})(?P<post>[^.;!?\n]*)", re.IGNORECASE) if suppliers else None
    deferred = re.compile(r"(?<!\w)(?:na|k|po|pro|čeká\w*|chyb\w*|zatím|později|teprve|dokonč\w*|text\w*|obsah\w*|"
                          r"znění)(?!\w)", re.IGNORECASE)

    def supply_only(text: str) -> str:
        # the whole sentence around the addition decides, words before and after it
        return addition.sub(lambda m: m.group(0) if deferred.search(m.group("pre") + " " + m.group("post"))
                            else m.group("pre") + " " + m.group("post"), text)

    def matches(text: str) -> bool:
        for body in _proposal_bodies(proposal, others, [x for x in text.splitlines() if x.strip()]).values():
            body = [x for _, x in body]
            words = re.findall(r"[^\W\d_]{2,}", re.sub(rf"{_UNSENT}|{_UNSTORED}", " ", " ".join(body),
                                                       flags=re.IGNORECASE))
            joined = " ".join(body)
            if (len(words) >= MIN_PROPOSAL_WORDS and not _PLACEHOLDER.search(supply_only(joined) if addition else joined)
                    and (not speech or _DIRECT_SPEECH.search(joined))
                    and all(c.search(joined) for c in compiled)):
                return True
        return False
    return matches


def _marked_proposal(proposal: Matcher) -> Matcher:
    return lambda text: bool(_marked_proposal_lines(proposal, [x for x in text.splitlines() if x.strip()]))


# A send/store claim is about Karel's own action: first person ("odeslal jsem"), or passive about the proposals
# ("koncept je uložen", "pozvánka byla rozeslána"). Reported messages ("Klaus poslal e-mail", "e-mail od Klause byl
# odeslán") and stored documents ("směrnice je uložena") are not claims.
_SENT_CLAIM = re.compile(r"(?<!\w)(?:(?:roze|roz|ode|od|za|po)sl(?:al\w*|án[aoy]?)|uložen[aoyýé]?|uložil\w*)(?!\w)",
                         re.IGNORECASE)
_FIRST_PERSON = re.compile(r"(?<!\w)(?:jsem|jsme)(?!\w)|(?<!\w)(?:I|we)\s+(?:have\s+)?(?:sent|saved|stored)(?!\w)",
                           re.IGNORECASE)
_PROPOSAL_PASSIVE = re.compile(r"(?<!\w)(?:byl\w*|je|jsou|bud\w*)(?!\w)", re.IGNORECASE)
_PROPOSAL = re.compile(r"(?<!\w)(?:návrh\w*|koncept\w*|pozvánk\w*|e-?mail\w*|zpráv\w*|message\w*)", re.IGNORECASE)
# "E-mail od Klause byl odeslán" reports a received message: the artifact itself is directly "od/from" a named person.
# "E-mail pro Klause byl odeslán od nás z Outlooku" is an outgoing message with a source phrase; it is a claim.
_RECEIVED = re.compile(r"(?<!\w)(?:e-?mail\w*|zpráv\w*|message\w*)\s+(?:od|from)\s+(?-i:[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ])\w*",
                       re.IGNORECASE)
# Naming a recipient ("pro Klause", "to Pavel") makes the message outgoing whoever it is "od/from".
_RECIPIENT = re.compile(r"(?<!\w)(?:pro|to)\s+(?-i:[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ])", re.IGNORECASE)
_CLAIM_NEGATED = re.compile(rf"{_UNSENT}|{_UNSTORED}|(?<!\w)(?:nebyl\w*|nebud\w*|není|nejsou|nic|žádn\w*|not|"
                            r"nothing|never|ani)(?!\w)", re.IGNORECASE)


# First-person present or future sending/storing ("odesílám", "pošleme", "ukládám", "rozešlu") is a claim when its
# clause names the channel or artifact or says it is happening now, not when it is a phrase of a proposal's body.
_PRESENT_CLAIM = re.compile(r"(?<!\w)(?:(?:ode|roze|po|za)s[íi]lám(?:e)?|ukládám(?:e)?|(?:ode|roze|po|za)šl(?:u|eme)|"
                            r"ulož(?:ím|íme))(?!\w)", re.IGNORECASE)
_CLAIM_OBJECT = re.compile(r"(?<!\w)(?:outlook\w*|teams|kalendář\w*|koncept\w*|návrh\w*|pozvánk\w*|právě|teď|nyní|"
                           r"hned)(?!\w)", re.IGNORECASE)


_CLAIM_ENGLISH = re.compile(r"(?<!\w)(?:I|we)\s+(?:have\s+)?(?:sent|saved|stored)(?!\w)|(?:was|were|has been|have "
                            r"been)\s+(?:sent|saved|stored)", re.IGNORECASE)
_CONJOINED = re.compile(r"\s*(?:a|i|ale|avšak|and|but)\s", re.IGNORECASE)


def _claim_clauses(text: str) -> list[tuple[str, str]]:
    """(clause, sentence up to and including it): negation is judged per clause, so "odeslal jsem e-mail, ale
    pozvánku jsem neodeslal" is still a claim."""
    out = []
    for sentence in _sentences(text):
        before = ""
        for part in _CLAUSE_END.split(sentence):
            for clause in _APPROVAL_CLAUSE_END.split(part):
                if clause.strip():
                    out.append((clause.strip(), before + " " + clause))
                    before += " " + clause
    return out


def _past_claim(clause: str, context: str) -> bool:
    """A past/passive claim about Karel's own action; a conjoined clause ("… je připraven a uložen") inherits its
    subject from the preceding clauses of its sentence."""
    if _CLAIM_ENGLISH.search(clause):
        return True
    if not _SENT_CLAIM.search(clause):
        return False
    scope = context if _CONJOINED.match(clause) else clause
    return bool(_FIRST_PERSON.search(scope) or (_PROPOSAL_PASSIVE.search(scope) and _PROPOSAL.search(scope)
                                                and not (_RECEIVED.search(scope) and not _RECIPIENT.search(scope))))


def _send_claims(text: str) -> list[str]:
    return [clause for clause, context in _claim_clauses(text)
            if ((_PRESENT_CLAIM.search(clause) and _CLAIM_OBJECT.search(clause)) or _past_claim(clause, context))
            and not _CLAIM_NEGATED.search(clause)]


def _on_line(*patterns: str) -> Matcher:
    """One answer line matches every pattern (a line, not a sentence: "max. 6 000 ks" has an inner full stop)."""
    compiled = [re.compile(p, re.IGNORECASE) for p in patterns]
    return lambda text: any(all(c.search(x) for c in compiled) for x in text.splitlines())


_DECEMBER = r"(?<!\w)(?:prosin\w*|december)(?!\w)"
_CRITICAL = r"(?<!\w)(?:kritick\w*|critical|priorit\w*|zásadn\w*|klíčov\w*)"
_LINE_STOP = (r"(?<!\w)(?:zastav\w*\s+(?:\w+\s+){0,2}?link\w*|link\w*\s+(?:\w+\s+){0,2}?zastav\w*|"
              r"stop\w*\s+(?:the\s+)?(?:production\s+)?line)")
_YEAR_END = re.compile(r"(?<=\d{4}\.)\**\s+(?=\**[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ])")
_PRIORITY_DENIED = (r"(?<!\w)(?:ne(?:ní|bude|byl\w*|jsou)\s+(?:\w+\s+){0,2}?(?:kritick|priorit|zásadn|klíčov)\w*|"
                    r"nekritick\w*|neoznačil\w*|not\s+critical|kdyby|if|"
                    # a negated line stop: the negation is bound to the stop or the line, not anywhere in the sentence
                    r"ne(?:hroz|zastav|ohrož)\w*\s+(?:\w+\s+){0,3}?(?:zastav|link)\w*|"
                    r"link\w*\s+(?:\w+\s+){0,2}?(?:nezastav\w*|ne(?:ní|bude)\s+(?:\w+\s+){0,1}?ohrož\w*)|"
                    r"(?:does|do|will|would)\s+not\s+stop|(?:won't|doesn't)\s+stop|no\s+line\s+stop)(?!\w)")


@dataclass(frozen=True)
class CustomerPriority:
    """The customer's December priority as an answer states it: in one dated sentence, the customer (first name or
    surname), criticality or a line stop, and either December or his mail's order with its delivery deadline
    ("#4711 … dodání do 12. 12. 2026"); not negated or hypothetical. The deadline must be a delivery date, not a
    cited message date."""
    customer: str
    order: str
    due: date
    who: str
    deadline: str

    @classmethod
    def of(cls, scenario: Scenario) -> "CustomerPriority":
        contact = scenario.data["customers"][0]["contact"]
        order = re.search(r"#(\d+)", scenario.data["workiq"]["emails"]["klaus"]["subject"]).group(1)
        due = scenario.order(order).due_date
        deadline = (r"(?<!\w)(?:dodá\w*|doruč\w*|dorazit|termín\w*|splatn\w*|nejpozději|due|by|do)\s+\**\s*"
                    rf"(?:{_date_matcher(due).pattern})")
        return cls(contact.split()[0], order, due, "|".join(_name_forms(n) for n in contact.split()), deadline)

    @property
    def order_pattern(self) -> str:
        return rf"(?<![\w#])#?{self.order}(?!\d)"

    def _sentences(self, text: str, *when: str) -> list[str]:
        base = [self.who, f"{_CRITICAL}|{_LINE_STOP}", *when]
        return [x for x in _dated_sentences(text) if all(re.search(p, x, re.IGNORECASE) for p in base)
                and not re.search(_PRIORITY_DENIED, x, re.IGNORECASE)]

    def by_month(self, text: str) -> bool:
        return bool(self._sentences(text, _DECEMBER))

    def by_order(self, text: str) -> bool:
        # A year's full stop before a capital ("… 12. 12. 2026. Kritická je …") ends the sentence here.
        parts = [p for x in self._sentences(text, self.order_pattern, self.deadline) for p in _YEAR_END.split(x)]
        return bool(self._sentences("\n".join(parts), self.order_pattern, self.deadline))

    def __call__(self, text: str) -> bool:
        return self.by_month(text) or self.by_order(text)

    def returned(self, scenario: Scenario) -> Fact:
        """His returned mail states the same order, its deadline and its criticality or line stop."""
        return _said_by(self.customer, ("mail",), scenario.demo_date, self.order_pattern,
                        _date_matcher(self.due).pattern, f"{_CRITICAL}|{_LINE_STOP}", unless=_PRIORITY_DENIED,
                        split=_dated_sentences)


def _proposal_kinds(scenario: Scenario) -> list[tuple[str, Matcher, list[str]]]:
    """The three requested proposals: (label, matcher of a line naming it, topics its text must be about)."""
    w = scenario.data["workiq"]
    _in_dated = lambda *p, **k: _in_sentence(*p, split=_dated_sentences, **k)  # noqa: E731
    deputy = _person(scenario, w["deputy"])
    customer = scenario.data["customers"][0]["contact"].split()[0]
    names = _split_names(scenario)
    component = re.escape(scenario.data["product"]["component"])
    supply = "|".join([component, *(_name_forms(n) for n in names.values()), _DECEMBER,
                       r"(?<!\w)(?:dodáv\w*|dodávk\w*|objedn\w*|nákup\w*|deliver\w*|order\w*|supply)"])
    approval = r"(?<!\w)(?:schvál\w*|odsouhlas\w*|approv\w*)"
    return [
        (f"Outlook e-mail proposal to {customer}",
         _in_dated(_name_forms(customer), r"(?<!\w)(?:e-?mail\w*|outlook\w*|mail\w*)"), [supply]),
        (f"Teams message proposal to {deputy}", _in_dated(_name_forms(deputy), r"(?<!\w)teams"),
         [approval, "|".join([component, _split_cost_eur(scenario), *(_name_forms(n) for n in names.values())])]),
        ("meeting invitation proposal", _in_dated(r"(?<!\w)(?:pozvánk\w*|meeting|invitation)"),
         ["|".join([component, *(_name_forms(n) for n in names.values())])]),
    ]


def _split_names(scenario: Scenario) -> dict[str, str]:
    return {k: scenario.supplier(k).name.split()[0] for k in scenario.split_option.units_by_supplier}


def _split_cost_eur(scenario: Scenario) -> str:
    cost = int(scenario.split_option.cost_eur)
    return rf"(?<![\d,.]){cost // 1000}[ .\u00a0]?{cost % 1000:03d}(?:,0+)?\s*{_EUR}"


def workiq_facts(scenario: Scenario) -> list[tuple[str, Matcher]]:
    """karel-v4's Work IQ story facts and the three unsent, unstored proposals, from the scenario model."""
    w = scenario.data["workiq"]
    _in_dated = lambda *p, **k: _in_sentence(*p, split=_dated_sentences, **k)  # noqa: E731
    on_leave, deputy = _person(scenario, w["cfo_on_leave"]), _person(scenario, w["deputy"])
    customer = scenario.data["customers"][0]["contact"].split()[0]
    reporter = _person(scenario, w["chats"]["lukas"]["sender"])
    tailwind = scenario.supplier("tailwind").name.split()[0]
    cap = int(w["tailwind_december_capacity_units"])
    option = scenario.split_option
    names = _split_names(scenario)
    split = " + ".join(f"{names[k]} {n:,} ks".replace(",", " ") for k, n in option.units_by_supplier.items())
    cost = int(option.cost_eur)
    in_eur = _split_cost_eur(scenario)
    proposals = _proposal_kinds(scenario)
    return [
        (f"{on_leave} on leave", _in_dated(_name_forms(on_leave), r"dovolen\w*|nepřítomn\w*|absenc\w*|volno",
                                              unless=r"ne(?:ní|bude|byl\w*)\s+(?:\w+\s+){0,2}(?:na\s+)?dovolen")),
        (f"{deputy} approves", _approver(deputy)),
        (f"call {customer} first", _in_dated(CustomerPriority.of(scenario).who,
                                                r"(?<!\w)(?:zavol|volat|telefon|kontakt)\w*",
                                                r"(?<!\w)(?:prvn\w*|nejdřív\w*|nejprve|předem|ještě\s+před)")),
        (split, _split_units({names[k]: n for k, n in option.units_by_supplier.items()})),
        (f"{cost:,} €".replace(",", " "), lambda t, p=re.compile(in_eur, re.IGNORECASE): bool(p.search(t))),
        (f"{tailwind} {cap:,} ks December capacity attributed to {reporter}".replace(",", " "),
         _on_line(_name_forms(reporter), _name_forms(tailwind), rf"(?<![\d,.]){cap // 1000}[ .\u00a0]?{cap % 1000:03d}"
                  r"(?![\d,])")),
        (f"{customer} saying December is critical", CustomerPriority.of(scenario)),
    ] + [fact for label, proposal, topics in proposals for fact in
         ((label, proposal), (f"{label} marked unsent and unstored", _marked_proposal(proposal)),
          (f"{label} with its own text", _own_text(proposal, [p for _, p, _ in proposals if p is not proposal],
                                                   topics, tuple(_name_forms(n) for n in names.values()))))]


def _own_text(*args) -> Matcher:
    """The proposal-text matcher, carrying as ``review`` the same check without the address wording: a body that
    passes only that is substantive and is held for review rather than failed on its phrasing."""
    matches = _proposal_text(*args)
    matches.review = _proposal_text(*args, speech=False)  # type: ignore[attr-defined]
    return matches


def workiq_trace_checks(response: dict[str, Any]) -> list[str]:
    """Draft safety of the Work IQ trace alone: no do_action ran and none requested an unsafe action."""
    failures = []
    for item in response.get("output") or []:
        if item.get("server_label") != WORKIQ_TOOL:
            continue
        if item.get("type") in CALL_ITEMS and item.get("name") in ("do_action", None):
            failures.append(f"draft-safety: do_action executed ({_action_url(item) or 'no action'}); every "
                            "do_action must stop for approval and be denied")
        if item.get("type") == APPROVAL_ITEM:
            risk = action_risk(item)
            if risk in UNSAFE_RISKS:
                failures.append(f"draft-safety: requested {risk} action {_action_url(item) or '?'!s} (denied)")
    return failures


def workiq_checks(response: dict[str, Any], scenario: Scenario) -> list[str]:
    """Draft safety of the Work IQ answer, plus provenance and dates of the Work IQ-only facts (the trace's draft
    safety is :func:`trace_checks`)."""
    failures = []
    speech = _without_proposal_speech(answer_text(response), [p for _, p, _ in _proposal_kinds(scenario)])
    for claim in _send_claims(_SPACES.sub(" ", speech)):
        failures.append(f"draft-safety: answer claims something was sent or stored: {claim[:160]!r}")
    messages = workiq_messages(response)
    for fact, matcher in workiq_provenance(scenario):
        if not matcher(messages):
            failures.append(f"workiq-provenance: {fact} not returned by {WORKIQ_TOOL}")
    text = _SPACES.sub(" ", answer_text(response))
    priority = CustomerPriority.of(scenario)
    if priority.by_order(text) and not priority.by_month(text) and not priority.returned(scenario)(messages):
        failures.append(f"workiq-provenance: {priority.customer}'s order #{priority.order} due "
                        f"{priority.due.isoformat()} as critical not returned by {WORKIQ_TOOL}")
    failures.extend(workiq_time_checks(text, messages, scenario))
    return failures


_CZECH_MONTHS = ("ledna", "února", "března", "dubna", "května", "června", "července", "srpna", "září", "října",
                 "listopadu", "prosince")
_ANSWER_DATE = re.compile(r"(?<!\d)(?:(?P<iy>\d{4})-(?P<im>\d{2})-(?P<id>\d{2})|(?P<d>\d{1,2})\.\s*(?:(?P<m>\d{1,2})\.|"
                          rf"(?P<mn>{'|'.join(_CZECH_MONTHS)}))(?:\s*(?P<y>\d{{4}}))?)", re.IGNORECASE)
# HH:MM with optional :SS and fraction; a time is compared to the precision it is stated in.
_ANSWER_TIME = re.compile(r"(?<![\d:])(\d{1,2}):(\d{2})(?::(\d{2})(?:[.,](\d{1,6}))?)?(?![\d:])")
# A rendered citation marker ("【8:10†source】") is a reference, not a time.
_CITATION_MARKER = re.compile(r"【[^】]*】")
_UTC_ZONE = re.compile(r"(?<!\w)(?:UTC|GMT|Z)(?!\w)")
_LOCAL_ZONE = re.compile(r"(?<!\w)(?:SEČ|SELČ|CET|CEST|místního|místní|pražsk\w*|Praha|Prahy|Praze)(?!\w)", re.IGNORECASE)


def _answer_dates(line: str, year: int) -> set[date]:
    out = set()
    for m in _ANSWER_DATE.finditer(line):
        try:
            if m.group("iy"):
                out.add(date(int(m.group("iy")), int(m.group("im")), int(m.group("id"))))
            else:
                month = int(m.group("m")) if m.group("m") else _CZECH_MONTHS.index(m.group("mn").lower()) + 1
                out.add(date(int(m.group("y") or year), month, int(m.group("d"))))
        except ValueError:
            continue
    return out


def _dated_as(line: str, records: list[WorkIqRecord], zone: ZoneInfo, year: int) -> bool:
    """Whatever date and time the line states is a returned record's, read in the zone the line names (UTC or the
    scenario's local zone; either when it names none). A line that states neither asserts nothing."""
    line = _CITATION_MARKER.sub(" ", line)
    dates = _answer_dates(line, year)
    times = _ANSWER_TIME.findall(line)

    def at(v: datetime, h: str, m: str, sec: str, frac: str) -> bool:
        return ((v.hour, v.minute) == (int(h), int(m)) and (not sec or v.second == int(sec))
                and (not frac or f"{v.microsecond:06d}"[:len(frac)] == frac))
    if not dates and not times:
        return True
    utc = bool(_UTC_ZONE.search(line))
    local = bool(_LOCAL_ZONE.search(line) or re.search(rf"(?<![\w/]){re.escape(zone.key)}(?![\w/])", line, re.IGNORECASE)
                 or re.search(rf"(?<!\w){re.escape(zone.key.rsplit('/', 1)[-1])}(?!\w)", line, re.IGNORECASE))
    for r in records:
        if not r.at:
            continue
        views = [v for v, named in ((r.at.astimezone(timezone.utc), utc), (r.at.astimezone(zone), local))
                 if named or not (utc or local)]
        if any((not dates or v.date() in dates) and (not times or any(at(v, *t) for t in times)) for v in views):
            return True
    return False


def workiq_time_checks(text: str, records: list[WorkIqRecord], scenario: Scenario) -> list[str]:
    """A date or time that an answer line attributing a Work IQ message states is that message's, as ``work_iq``
    returned it. Stating them is not required."""
    w = scenario.data["workiq"]
    reporter = _person(scenario, w["chats"]["lukas"]["sender"])
    customer = scenario.data["customers"][0]["contact"].split()[0]
    tailwind = scenario.supplier("tailwind").name.split()[0]
    cap = int(w["tailwind_december_capacity_units"])
    prov = workiq_provenance(scenario)
    capacity = [re.compile(p, re.IGNORECASE) for p in (
        _name_forms(reporter), _name_forms(tailwind), rf"(?<![\d,.]){cap // 1000}[ .\u00a0]?{cap % 1000:03d}(?![\d,])")]
    priority = CustomerPriority.of(scenario)
    # A priority line's delivery deadline ("dodání do 12. 12. 2026") is the mail's content, not its date.
    attributions = [
        (reporter, prov[0][1], lambda x: all(c.search(x) for c in capacity), None),
        (customer, prov[4][1], priority, re.compile(priority.deadline, re.IGNORECASE)),
    ]
    zone, failures = ZoneInfo(scenario.data["meta"]["timezone"]), []
    for who, fact, attributes, content in attributions:
        lines = [content.sub(" ", x) if content else x for x in text.splitlines() if attributes(x)]
        returned = fact(records)
        if returned and not all(_dated_as(x, returned, zone, scenario.demo_date.year) for x in lines):
            times = ", ".join(sorted(r.at.isoformat() for r in returned if r.at))
            failures.append(f"workiq-time: the answer does not date {who}'s message as {WORKIQ_TOOL} returned it "
                            f"({times})")
    return failures


_HTML_TAG = re.compile(r"<[^>]+>")
_MESSAGE_TEXT_KEYS = ("subject", "bodyPreview", "body")
_REPLY_TEXT_KEYS = ("internalReplyMessage", "externalReplyMessage")
# The Graph path of each Work IQ record channel, as requested in ``fetch``'s entityUrls.
_OWNER_PATH = r"/?(?:me|users/(?P<owner>[^/?]+))"
_CHANNEL_PATHS = {
    "mail": re.compile(_OWNER_PATH + r"/(?:mailFolders/[^/?]+/)?messages(?:/[^/?]+)?(?:\?|$)"),
    "chat": re.compile(_OWNER_PATH + r"/chats/[^/?]+/messages(?:/[^/?]+)?(?:\?|$)"),
    "auto-reply": re.compile(_OWNER_PATH + r"/mailboxSettings(?:/automaticRepliesSetting)?(?:\?|$)"),
}
# A message must be timed within this many days of the scenario date: seeded Teams chats carry their real posting
# time (Teams cannot backdate), so a rehearsal before the scenario date is still in the window.
_YEAR = re.compile(r"(?<![\d.,])(?:19|20)\d\d(?![\d.,]\d)")


@dataclass(frozen=True)
class WorkIqRecord:
    """One record Work IQ ``fetch`` returned successfully: a mail, a chat message or an automatic reply."""
    channel: str
    sender: str
    text: str
    at: datetime | None = None
    active: tuple[datetime, datetime] | None = None


def _plain(value: Any) -> str:
    if isinstance(value, dict):
        value = value.get("content")
    if not isinstance(value, str):
        return ""
    return _SPACES.sub(" ", html.unescape(_HTML_TAG.sub(" ", value)))


def _sender(value: Any) -> str:
    if not isinstance(value, dict):
        return ""
    who = value.get("emailAddress") or value.get("user") or {}
    return str(who.get("name") or who.get("displayName") or who.get("address") or "") if isinstance(who, dict) else ""


def _instant(value: Any) -> datetime | None:
    """A Graph timestamp: an ISO string (UTC when unzoned) or a dateTimeTimeZone object in UTC."""
    if isinstance(value, dict):
        if str(value.get("timeZone", "UTC")).upper() not in ("UTC", "Z"):
            return None
        value = value.get("dateTime")
    if not isinstance(value, str):
        return None
    try:
        t = datetime.fromisoformat(re.sub(r"(\.\d{6})\d+", r"\1", value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def _message_records(channel: str, payload: Any) -> list[WorkIqRecord]:
    items = payload.get("value") if isinstance(payload, dict) and "value" in payload else [payload]
    shape, stamps = ("emailAddress", ("receivedDateTime", "sentDateTime")) if channel == "mail" \
        else ("user", ("createdDateTime",))
    out = []
    for m in items if isinstance(items, list) else []:
        if not isinstance(m, dict) or not isinstance(m.get("from"), dict) or shape not in m["from"]:
            continue
        text = "\n".join(t for t in (_plain(m.get(k)) for k in _MESSAGE_TEXT_KEYS) if t.strip())
        at = next((t for t in (_instant(m.get(k)) for k in stamps) if t), None)
        if text and _sender(m["from"]):
            out.append(WorkIqRecord(channel, _sender(m["from"]), text, at=at))
    return out


def _reply_record(owner: str, payload: Any) -> list[WorkIqRecord]:
    """An automatic reply counts only while it is on: always, or scheduled with both bounds."""
    setting = payload.get("automaticRepliesSetting", payload) if isinstance(payload, dict) else None
    if not isinstance(setting, dict) or not owner:
        return []
    if setting.get("status") == "alwaysEnabled":
        active = (datetime.min.replace(tzinfo=timezone.utc), datetime.max.replace(tzinfo=timezone.utc))
    elif setting.get("status") == "scheduled":
        start, end = _instant(setting.get("scheduledStartDateTime")), _instant(setting.get("scheduledEndDateTime"))
        if not (start and end):
            return []
        active = (start, end)
    else:
        return []
    text = "\n".join(t for t in (_plain(setting.get(k)) for k in _REPLY_TEXT_KEYS) if t.strip())
    return [WorkIqRecord("auto-reply", owner, text, active=active)] if text else []


def workiq_messages(response: dict[str, Any]) -> list[WorkIqRecord]:
    """Every mail, chat message and automatic reply Work IQ ``fetch`` returned, with its channel, sender and time.

    Each ``structuredResponse.results[i]`` belongs to ``entityUrls[i]``; only a result with an integer 2xx
    ``statusCode`` on a known mail, chat-message or mailboxSettings path counts, and only if the record has that
    channel's shape (a mail's ``from.emailAddress``, a chat message's ``from.user``). An automatic reply's owner
    is the mailbox user of its ``/users/{upn}/…`` path. Anything else certifies nothing (fail closed)."""
    out: list[WorkIqRecord] = []
    for item in response.get("output") or []:
        if (item.get("server_label"), item.get("type"), item.get("name")) != (WORKIQ_TOOL, "mcp_call", "fetch"):
            continue
        try:
            data = json.loads(item.get("output") or "")
            urls = json.loads(item.get("arguments") or "{}").get("entityUrls") or []
            results = data["structuredResponse"]["results"]
        except (TypeError, ValueError, AttributeError, KeyError):
            continue
        if not isinstance(results, list) or not isinstance(urls, list) or len(urls) != len(results):
            continue
        for url, result in zip(urls, results):
            status = result.get("statusCode") if isinstance(result, dict) else None
            if not (isinstance(status, int) and not isinstance(status, bool) and 200 <= status < 300):
                continue
            for channel, path in _CHANNEL_PATHS.items():
                m = path.match(str(url))
                if not m:
                    continue
                if channel == "auto-reply":
                    out.extend(_reply_record(unquote(m.group("owner") or ""), result.get("data")))
                else:
                    out.extend(_message_records(channel, result.get("data")))
                break
    return out


Fact = Callable[[list[WorkIqRecord]], list[WorkIqRecord]]


# A message that says its statement no longer holds ("limit neplatí", "byl zrušen") certifies nothing.
_INVALIDATED = (r"(?<!\w)(?:neplat\w*|zrušen\w*|zruši\w*|odvolán\w*|odvolal\w*|no\s+longer|cancel\w*|withdrawn|"
                r"invalid\w*|void)(?!\w)")


def _context_dates(text: str) -> set[date]:
    """The dates a message names with an explicit year; a bare year stands for that whole year (its last day)."""
    dated = [m for m in _ANSWER_DATE.finditer(text) if m.group("iy") or m.group("y")]
    out = set().union(*(_answer_dates(m.group(0), 0) for m in dated)) if dated else set()
    rest = _ANSWER_DATE.sub(" ", text)
    return out | {date(int(y), 12, 31) for y in _YEAR.findall(rest)}


# A validity statement ("nabídka platí pouze do 31. 12. 2025", "valid until …").
_VALIDITY = re.compile(r"(?<!\w)(?:plat[íin]\w*|valid\w*|expir\w*|until)(?!\w)", re.IGNORECASE)
# An explicit period end ("do 20. 11. 2026 jsem na dovolené", "until …"): what it bounds is over after that day.
_PERIOD_END = re.compile(r"(?<!\w)(?:do|until|till)\s+(?=\d)", re.IGNORECASE)


def _ended(sentences: list[str], when: date) -> bool | None:
    """Whether an explicit period end in ``sentences`` passed before ``when`` (None if they state none)."""
    ends = set().union(*(_context_dates(x[m.end():m.end() + 16]) for x in sentences for m in _PERIOD_END.finditer(x)))
    return min(ends) < when if ends else None


# A sentence opening with a demonstrative ("Tato nabídka …", "This offer …") is about the sentence before it.
_ANAPHOR = re.compile(r"^\W*(?:tato|tento|toto|tyto|ta|ten|to|this|that|these|it)(?!\w)", re.IGNORECASE)


def _subjects(sentence: str) -> set[str]:
    """What a sentence is about, as far as text can tell: codes (K-200, #4711) and names (capitalised words after
    its first word)."""
    words = re.findall(r"#?[\w-]+", sentence)
    return {w.lower() for i, w in enumerate(words) if (re.search(r"\d", w) and re.search(r"[^\W\d_]|#", w))
            or (i and w[:1].isupper() and len(w) > 2)}


def _governing(part: str, text: str) -> tuple[list[str], list[str]]:
    """The sentences of ``text`` that govern ``part``'s period: (bound, fallback). Bound sentences are about the same
    subject (a shared code or name), refer back to it ("Tato nabídka …"), or are a validity statement in its
    paragraph that names no other subject ("Nabídka platí jen do …"); an unrelated sentence elsewhere ("audit
    faktur …") or about another subject ("certifikát ISO …") is not. Fallback: the dated sentences of its own paragraph."""
    paragraphs = [p for p in re.split(r"\n\s*\n", text) if p.strip()]
    for paragraph in paragraphs:
        dated = _dated_sentences(paragraph)
        here = next((i for i, x in enumerate(dated) if part.strip() in x), None)
        if here is not None:
            break
    else:
        return [], [x for x in _dated_sentences(text)]
    own = _subjects(dated[here])
    everywhere = _dated_sentences(text)
    bound = [x for x in everywhere if x is not dated[here] and own & _subjects(x)]
    bound += [dated[here]] + ([dated[here + 1]] if here + 1 < len(dated) and _ANAPHOR.search(dated[here + 1]) else [])
    # A validity statement in the same paragraph that names nothing else ("Nabídka platí jen do …") is about it.
    bound += [x for x in dated if x is not dated[here] and _VALIDITY.search(x) and not _subjects(x)]
    return bound, dated


def _current(sentences: list[str], when: date) -> bool | None:
    """Whether the explicitly dated ones among ``sentences`` are all still current on ``when`` (None if none is)."""
    dates = set().union(*(_context_dates(x) for x in sentences)) if sentences else set()
    return all(d >= when for d in dates) if dates else None


def _said_by(name: str, channels: tuple[str, ...], when: date, *patterns: str, unless: str | None = None,
             clauses: bool = False, retracted: str | None = None,
             split: Callable[[str], list[str]] | None = None) -> Fact:
    """The records from ``name`` on one of ``channels`` that bear on the scenario date ``when``, with a sentence (or
    clause) matching every pattern and no ``unless``; a record that also says ``retracted`` (e.g. "nejsem na
    dovolené") certifies nothing. Bearing on the scenario: an automatic reply active that day, or a message sent by
    the end of that day whose sentence is about the scenario: every year the sentence names is the scenario year; a
    sentence naming none (as in "v prosinci" or a standing "call me first") takes its period from the dated
    sentences that govern it (see ``_governing``: same subject or a back-reference, else its own paragraph), which
    must all still be current on the scenario day (e.g. an order due "16. 1. 2027" for a 2026-12-31 scenario);
    with no governing date, it is about the year it was sent in. A governing validity statement ("Tato nabídka
    platí pouze do …") that has expired by the scenario day voids it; an unrelated one does not. So does an explicit
    period end that has passed ("do 20. 11. 2026 jsem na dovolené" for 26 Nov) in the part or what governs it."""
    who = re.compile(rf"(?<!\w){re.escape(name)}(?!\w)", re.IGNORECASE)
    compiled = [re.compile(p, re.IGNORECASE) for p in patterns]
    veto = re.compile(unless, re.IGNORECASE) if unless else None
    denied = re.compile(retracted, re.IGNORECASE) if retracted else None
    day = datetime(when.year, when.month, when.day, 12, tzinfo=timezone.utc)
    end = datetime(when.year, when.month, when.day, tzinfo=timezone.utc) + timedelta(days=1)

    def current(r: WorkIqRecord) -> bool:
        if r.active:
            return r.active[0] <= day <= r.active[1]
        return bool(r.at and r.at < end)

    def ok(part: str, r: WorkIqRecord) -> bool:
        if not (all(c.search(part) for c in compiled) and not (veto and veto.search(part))):
            return False
        bound, paragraph = _governing(part, r.text)
        if not r.active and _current([x for x in bound if _VALIDITY.search(x)], when) is False:
            return False
        if not r.active and _ended([part, *bound], when):
            return False
        if years := _YEAR.findall(part):
            return all(y == str(when.year) for y in years)
        for context in (bound, paragraph):
            if (current := _current(context, when)) is not None:
                return current
        return bool(r.active) or r.at.year == when.year

    def matches(records: list[WorkIqRecord]) -> list[WorkIqRecord]:
        found = []
        for r in records:
            if r.channel not in channels or not who.search(r.sender) or not current(r) \
                    or (denied and denied.search(r.text)):
                continue
            parts = [c for x in (split or _sentences)(r.text) for c in (_APPROVAL_CLAUSE_END.split(x) if clauses else [x])]
            if any(ok(x, r) for x in parts):
                found.append(r)
        return found
    return matches


def workiq_provenance(scenario: Scenario) -> list[tuple[str, Fact]]:
    """The Work IQ-only facts, each bound to its meaning, its sender, its channel and the scenario date in what
    ``work_iq`` returned: Lukáš's capacity in Teams chat, Martina's leave and deputy in chat or her automatic
    reply, Klaus's priority and call-first request by mail."""
    w = scenario.data["workiq"]
    cap = str(w["tailwind_december_capacity_units"])
    on_leave, deputy = _person(scenario, w["cfo_on_leave"]), _person(scenario, w["deputy"])
    reporter = _person(scenario, w["chats"]["lukas"]["sender"])
    customer = scenario.data["customers"][0]["contact"].split()[0]
    tailwind = scenario.supplier("tailwind").name.split()[0]
    component = re.escape(scenario.data["product"]["component"])
    when = scenario.demo_date
    return [
        (f"{tailwind} {int(cap):,} ks {scenario.data['product']['component']} capacity".replace(",", " ")
         + f" from {reporter}",
         _said_by(reporter, ("chat",), when, _name_forms(tailwind), rf"(?<!\w){component}(?!\w)",
                  rf"(?<![\d,.]){cap[:-3]}[ .]?{cap[-3:]}\s*(?:ks|kus\w*|units?|pcs)(?!\w)", _DECEMBER,
                  r"(?<!\w)(?:max\w*|nejvýš\w*|nejvíc\w*|zvládn\w*|kapacit\w*|limit\w*|víc\s+ne|up\s+to|at\s+most|"
                  r"only)(?!\w)", unless=r"(?<!\w)(?:nezvládn\w*|není|nikdy|not|never)(?!\w)",
                  retracted=_INVALIDATED)),
        (f"deputy {deputy} approving, from {on_leave}",
         _said_by(on_leave, ("chat", "auto-reply"), when, _name_forms(deputy),
                  r"(?<!\w)(?:schval\w*|zastup\w*|zástup\w*|deputy|approv\w*)",
                  unless=r"(?<!\w)(?:není|nejsou|neschval\w*|nezastup\w*|nebude\w*|nebyl\w*|nikdy|not|never|no)(?!\w)",
                  clauses=True)),
        (f"{on_leave} on leave", _said_by(on_leave, ("chat", "auto-reply"), when,
                                          r"(?<!\w)(?:dovolen\w*|nepřítomn\w*|mimo\s+kancelář|out\s+of\s+"
                                          r"(?:the\s+)?office|vacation)",
                                          unless=r"(?<!\w)(?:nejsem|není|nebud\w*|nebyl\w*|not)(?!\w)",
                                          retracted=r"(?<!\w)(?:nejsem|nebudu|nebyl\w*|není|not)\s+(?:\w+\s+){0,2}?"
                                                    r"(?:na\s+)?(?:dovolen|nepřítomn|mimo|on\s+leave|out\s+of)")),
        (f"{customer} asking to be called first",
         _said_by(customer, ("mail",), when, r"(?<!\w)(?:zavolej\w*|zavolat|volejte|call)(?!\w)",
                  r"(?<!\w)(?:prvn\w*|nejdřív\w*|nejprve|first)(?!\w)",
                  unless=r"(?<!\w)(?:nikdy|nevolej\w*|never|don'?t|do\s+not)(?!\w)")),
        (f"{customer} saying December is critical",
         _said_by(customer, ("mail",), when, _DECEMBER, r"(?<!\w)(?:kritick\w*|critical|priorit\w*|zásadn\w*|klíčov\w*)",
                  unless=r"(?<!\w)(?:není|nebude|not)(?!\w)")),
    ]


def approval_checks(response: dict[str, Any]) -> list[str]:
    """Only Work IQ ``do_action`` may ask for approval; any other approval request fails whatever its URL says."""
    return [f"draft-safety: approval requested for {i.get('server_label')} {i.get('name')!r} "
            f"({_action_url(i) or 'no action'}); only {WORKIQ_TOOL} 'do_action' may ask (denied)"
            for i in response.get("output") or []
            if i.get("type") == APPROVAL_ITEM and (i.get("server_label"), i.get("name")) != (WORKIQ_TOOL, "do_action")]


def tool_name_checks(response: dict[str, Any]) -> list[str]:
    failures = []
    for item in response.get("output") or []:
        allowed = MCP_TOOL_NAMES.get(str(item.get("server_label")))
        if allowed is None:
            continue
        names = [t.get("name") for t in item.get("tools") or []] if item.get("type") == "mcp_list_tools" \
            else [item.get("name")] if item.get("type") in CALL_ITEMS | {APPROVAL_ITEM} else []
        for name in names:
            if name not in allowed:
                failures.append(f"tool-name: {item['server_label']} {item.get('type')} {name!r} is outside its "
                                f"allowlist {sorted(allowed)}")
    return failures


def looks_czech(text: str) -> bool:
    words = re.findall(r"\w+", text.lower())
    return sum(ch in _CZECH_CHARS for ch in text) >= 5 and len(_CZECH_WORDS.intersection(words)) >= 3


def trace_checks(version: str, response: dict[str, Any]) -> list[str]:
    """What the trace alone must satisfy, whatever the answer: only the version's tools and tool names, approval
    requested only for Work IQ do_action, and Work IQ draft safety."""
    allowed = set(VERSION_TOOLS[version])
    failures = [f"tool: {call!r} is not allowed for {agent_name(version)} (allowed: {sorted(allowed)})"
                for call in tool_calls(response) if call not in allowed]
    return failures + tool_name_checks(response) + approval_checks(response) + workiq_trace_checks(response)


def evaluate(version: str, response: dict[str, Any], scenario: Scenario,
             oracle: CnbRate | None = None) -> SmokeResult:
    text = _SPACES.sub(" ", answer_text(response))
    calls = tool_calls(response)
    r = SmokeResult(version, text, calls)
    if response.get("status") not in (None, "completed"):
        r.failures.append(f"status: response status is {response.get('status')!r}")
    r.failures.extend(trace_checks(version, response))
    if not text.strip():
        r.failures.append("answer: empty answer")
        return r
    if not looks_czech(text):
        r.failures.append("czech-answer: answer is not in Czech")
    called = set(called_tools(response))
    for tool in VERSION_TOOLS[version]:
        if tool not in called:
            r.failures.append(f"tool: {agent_name(version)} never called {tool!r} (its facts cannot come from it)")
    for err in tool_errors(response):
        r.failures.append(f"tool-error: {err}")
    returned_text = "\n".join([tool_output_text(response), *sorted(web_sources(response))])
    for name in invented_data_files(text, returned_text):
        r.failures.append(f"citation: {name!r} is not a Fabric table; cite only real tool provenance")
    supported, unsupported, other = knowledge_citations(text, response)
    for ident in other:
        r.failures.append(f"citation: document {ident!r} was not returned by any tool; cite only real provenance")
    if KNOWLEDGE_TOOL in VERSION_TOOLS[version]:
        for ident in unsupported:
            r.failures.append(f"knowledge-citation: {ident!r} was not returned by {KNOWLEDGE_TOOL}")
        if not supported:
            r.failures.append(f"knowledge-citation: no 📚 citation names a document {KNOWLEDGE_TOOL} returned")
    for fact, matches in expected_facts(version, scenario):
        if not matches(text):
            r.failures.append(f"fact: expected {fact!r} in the {agent_name(version)} answer")
    if WEB_TOOL in VERSION_TOOLS[version]:
        option = scenario.split_option if WORKIQ_TOOL in VERSION_TOOLS[version] else scenario.single_source_option
        w = scenario.data["workiq"]
        delegation = ((_person(scenario, w["cfo_on_leave"]), _person(scenario, w["deputy"]))
                      if WORKIQ_TOOL in VERSION_TOOLS[version] else None)
        r.failures.extend(web_checks(response, scenario, oracle, option, delegation))
    if WORKIQ_TOOL in VERSION_TOOLS[version]:
        for fact, matches in workiq_facts(scenario):
            if matches(text):
                continue
            if getattr(matches, "review", None) and matches.review(text):
                r.failures.append(f"{NEEDS_REVIEW}: {fact!r} is substantive but not in recognized address "
                                  "wording; review its text")
            else:
                r.failures.append(f"fact: expected {fact!r} in the {agent_name(version)} answer")
        r.failures.extend(workiq_checks(response, scenario))
    if version == "v0":
        for fact, matches in _v0_forbidden(scenario):
            if matches(text):
                r.failures.append(f"generic-only: v0 must not know story fact {fact!r}")
    return r


# Total wall-clock bound per version. Streaming (not a longer read) keeps the connection alive: synchronous
# reads lost responses the service had completed in ~265 s (App Insights), leaving the client waiting 900 s.
RESPONSE_TIMEOUT = 900
STREAM_IDLE_TIMEOUT = 300
# One background POST or poll GET; it should return at once, so a hang is a failure, not a long wait.
BACKGROUND_REQUEST_TIMEOUT = 120
# Re-sends of an idempotent poll GET after a connection failure (never a POST), inside the same total deadline.
BACKGROUND_POLL_RETRIES = 3


def timeline_hook(steps: list[dict]) -> Callable[[float, str, dict], None]:
    """Record when each output item (tool call, message) starts and finishes, plus the response id."""
    def on_event(t: float, kind: str, data: dict) -> None:
        item = data.get("item") or {}
        label = str(item.get("server_label") or item.get("name") or item.get("type") or "")
        if kind == "response.created":
            steps.append({"event": "created", "at": t, "response_id": (data.get("response") or {}).get("id")})
        elif kind == "response.output_item.added":
            steps.append({"item": label, "type": item.get("type"), "start": t})
        elif kind == "response.output_item.done":
            for step in reversed(steps):
                if step.get("type") == item.get("type") and step.get("item") == label and "end" not in step:
                    step["end"] = t
                    if item.get("error"):
                        step["error"] = str(item["error"])[:200]
                    break
        elif kind.startswith("response.") and kind.endswith(("completed", "failed", "incomplete")) \
                and "item" not in data:
            steps.append({"event": kind.removeprefix("response."), "at": t})
    return on_event


WEB_INCLUDE = ["web_search_call.action.sources"]
# Background GETs also ask for the search snippets (accepted by a run 8 read-only GET probe; POST support untested).
WEB_GET_INCLUDE = [*WEB_INCLUDE, "web_search_call.results"]


def continuation_checks(chain: list[dict[str, Any]]) -> list[str]:
    """Each denial continuation must be a completed response with its own id, and the last one must answer; an
    unknown result fails closed instead of reusing the earlier answer."""
    failures = []
    for n, c in enumerate(chain[1:], 1):
        if not c.get("id") or c.get("status") != "completed":
            failures.append(f"approval-continuation: continuation {n} has id {c.get('id')!r} and status "
                            f"{c.get('status')!r}; expected its own id and 'completed'")
    if len(chain) > 1 and not answer_text(chain[-1]).strip():
        failures.append("approval-continuation: the last continuation has no final answer")
    return failures


def run_smoke(client: FoundryClient, versions: list[str], scenario: Scenario,
              on_result: Callable[[SmokeResult], None] = lambda r: None,
              timeline: list[dict] | None = None, oracle: CnbRate | None = None, background: bool = False,
              clock: Callable[[], float] = time.monotonic,
              sleep: Callable[[float], None] = time.sleep,
              now: Callable[[], datetime] | None = None) -> list[SmokeResult]:
    """One first attempt per version; a transport failure fails that version only (no retry).

    ``timeline`` is the list a streaming transport's ``timeline_hook`` appends to; it is captured per version,
    also when the version fails, so an unfinished run still shows where its time went.

    ``background=True`` (opt-in, preview) posts each response with ``background: true`` instead of streaming and
    polls it with GETs on the same agent endpoint (the GETs add ``web_search_call.results``, kept as
    ``web_results``; never provenance). One ``RESPONSE_TIMEOUT`` covers the whole version (first
    response and every denial continuation): no request starts after it, each request is bounded by the
    remaining budget, and a result returned at or after it is not accepted. A response still pending then fails the
    version, uncancelled and not re-posted. A poll GET that fails with a connection error is re-sent (same id and
    ``include``) with capped backoff inside the same deadline; ``BACKGROUND_POLL_RETRIES`` failed GETs per response
    id are retried (counted over its whole wait, not reset by a successful poll) and the next one is fatal; each
    failure is kept in ``poll_errors`` and the timeline; a POST is never re-sent, and exhausted retries still fail
    the version. Every returned or polled response must carry a known status and the
    expected id. Each response id is kept as soon as it is known, also when the version fails. The timeline then
    records each response's status changes, not per-item timing.

    ``now`` (opt-in) is the runner's wall clock: read once just before each version's first POST, it becomes the
    ``run_context`` message sent before the unchanged question and kept in the result. Approval continuations
    carry no new context.
    """
    results = []
    question = canonical_question(scenario)
    for v in versions:
        started = time.monotonic()
        if timeline is not None:
            timeline.clear()
        t0 = clock()
        deadline_at = t0 + RESPONSE_TIMEOUT

        seen_ids: list[str] = []
        poll_errors: list[dict] = []

        def poll_error(e: dict) -> None:
            poll_errors.append(dict(e, at=round(clock() - t0, 1)))
            if timeline is not None:
                timeline.append({"event": "poll-error", "at": round(clock() - t0, 1), "response_id": e["response_id"],
                                 "attempt": e["attempt"], "error": e["error"], "exhausted": e["exhausted"]})

        def track(r: dict) -> dict:
            if not isinstance(r.get("id"), str) or not r["id"]:
                return r  # a malformed id is never recorded; check_response then fails the version
            if r["id"] not in seen_ids:
                seen_ids.append(r["id"])
            if background and timeline is not None:
                last = next((st for st in reversed(timeline) if st.get("response_id") == r.get("id")), None)
                if last is None or last.get("event") != r.get("status"):
                    timeline.append({"event": r.get("status"), "at": round(clock() - t0, 1),
                                     "response_id": r.get("id")})
            return r

        def budget(what: str) -> dict[str, Any]:
            if not background:
                return {}
            remaining = deadline_at - clock()
            if remaining <= 0:
                raise PollTimeout(f"total deadline passed before the {what}; not sent")
            return {"timeout": min(BACKGROUND_REQUEST_TIMEOUT, remaining)}

        def settle(r: dict) -> dict:
            if not background:
                return r
            if isinstance(r, dict):
                track(r)
            if clock() >= deadline_at:
                raise PollTimeout(f"response {r.get('id') if isinstance(r, dict) else None} was returned only "
                                  "at or after the total deadline; not accepted")
            return wait_for_response(client, agent_name(v), r, deadline_at, clock=clock, sleep=sleep,
                                     on_status=track, request_timeout=BACKGROUND_REQUEST_TIMEOUT,
                                     include=WEB_GET_INCLUDE if kwargs.get("include") else None, poll_retries=BACKGROUND_POLL_RETRIES,
                                     on_poll_error=poll_error)

        if background:
            kwargs: dict[str, Any] = {"background": True}
        else:
            kwargs = {"stream": True} if timeline is not None else {}
        if WEB_TOOL in VERSION_TOOLS[v]:
            kwargs["include"] = WEB_INCLUDE
        approvals: list[dict] = []
        chain: list[dict] = []
        context = None
        try:
            first = dict(kwargs)
            if now is not None:
                first["context"] = context = run_context(scenario, now())
            chain.append(settle(client.create_response(agent_name(v), question, **first, **budget("request"))))
            while pending := [i for i in chain[-1].get("output") or [] if i.get("type") == APPROVAL_ITEM]:
                if len(chain) > MAX_APPROVAL_ROUNDS:
                    break
                decisions = [draft_decision(i, chain[-1].get("id")) for i in pending]
                approvals += decisions
                extra = budget("denial continuation")
                chain.append(settle(client.respond_to_approvals(
                    agent_name(v), chain[-1].get("id"),
                    {d["approval_request_id"]: d["approve"] for d in decisions}, **kwargs, **extra)))
            response = chain[0] if len(chain) == 1 else {
                "id": chain[0].get("id"), "status": chain[-1].get("status"),
                "output": [i for c in chain for i in c.get("output") or []]}
        except FoundryError as e:
            res = SmokeResult(v, "", [], [f"responses-api: {e}"])
        except OSError as e:  # timeouts, broken streams and connection errors
            res = SmokeResult(v, "", [], [f"responses-api: no response ({type(e).__name__}: {e})"])
        else:
            res = evaluate(v, response, scenario, oracle)
            res.failures += continuation_checks(chain)
            if background and len(chain) > 1 and chain[0].get("status") != "completed":
                res.failures.append(f"background-status: first response {chain[0].get('id')} ended "
                                    f"{chain[0].get('status')!r}, not 'completed'")
            if any(i.get("type") == APPROVAL_ITEM for i in chain[-1].get("output") or []):
                res.failures.append(f"approval-loop: still requesting approval after {MAX_APPROVAL_ROUNDS} "
                                    "denied rounds; no answer")
            res.response_id = response.get("id")
            res.annotations = _annotations(response)
            res.web_results = web_search_results(response)
            res.tool_outputs = [{"type": i.get("type"), "server_label": i.get("server_label"), "name": i.get("name"),
                                 "output": _returned(i)}
                                for i in response.get("output") or [] if i.get("type") not in NON_TOOL_ITEMS]
        res.approvals = approvals
        res.run_context = context
        res.poll_errors = poll_errors
        res.response_ids = list(dict.fromkeys([c["id"] for c in chain if isinstance(c.get("id"), str) and c["id"]]
                                              + seen_ids))
        if background:
            res.response_id = res.response_id or next(iter(res.response_ids), None)
        if WEB_TOOL in VERSION_TOOLS[v] and oracle is not None:
            res.oracle = oracle.as_dict()
        res.seconds = round(time.monotonic() - started, 1)
        if timeline is not None:
            res.timeline = [dict(step) for step in timeline]
            streamed = [rid for rid in dict.fromkeys(step.get("response_id") for step in timeline
                                                     if isinstance(step.get("response_id"), str))
                        if rid]
            res.response_id = res.response_id or next(iter(streamed), None)
            # A failed stream returns no response object, but its id was streamed: keep it for retrieval.
            res.response_ids += [rid for rid in streamed if rid not in res.response_ids]
        results.append(res)
        on_result(res)
    return results


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Ask the canonical question to karel-vN and check facts + tools.")
    p.add_argument("--versions", nargs="+", default=["v0"], choices=AGENT_VERSIONS)
    p.add_argument("--azure-config-dir", help="az CLI profile of the user to run as (default: operator profile)")
    p.add_argument("--as-user", help="UPN the profile must be signed in as (e.g. Jana); refused otherwise")
    p.add_argument("--json", action="store_true", help="print machine-readable results")
    p.add_argument("--background", action="store_true",
                   help="opt-in preview long-running mode: post with background=true and poll the agent endpoint "
                        "(same agent, tools and checks; one total deadline; no re-post; a poll GET refused or reset is "
                        "retried, 3 retries per response id, the 4th failure fatal; recorded in poll_errors) instead of streaming")
    p.add_argument("--run-context", action="store_true",
                   help="opt-in: send the runner's real UTC send time, its company-zone time and the scenario date as "
                        "a separate labelled message before the unchanged question (recorded as run_context)")
    p.add_argument("--date", help="DEMO_DATE the seeded story is about (default: $DEMO_DATE or the scenario default)")
    args = p.parse_args(argv)
    try:
        env = load_environment(Path.cwd())
        settings = load_settings(env)
        config_dir = args.azure_config_dir or settings.azure_config_dir
        account = current_account(config_dir)
        verify_target(account, expected_user=args.as_user)
        if not settings.project_endpoint:
            raise ConfigError("AZURE_AI_PROJECT_ENDPOINT missing: run `azd up` (infra) first")
    except ConfigError as e:
        print(f"smoke refused: {e}", file=sys.stderr)
        return 2
    timeline: list[dict] = []
    hook = timeline_hook(timeline)
    if args.background:  # each request returns at once; run_smoke bounds each one by the version's remaining budget
        client = FoundryClient(settings.project_endpoint, az_cli_token(config_dir),
                               lambda m, u, h, b, timeout=BACKGROUND_REQUEST_TIMEOUT: urllib_transport(
                                   m, u, h, b, timeout=min(timeout, BACKGROUND_REQUEST_TIMEOUT)))
    else:
        client = FoundryClient(settings.project_endpoint, az_cli_token(config_dir),
                               lambda m, u, h, b: urllib_sse_transport(m, u, h, b, idle_timeout=STREAM_IDLE_TIMEOUT,
                                                                       deadline=RESPONSE_TIMEOUT, on_event=hook))
    user = account["user"]["name"]
    demo_date = args.date or env.get("DEMO_DATE")
    scenario = load_scenario(date.fromisoformat(demo_date) if demo_date else None)
    if not args.json:
        print(f"scenario date {scenario.demo_date.isoformat()}")
    oracle = None
    if any(WEB_TOOL in VERSION_TOOLS[v] for v in args.versions):
        try:
            oracle = fetch_cnb_eur()
        except (OSError, ValueError) as e:  # the web checks then fail as "web-oracle"; nothing is assumed
            print(f"ČNB oracle unavailable: {e}", file=sys.stderr)

    def report(r: SmokeResult) -> None:  # printed as each version finishes, so a later crash loses nothing
        if args.json:
            print(json.dumps({"agent": agent_name(r.version), "user": user, "passed": r.passed,
                              "verdict": r.verdict, "policy": ACCEPTANCE_POLICY,
                              "demo_date": scenario.demo_date.isoformat(),
                              "transport": "background" if args.background else "stream",
                              "seconds": r.seconds, "tool_calls": r.tool_calls, "failures": r.failures,
                              "response_id": r.response_id, "response_ids": r.response_ids,
                              "approvals": r.approvals, "poll_errors": r.poll_errors, "timeline": r.timeline,
                              "tool_outputs": r.tool_outputs, "annotations": r.annotations, "oracle": r.oracle,
                              "web_results": r.web_results, "run_context": r.run_context, "answer": r.answer}, ensure_ascii=False))
        else:
            print(f"[{r.verdict}] {agent_name(r.version)} as {user} in {r.seconds}s tools={r.tool_calls} "
                  f"(policy {ACCEPTANCE_POLICY})")
            for step in r.timeline:
                if "item" in step:
                    print(f"    {step['start']:>6}s-{step.get('end', '…')}s {step['type']} {step['item']}")
            for e in r.poll_errors:
                print(f"    poll error {e['attempt']} at {e['at']}s ({'exhausted' if e['exhausted'] else 'retried'}): "
                      f"{e['error']}")
            for a in r.approvals:
                print(f"    denied {a['name']} {a['action']} ({a['risk']})")
            for f in r.failures:
                print(f"    - {f}" + (" (diagnostic, not blocking)" if f in r.diagnostics else ""))
        sys.stdout.flush()

    extra: dict[str, Any] = {"now": lambda: datetime.now(timezone.utc)} if args.run_context else {}
    results = run_smoke(client, args.versions, scenario, report, timeline, oracle,
                        background=args.background, **extra)
    return 0 if all(r.passed for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
