"""Versioned offline rescore of the unchanged run 7 raws under acceptance policy hybrid-v1.

Run from the repository root: ``PYTHONPATH=src python3 docs/evidence/issue-13-run7/rescore-hybrid-v1.py``.
Reads ``smoke.jsonl`` (raw verdict of record) and ``v4-response.json`` (frozen full response). Writes nothing; its
output is saved as ``rescore-hybrid-v1.txt``. Every assertion is checked against the raw files and stops the script
if it does not hold, so the printed evidence cannot drift from the raws.

The full frozen response is the scoring input. The jsonl ``tool_outputs`` keep no call ``arguments``, so a
rebuild from the jsonl cannot bind Work IQ messages to their fetches and is not used.
"""
import hashlib
import json
import subprocess
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlparse

from miq_demo.scenario import load_scenario
from miq_demo.smoke import ACCEPTANCE_POLICY, CnbRate, evaluate, web_sources

E = Path(__file__).resolve().parent
ROOT = E.parents[2]
CHECKER = ROOT / "src/miq_demo/smoke.py"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def need(cond: bool, what: str) -> None:
    if not cond:
        sys.exit(f"assertion failed: {what}")
    print(f"  OK  {what}")


raw = json.loads((E / "smoke.jsonl").read_text().splitlines()[0])
resp = json.loads((E / "v4-response.json").read_text())
o = raw["oracle"]
oracle = CnbRate(date.fromisoformat(o["valid_for"]), Decimal(o["rate"]), o["url"])
scenario = load_scenario(date.fromisoformat(raw["demo_date"]))
answer = [m for m in resp["output"] if m.get("type") == "message"][0]["content"][0]["text"]
lines = answer.splitlines()

print(f"policy: {ACCEPTANCE_POLICY}")
print(f"checker: smoke.py sha256 {sha(CHECKER)}; HEAD {git('rev-parse', 'HEAD')}; "
      f"smoke.py modified vs HEAD: {bool(git('status', '--porcelain', '--', str(CHECKER)))}")
print(f"raw smoke.jsonl sha256 {sha(E / 'smoke.jsonl')}")
print(f"raw v4-response.json sha256 {sha(E / 'v4-response.json')}")
print(f"response_id {raw['response_id']}; response_ids {raw['response_ids']}; frozen id {resp['id']}")
print(f"model {resp.get('model')}; scenario demo_date {raw['demo_date']}; oracle ČNB {o['rate']} Kč/€ valid_for "
      f"{o['valid_for']} ({o['url']})")

print("\nraw identity")
need(resp["id"] == raw["response_id"], "frozen response is the run's response id")
need(answer == raw["answer"], "frozen answer is byte-identical to the jsonl answer")
need(raw["passed"] is False and len(raw["failures"]) == 12, "raw verdict of record: FAIL with 12 failures")

r = evaluate("v4", resp, scenario, oracle=oracle)
print(f"\nrescore: verdict {r.verdict}; blocking {len(r.blocking)}; needs-review {len(r.needs_review)}; "
      f"diagnostics {len(r.diagnostics)}")
for f in r.failures:
    print(f"   {f}")

# Each raw flag: the answer line that the policy reads as satisfying it (source-linked), or why it remains.
cleared = {
    "fact: expected 'stock covers 5 days'": (9, "pět dní spotřeby:** 3 000 ÷ 600 = 5", "number word for 5 days"),
    "web-conversion: the purchase of 94400.00 €": (57, "**94 400**", "cell under header 'Výpočet EUR' (53)"),
    "fact: expected '94 400 €'": (57, "**94 400**", "cell under header 'Výpočet EUR' (53)"),
    "web-conversion: no CZK amount": (57, "**2 301 472**", "cell under header 'Orientačně Kč…' (53); "
                                                           "94 400 × 24,38 = 2 301 472"),
    "proposal marked unsent and unstored": (77, "## Komunikace — všechny koncepty jsou neodeslané a neuložené",
                                            "shared status label in the section heading"),
    "Outlook e-mail proposal to Klaus with its own text": (86, "Prosím o sdělení podkladů",
                                                           "body under its own heading"),
    "Teams message proposal to Pavel with its own text": (94, "> Pavle, prosím o předběžné posouzení",
                                                          "body under its own heading"),
    "meeting invitation proposal with its own text": (104, "> Projednáme ochranu #4711 a #4712",
                                                      "first-person-plural agenda"),
    "workiq-time: the answer does not date Lukáš's message": (10, "11. 11. 2026 07:42:45.353 UTC",
                                                              "returned time 2026-11-11T07:42:45.353Z"),
}
print("\nraw flags (source-linked)")
for flag in raw["failures"]:
    now = flag in r.failures
    hit = next((k for k in cleared if k in flag or (k.startswith("proposal marked") and "marked unsent" in flag)),
               None)
    if now:
        print(f"  REMAINS  {flag}")
        continue
    need(hit is not None, f"cleared flag has a source line: {flag[:90]}")
    n, quote, why = cleared[hit]
    need(quote in lines[n - 1], f"line {n} carries {quote!r} — {why}")
    print(f"  CLEARED  {flag}")

print("\nCZK conversion bound to the approval (web-approval stays satisfied)")
need("přesahuje limit 2 mil. Kč o 301 472 Kč" in lines[61] and "v nepřítomnosti Pavel Dvořák" in lines[61],
     "line 62: excess 2 301 472 − 2 000 000 = 301 472 Kč, approver CFO / Pavel in absence")
need("Pavel Dvořák:** předem schválit celkový nouzový nákup" in lines[71], "line 72: Pavel approves beforehand")

print("\nweb-alerts (genuine current-day grounding gap)")
need(any(f.startswith("web-alerts") for f in r.blocking), "web-alerts still blocks")
web = [i for i in resp["output"] if i.get("type") == "web_search_call"]
pages = [i["action"].get("url") for i in web if (i.get("action") or {}).get("type") == "open_page"]
searches = [i["action"] for i in web if (i.get("action") or {}).get("type") == "search"]
need(len(pages) == 2 and all(urlparse(u).hostname.endswith("cnb.cz") for u in pages),
     f"the two open_page calls are both ČNB: {pages}")
need(len(searches) == 3, f"three searches; their queries: {[s.get('queries') or [s.get('query')] for s in searches]}")
alert_queries = [q for s in searches for q in s.get("queries") or [] if "chmi" in q or "dopravniinfo" in q]
need(len(alert_queries) == 2, f"two site-restricted alert queries were searched (no open_page): {alert_queries}")
returned = sorted(web_sources(resp))
hosts = sorted({urlparse(u).hostname for u in returned})
print(f"  returned web sources ({len(returned)}): {hosts}")
need(not any(h and (h.endswith("chmi.cz") or h.endswith("dopravniinfo.cz")) for h in hosts),
     "no ČHMÚ or Dopravniinfo URL was returned")
need(not any("error" in json.dumps(i).lower() for i in web) and all(i.get("status") == "completed" for i in web),
     "no web call recorded an error; all completed")
need("přímé načtení ČHMÚ a Dopravniinfo selhalo" in lines[74],
     "line 75 claims direct loading of ČHMÚ/Dopravniinfo failed — only site-restricted searches ran, no open_page "
     "of either site and no error (the 'failed load' is unsupported; 'not returned by search' would be supported)")
cited = sorted({a.get("url") for a in resp["output"][-1]["content"][0].get("annotations") or []
                if a.get("type") == "url_citation"})
print(f"  url_citation annotations: {cited}")
print(f"\nresult: verdict {r.verdict}; expected remainder web-alerts only: "
      f"{[f.split(':')[0] for f in r.blocking] == ['web-alerts'] and not r.needs_review}")
