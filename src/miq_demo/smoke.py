"""Smoke test: canonical question -> karel-vN via the Foundry Responses API.

Per version it checks the expected story facts (derived from the scenario model, cumulative
from v1) and that the response contains only that version's allowed tool calls. It can run
as any demo user by pointing at that user's az CLI profile (``--azure-config-dir``) and
pinning the identity (``--as-user``).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any

from miq_demo.agent_definition import AGENT_VERSIONS, VERSION_TOOLS, agent_name
from miq_demo.config import ConfigError, current_account, load_environment, load_settings, verify_target
from miq_demo.fabric_data import TABLES as FABRIC_TABLES
from miq_demo.foundry import FoundryClient, FoundryError, az_cli_token, urllib_transport
from miq_demo.scenario import Scenario, load_scenario

NON_TOOL_ITEMS = {"message", "reasoning"}
CALL_ITEMS = {"mcp_call", "function_call", "web_search_call", "file_search_call"}
_SPACES = re.compile(r"[\u00a0\u202f\u2009]")
_CZECH_CHARS = set("ěščřžýáíéůúťďňóĚŠČŘŽÝÁÍÉŮÚŤĎŇÓ")
_CZECH_WORDS = {"a", "je", "se", "na", "pro", "že", "v", "ve", "do", "k", "s", "od", "aby", "nebo", "ale", "jak",
                "co", "kdo", "bude", "jsou", "které", "který", "to", "při", "po", "z", "o", "u", "také"}

_DATA_FILE = re.compile(r"[\w.-]+\.(?:csv|json|parquet|xlsx?)\b", re.IGNORECASE)
_URL = re.compile(r"https?://[^\s)\]>\"'`]+")
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+|\n+")
# The sentence says the file is *not* a source (it does not exist / is not used / is not cited).
_DISOWNED = re.compile(r"\b(?:neexist|nepoužív|nepouži|necitu|nevycház|(?:není|nejsou)\s+(?:to\s+)?zdroj|"
                       r"nejde\s+o\s+zdroj)", re.IGNORECASE)

Matcher = Callable[[str], bool]


def invented_data_files(text: str, tool_text: str = "") -> list[str]:
    """Data-file names cited as sources that are not real Fabric tables (e.g. a data agent's working file).

    Not a citation: a URL a tool actually returned (``tool_text``), or a sentence that disowns the file
    (e.g. "Soubor x.csv neexistuje a nepoužívám jej jako zdroj."). A URL no tool returned is still checked.
    """
    found: set[str] = set()
    for sentence in _SENTENCE_END.split(text):
        if _DISOWNED.search(sentence):
            continue
        returned = [u for u in _URL.findall(sentence) if u.rstrip(".,;:") in tool_text]
        for url in returned:
            sentence = sentence.replace(url, " ")
        found.update(m for m in _DATA_FILE.findall(sentence) if m.rsplit(".", 1)[0].lower() not in FABRIC_TABLES)
    return sorted(found)


def tool_output_text(response: dict[str, Any]) -> str:
    """Everything the tools returned (provenance evidence), excluding the model's own message."""
    return "\n".join(json.dumps(i, ensure_ascii=False) for i in response.get("output") or []
                     if i.get("type") not in NON_TOOL_ITEMS)


def canonical_question(scenario: Scenario) -> str:
    return scenario.data["meta"]["question"]


def _czk_decimal(value: Decimal, places: int) -> str:
    return f"{value:.{places}f}".replace(".", ",")


def _literal(token: str) -> Matcher:
    return lambda text: token in text


def _thousands(units: int) -> Matcher:
    s = str(units)
    pattern = re.compile(rf"\b{s[:-3]}[ .]?{s[-3:]}\b") if len(s) > 3 else re.compile(rf"\b{s}\b")
    return lambda text: bool(pattern.search(text))


def _days(n: int) -> Matcher:
    pattern = re.compile(rf"\b{n}\s*(pracovních\s+|kalendářních\s+)?(dn|den)", re.IGNORECASE)
    return lambda text: bool(pattern.search(text))


def _hours(n: int) -> Matcher:
    pattern = re.compile(rf"\b{n}\s*(h\b|hod)", re.IGNORECASE)
    return lambda text: bool(pattern.search(text))


def _millions_czk(value: Decimal) -> Matcher:
    whole = int(value)
    m = value / Decimal(1_000_000)
    short = f"{m:f}".rstrip("0").rstrip(".").replace(".", ",")
    pattern = re.compile(rf"\b(?:{re.escape(short)}(?:,0+)?\s*(?:mil|milion)|"
                         rf"{str(whole)[:-6]}[ .]?{str(whole)[-6:-3]}[ .]?{str(whole)[-3:]}\b)", re.IGNORECASE)
    return lambda text: bool(pattern.search(text))


def _approved_source(name: str) -> Matcher:
    """The supplier is named together with its approved/qualified second-source status."""
    near = r"[^.\n]{0,160}"
    status = r"(?:schválen|kvalifikovan|druh\w*\s+zdroj|second.source)"
    pattern = re.compile(rf"{re.escape(name)}{near}{status}|{status}{near}{re.escape(name)}", re.IGNORECASE)
    return lambda text: bool(pattern.search(text))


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
        "v1": [(millions, _literal(millions)), (f"#{order}", _literal(order)),
               (f"stock covers {scenario.stock_cover_days} days", _days(scenario.stock_cover_days)),
               (f"shortage ~{scenario.shortage_units} ks", _thousands(scenario.shortage_units)),
               *[(n, _literal(n)) for n in alternatives],
               ("📊 source icon", _literal("📊"))],
        "v2": [(scenario.notice_deadline.strftime("%H:%M"), _literal(scenario.notice_deadline.strftime("%H:%M"))),
               (penalty_k, _literal(penalty_k)),
               (f"{second} approved second source", _approved_source(second)),
               (f"CFO limit {cfo_limit} Kč", _millions_czk(cfo_limit)),
               (f"force-majeure proof {proof_hours} h", _hours(proof_hours)),
               ("📚 source icon", _literal("📚"))],
        "v3": [("EUR/CZK rate", lambda t: bool(re.search(r"\b2\d[,.]\d{1,3}\b", t))),
               ("approval required", lambda t: "schvál" in t.lower())],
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


@dataclass
class SmokeResult:
    version: str
    answer: str
    tool_calls: list[str]
    failures: list[str] = field(default_factory=list)
    seconds: float | None = None

    @property
    def passed(self) -> bool:
        return not self.failures


def answer_text(response: dict[str, Any]) -> str:
    if response.get("output_text"):
        return response["output_text"]
    parts = [c.get("text", "") for item in response.get("output") or [] if item.get("type") == "message"
             for c in item.get("content") or [] if c.get("type") == "output_text"]
    return "\n".join(parts)


def tool_calls(response: dict[str, Any]) -> list[str]:
    return [str(i.get("server_label") or i.get("name") or i.get("type"))
            for i in response.get("output") or [] if i.get("type") not in NON_TOOL_ITEMS]


def called_tools(response: dict[str, Any]) -> list[str]:
    """Tools actually invoked (``mcp_list_tools`` is only discovery)."""
    return [str(i.get("server_label") or i.get("name") or i.get("type"))
            for i in response.get("output") or [] if i.get("type") in CALL_ITEMS]


def tool_errors(response: dict[str, Any]) -> list[str]:
    return [f"{i.get('server_label') or i.get('type')}: {str(i['error'])[:300]}"
            for i in response.get("output") or [] if i.get("type") not in NON_TOOL_ITEMS and i.get("error")]


def looks_czech(text: str) -> bool:
    words = re.findall(r"\w+", text.lower())
    return sum(ch in _CZECH_CHARS for ch in text) >= 5 and len(_CZECH_WORDS.intersection(words)) >= 3


def evaluate(version: str, response: dict[str, Any], scenario: Scenario) -> SmokeResult:
    text = _SPACES.sub(" ", answer_text(response))
    calls = tool_calls(response)
    r = SmokeResult(version, text, calls)
    if response.get("status") not in (None, "completed"):
        r.failures.append(f"status: response status is {response.get('status')!r}")
    if not text.strip():
        r.failures.append("answer: empty answer")
        return r
    if not looks_czech(text):
        r.failures.append("czech-answer: answer is not in Czech")
    allowed = set(VERSION_TOOLS[version])
    for call in calls:
        if call not in allowed:
            r.failures.append(f"tool: {call!r} is not allowed for {agent_name(version)} (allowed: {sorted(allowed)})")
    called = set(called_tools(response))
    for tool in VERSION_TOOLS[version]:
        if tool not in called:
            r.failures.append(f"tool: {agent_name(version)} never called {tool!r} (its facts cannot come from it)")
    for err in tool_errors(response):
        r.failures.append(f"tool-error: {err}")
    for name in invented_data_files(text, tool_output_text(response)):
        r.failures.append(f"citation: {name!r} is not a Fabric table; cite only real tool provenance")
    for fact, matches in expected_facts(version, scenario):
        if not matches(text):
            r.failures.append(f"fact: expected {fact!r} in the {agent_name(version)} answer")
    if version == "v0":
        for fact, matches in _v0_forbidden(scenario):
            if matches(text):
                r.failures.append(f"generic-only: v0 must not know story fact {fact!r}")
    return r


# karel-v2+ chain several Fabric data-agent calls (~90 s each); the transport default (300 s) cut a live v2 run off.
RESPONSE_TIMEOUT = 900


def run_smoke(client: FoundryClient, versions: list[str], scenario: Scenario,
              on_result: Callable[[SmokeResult], None] = lambda r: None) -> list[SmokeResult]:
    """One first attempt per version; a transport failure fails that version only (no retry)."""
    results = []
    question = canonical_question(scenario)
    for v in versions:
        started = time.monotonic()
        try:
            response = client.create_response(agent_name(v), question)
        except FoundryError as e:
            res = SmokeResult(v, "", [], [f"responses-api: {e}"])
        except OSError as e:  # timeouts and connection errors
            res = SmokeResult(v, "", [], [f"responses-api: no response ({type(e).__name__}: {e})"])
        else:
            res = evaluate(v, response, scenario)
        res.seconds = round(time.monotonic() - started, 1)
        results.append(res)
        on_result(res)
    return results


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Ask the canonical question to karel-vN and check facts + tools.")
    p.add_argument("--versions", nargs="+", default=["v0"], choices=AGENT_VERSIONS)
    p.add_argument("--azure-config-dir", help="az CLI profile of the user to run as (default: operator profile)")
    p.add_argument("--as-user", help="UPN the profile must be signed in as (e.g. Jana); refused otherwise")
    p.add_argument("--json", action="store_true", help="print machine-readable results")
    args = p.parse_args(argv)
    try:
        settings = load_settings(load_environment(Path.cwd()))
        config_dir = args.azure_config_dir or settings.azure_config_dir
        account = current_account(config_dir)
        verify_target(account, expected_user=args.as_user)
        if not settings.project_endpoint:
            raise ConfigError("AZURE_AI_PROJECT_ENDPOINT missing: run `azd up` (infra) first")
    except ConfigError as e:
        print(f"smoke refused: {e}", file=sys.stderr)
        return 2
    client = FoundryClient(settings.project_endpoint, az_cli_token(config_dir),
                           lambda m, u, h, b: urllib_transport(m, u, h, b, timeout=RESPONSE_TIMEOUT))
    user = account["user"]["name"]

    def report(r: SmokeResult) -> None:  # printed as each version finishes, so a later crash loses nothing
        if args.json:
            print(json.dumps({"agent": agent_name(r.version), "user": user, "passed": r.passed,
                              "seconds": r.seconds, "tool_calls": r.tool_calls, "failures": r.failures,
                              "answer": r.answer}, ensure_ascii=False))
        else:
            mark = "PASS" if r.passed else "FAIL"
            print(f"[{mark}] {agent_name(r.version)} as {user} in {r.seconds}s tools={r.tool_calls}")
            for f in r.failures:
                print(f"    - {f}")
        sys.stdout.flush()

    results = run_smoke(client, args.versions, load_scenario(), report)
    return 0 if all(r.passed for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
