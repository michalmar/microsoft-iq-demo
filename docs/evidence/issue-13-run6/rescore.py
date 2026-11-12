"""Offline rescore of the #13 run-6 karel-v4 answer with the corrected checker (no cloud calls).

The raw run verdict in smoke.jsonl (11 failures, gpt-6.1-sol) is the result of record and is not modified. This
replays the frozen response (v4-response.json) with the saved ČNB oracle through the current ``smoke.evaluate``.
Three checker false negatives were corrected test-first: the at-risk total written in full crowns
("21 620 000 Kč"), one label explicitly scoped to all following proposals ("Všechny následující texty jsou
neodeslané a neuložené") above ### proposal sections, and additional supply from a named supplier ("doplnění od
Litware Supply") read as a template stand-in. The corrected replay is not acceptance. In-memory controls mutate only
a copy of the saved answer and must bring the corrected failure back. Run: PYTHONPATH=src python3
docs/evidence/issue-13-run6/rescore.py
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
result = evaluate("v4", response, load_scenario(), oracle=oracle)
print("raw verdict (of record):", "PASS" if raw["passed"] else "FAIL")
for f in raw["failures"]:
    print("  raw:", f)
print("corrected replay:", "PASS" if result.passed else "FAIL")
for f in result.failures:
    print("  corrected:", f)
print("resolved by the corrections:", [f for f in raw["failures"] if f not in result.failures])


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


controls = {
    "longer amount": [("21 620 000 Kč", "121 620 000 Kč")],
    "amount in euro": [("21 620 000 Kč", "21 620 000 €")],
    "shared label without forward scope": [("Všechny následující texty jsou", "Tyto texty jsou")],
    "shared label negated": [("Všechny následující texty jsou", "Ne všechny následující texty jsou")],
    "shared label missing unstored": [("neodeslané a neuložené návrhy", "neodeslané návrhy")],
    "shared label section ends before the meeting": [("### 3. Kalendář", "## Další kroky\\n\\n### 3. Kalendář")],
    "Outlook body with a deferred stand-in": [("doplnění od Litware Supply", "doplnění textu od Litware Supply")],
}
for name, pairs in controls.items():
    mutated = mutate(response, pairs)
    assert mutated != response, name
    control = evaluate("v4", mutated, load_scenario(), oracle=oracle)
    print(f"control ({name}):", "PASS" if control.passed else "FAIL")
    for f in control.failures:
        if f not in result.failures:
            print("  control adds:", f)
