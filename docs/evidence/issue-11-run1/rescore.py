"""Offline re-score of run 1 from the saved smoke artifact (no cloud calls)."""
import json
from datetime import date
from decimal import Decimal
from pathlib import Path

from miq_demo.scenario import load_scenario
from miq_demo.smoke import CnbRate, evaluate

for line in (Path(__file__).with_name("smoke.jsonl")).read_text().splitlines():
    d = json.loads(line)
    o = d.get("oracle")
    oracle = CnbRate(date.fromisoformat(o["valid_for"]), Decimal(o["rate"]), o["url"]) if o else None
    msg = {"type": "message", "content": [{"type": "output_text", "text": d["answer"],
                                            "annotations": d.get("annotations") or []}]}
    response = {"status": "completed", "output": [*d["tool_outputs"], msg]}
    r = evaluate(d["agent"].removeprefix("karel-"), response, load_scenario(), oracle)
    print(d["agent"], r.passed == d["passed"] and r.failures == d["failures"], r.failures)
