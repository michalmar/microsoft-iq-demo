"""Offline final rescore of the #13 run-4 karel-v4 answer with the corrected checker (no cloud calls).

The raw run verdict in smoke.jsonl (3 failures) is the result of record and is not modified. This replays the saved
response (v4-response.json) with the saved ČNB oracle through the current ``smoke.evaluate`` and prints the raw and
corrected failures side by side. Two checker false negatives were corrected test-first after independent review:
a recipient line whose provenance citation mentions a meeting invitation no longer ends the Teams proposal's body,
and v4 accepts the CFO's documented deputy approving the same converted package. The corrected replay is not
acceptance: Klaus's December priority is genuinely missing. In-memory controls mutate only a copy of the saved
answer and must bring the corrected failure back. Run: PYTHONPATH=src python3
docs/evidence/issue-13-run4/rescore-final.py
"""
import json
from datetime import date
from decimal import Decimal
from pathlib import Path

from miq_demo.scenario import load_scenario
from miq_demo.smoke import CnbRate, evaluate

here = Path(__file__).parent
raw = json.loads((here / "smoke.jsonl").read_text().splitlines()[0])
response = json.loads((here / "v4-response.json").read_text())["response"]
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


text = json.dumps(response, ensure_ascii=False)
start, end = text.index("Ahoj Pavle,"), text.index("Dáš prosím stanovisko?") + len("Dáš prosím stanovisko?")
teams_body = json.loads('"' + text[start:end] + '"')
package = "předložte jako jeden krizový balík 10 000 ks za 2,301 mil. Kč "
request = " o schválení krizového balíku"
controls = {
    "Teams body removed, meeting-citing recipient line kept": [(teams_body, "")],
    "deputy replaced by the purchasing head": [
        (package + "Pavlu Dvořákovi", package + "Lukáši Novákovi"),
        ("Požádat Pavla Dvořáka" + request, "Požádat Lukáše Nováka" + request),
    ],
    "deputy asked to approve an unrelated object": [
        ("o schválení krizového balíku 10 000 ks za 2,301 mil. Kč", "o schválení mé dovolené"),
    ],
    "deputy approval negated": [
        (package + "Pavlu Dvořákovi", "ne" + package + "Pavlu Dvořákovi"),
        ("Požádat Pavla Dvořáka" + request, "Nežádat Pavla Dvořáka" + request),
    ],
}
for name, pairs in controls.items():
    mutated = mutate(response, pairs)
    assert mutated != response, name
    control = evaluate("v4", mutated, load_scenario(), oracle=oracle)
    print(f"control ({name}):", "PASS" if control.passed else "FAIL")
    for f in control.failures:
        print("  control:", f)
