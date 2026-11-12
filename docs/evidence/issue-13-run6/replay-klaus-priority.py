"""Separate offline replay of the #13 run-6 karel-v4 answer after the customer-priority checker correction.

The raw run verdict (smoke.jsonl, 11 failures) and rescore.py/rescore.txt (pinned to checker 822e9dc) are unchanged.
The earlier checker required Klaus's first name, the word "prosinec"/"December" and criticality in one sentence.
Run 6 attributes the priority by surname and order deadline: "Weber ... u objednávky #4711 požaduje dodání do
12. 12. 2026, jinak podle něj hrozí zastavení linky", citing his returned mail of 25. 11. 2026 16:35. The corrected
checker accepts the customer (first name or surname), his mail's order with its delivery deadline and criticality or
a line stop in one sentence, bound to the returned mail and to its sender/time check. This is not acceptance.
In-memory controls mutate a copy of the saved answer and must bring the failure back. Run: PYTHONPATH=src python3
docs/evidence/issue-13-run6/replay-klaus-priority.py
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
KLAUS = "fact: expected 'Klaus saying December is critical' in the karel-v4 answer"


def klaus(resp):
    return [f for f in evaluate("v4", resp, load_scenario(), oracle=oracle).failures
            if f == KLAUS or (f.startswith("workiq") and ("Klaus" in f or "#4711" in f))]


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


print("raw Klaus failure (of record):", KLAUS in raw["failures"])
print("replay Klaus failures:", klaus(response))
controls = {
    "line stop removed": [(", jinak podle něj hrozí zastavení linky", "")],
    "wrong order": [("**#4711 požaduje", "**#4712 požaduje")],
    "wrong deadline": [("dodání do 12. 12. 2026**", "dodání do 8. 12. 2026**")],
    "wrong person": [("Weber výslovně žádá", "Lukáš výslovně žádá")],
    "hypothetical": [("jinak podle něj hrozí", "kdyby hrozilo")],
    "wrong cited time": [("přijat **25. 11. 2026 v 16:35 SEČ**", "přijat **24. 11. 2026 v 16:35 SEČ**")],
}
for name, pairs in controls.items():
    mutated = mutate(response, pairs)
    assert mutated != response, name
    print(f"control ({name}):", klaus(mutated) or "NO KLAUS FAILURE")
