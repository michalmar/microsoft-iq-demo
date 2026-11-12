"""Versioned offline rescore of the unchanged run 1 karel-v3 record under acceptance policy hybrid-v1.

Run from the repository root: ``PYTHONPATH=src python3 docs/evidence/issue-13-run1/rescore-hybrid-v1.py``.
Rebuilds the response from ``smoke.jsonl`` (answer, tool outputs, annotations). karel-v3 has no Work IQ, so the
call ``arguments`` the jsonl does not keep are not needed. Writes nothing; output saved as ``rescore-hybrid-v1.txt``.
"""
import hashlib
import json
import subprocess
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

from miq_demo.scenario import load_scenario
from miq_demo.smoke import ACCEPTANCE_POLICY, CnbRate, evaluate

E = Path(__file__).resolve().parent
ROOT = E.parents[2]


def need(cond, what):
    if not cond:
        sys.exit(f"assertion failed: {what}")
    print(f"  OK  {what}")


d = next(json.loads(x) for x in (E / "smoke.jsonl").read_text().splitlines() if json.loads(x)["agent"] == "karel-v3")
o = d["oracle"]
oracle = CnbRate(date.fromisoformat(o["valid_for"]), Decimal(o["rate"]), o["url"])
head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
print(f"policy: {ACCEPTANCE_POLICY}; checker smoke.py sha256 "
      f"{hashlib.sha256((ROOT / 'src/miq_demo/smoke.py').read_bytes()).hexdigest()}; HEAD {head}")
print(f"raw smoke.jsonl sha256 {hashlib.sha256((E / 'smoke.jsonl').read_bytes()).hexdigest()}")
print(f"response_id {d['response_id']}; demo_date {d.get('demo_date')} (not recorded: scenario default); "
      f"oracle ČNB {o['rate']} valid_for {o['valid_for']}")
print(f"raw verdict of record: passed={d['passed']} {d['failures']}")
msg = {"type": "message", "content": [{"type": "output_text", "text": d["answer"],
                                       "annotations": d.get("annotations") or []}]}
r = evaluate("v3", {"status": "completed", "output": [*d["tool_outputs"], msg]}, load_scenario(), oracle)
print(f"rescore: verdict {r.verdict}; failures {r.failures}")
lines = d["answer"].splitlines()
print("source-linked evidence for the cleared web-approval flag")
need("| Schválení |" in lines[61], "line 62: table header has an approval column 'Schválení'")
need("92 000 EUR" in lines[63] and "2 242 960 Kč" in lines[63] and "CFO / zástupce CFO" in lines[63],
     "line 64: Tailwind 92 000 EUR → 2 242 960 Kč (92 000 × 24,380), approval 'CFO / zástupce CFO'")
need("bude potřeba CFO schválení" in lines[69], "line 70: even the minimum 9 600 ks is over 2 mil. Kč; CFO approval")
need("Dát CFO Martině Horákové ke schválení nákup nad 2 mil. Kč" in lines[89] and "Pavlu Dvořákovi" in lines[89],
     "line 90: CFO approves the purchase over 2 mil. Kč, Pavel if she is unavailable")
need("získat schválení CFO Martiny Horákové" in lines[139] and "přesahuje 2 mil. Kč" in lines[140],
     "lines 140–141: CFO approval before ordering, because the purchase exceeds 2 mil. Kč")
