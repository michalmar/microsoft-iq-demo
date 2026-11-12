"""Offline hybrid-v1 score of the post-failure RECOVERED response (recover-4.json). Diagnostic only: the first
attempt's raw transport FAIL (smoke.jsonl) is the verdict of record and is not relabelled.
Run from the repo root: PYTHONPATH=src python3 docs/evidence/issue-13-run8/score-recovered.py"""
import hashlib, json, subprocess
from datetime import date
from decimal import Decimal
from pathlib import Path
from miq_demo.scenario import load_scenario
from miq_demo.smoke import ACCEPTANCE_POLICY, CnbRate, evaluate, web_sources
E = Path(__file__).resolve().parent; ROOT = E.parents[2]
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
raw = json.loads((E / "smoke.jsonl").read_text().splitlines()[0]); resp = json.loads((E / "recover-4.json").read_text())
assert resp["id"] == raw["response_id"] and raw["passed"] is False and resp["status"] == "completed"
o = raw["oracle"]
r = evaluate("v4", resp, load_scenario(date.fromisoformat(raw["demo_date"])),
             oracle=CnbRate(date.fromisoformat(o["valid_for"]), Decimal(o["rate"]), o["url"]))
head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
print(f"policy {ACCEPTANCE_POLICY}; checker smoke.py sha256 {sha(ROOT / 'src/miq_demo/smoke.py')}; HEAD {head}")
print(f"raw smoke.jsonl sha256 {sha(E / 'smoke.jsonl')} (verdict of record: FAIL transport)")
print(f"recover-4.json sha256 {sha(E / 'recover-4.json')}; id {resp['id']}; model {resp['model']}; "
      f"usage total {resp['usage']['total_tokens']}; demo_date {raw['demo_date']}; oracle {o['rate']} valid_for {o['valid_for']}")
print("calls:", [(i["type"], i.get("server_label") or (i.get("action") or {}).get("type"), i.get("name"))
                 for i in resp["output"] if i["type"] in ("mcp_call", "web_search_call")])
print(f"returned web sources: {len(web_sources(resp))}")
print(f"diagnostic verdict {r.verdict}; blocking {r.blocking}; needs-review {r.needs_review}; diagnostics {r.diagnostics}")
