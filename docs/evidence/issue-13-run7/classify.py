"""Offline classification of the run-7 failures (no cloud calls). Raw smoke.jsonl/v4-response.json are not modified:
each probe mutates an in-memory copy of the frozen answer in ONE representational way and re-scores it with the
current checker, to show which failures depend only on layout/wording. A probe that clears a failure is evidence for
adjudication, not a checker change or acceptance. Run: PYTHONPATH=src python3 docs/evidence/issue-13-run7/classify.py
"""
import json
from datetime import date
from decimal import Decimal
from pathlib import Path

from miq_demo.scenario import load_scenario
from miq_demo.smoke import CnbRate, evaluate

here = Path(__file__).parent
raw = json.loads((here / "smoke.jsonl").read_text().splitlines()[0])
response = json.loads((here / "v4-response.json").read_text())
o = raw["oracle"]
oracle = CnbRate(date.fromisoformat(o["valid_for"]), Decimal(o["rate"]), o["url"])
scenario = load_scenario(date.fromisoformat(raw["demo_date"]))


def mutate(x, pairs):
    if isinstance(x, str):
        for old, new in pairs:
            x = x.replace(old, new)
        return x
    if isinstance(x, list):
        return [mutate(i, pairs) for i in x]
    if isinstance(x, dict):
        return {k: mutate(v, pairs) for k, v in x.items()}
    return x


base = evaluate("v4", response, scenario, oracle=oracle).failures
print("raw verdict (of record):", "PASS" if raw["passed"] else "FAIL", len(raw["failures"]))
print("replay of frozen response:", len(base), "failures; same as raw:", sorted(base) == sorted(raw["failures"]))
for f in base:
    print("  ", f)
probes = {
    "stock in digits ('pět dní' -> '5 dní')": [("jen na pět dní", "jen na 5 dní")],
    "euro sign on the combined total cell": [("| **94 400** |", "| **94 400 €** |")],
    "Lukáš's time without milliseconds": [("11. 11. 2026 07:42:45.353 UTC", "11. 11. 2026 07:42 UTC")],
    "shared label as a paragraph under the heading": [
        ("## Komunikace — všechny koncepty jsou neodeslané a neuložené",
         "## Komunikace\n\nVšechny následující texty jsou neodeslané a neuložené návrhy.")],
    "Kč on the combined total row": [("| **94 400** | **2 301 472** |", "| **94 400** | **2 301 472 Kč** |")],
    "meeting heading says 'pozvánka' besides 'Kalendář'": [("### 3. Kalendář — Jana", "### 3. Kalendář, pozvánka — Jana")],
    "label paragraph and meeting heading 'pozvánka'": [
        ("## Komunikace — všechny koncepty jsou neodeslané a neuložené",
         "## Komunikace\n\nVšechny následující texty jsou neodeslané a neuložené návrhy."),
        ("### 3. Kalendář — Jana", "### 3. Kalendář, pozvánka — Jana")],
}
for name, pairs in probes.items():
    m = mutate(response, pairs)
    assert m != response, name
    after = evaluate("v4", m, scenario, oracle=oracle).failures
    print(f"probe ({name}): clears {[f for f in base if f not in after]}; new {[f for f in after if f not in base]}")
