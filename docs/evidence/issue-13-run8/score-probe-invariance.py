"""Offline check that the results-enriched probe response (results-probe-response.json) scores exactly like the
recovered response without results (recover-4.json) under the current checker: snippets are captured, never
provenance. Diagnostic only. Run from the repo root: PYTHONPATH=src python3 docs/evidence/issue-13-run8/score-probe-invariance.py"""
import hashlib, json, subprocess
from datetime import date
from decimal import Decimal
from pathlib import Path
from miq_demo.scenario import load_scenario
from miq_demo.smoke import evaluate, tool_output_text, web_search_results, web_sources, CnbRate
E = Path(__file__).resolve().parent; ROOT = E.parents[2]
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
raw = json.loads((E / "smoke.jsonl").read_text().splitlines()[0]); o = raw["oracle"]
oracle = CnbRate(date.fromisoformat(o["valid_for"]), Decimal(o["rate"]), o["url"])
sc = load_scenario(date.fromisoformat(raw["demo_date"]))
base, probe = (json.loads((E / f).read_text()) for f in ("recover-4.json", "results-probe-response.json"))
a, b = evaluate("v4", base, sc, oracle), evaluate("v4", probe, sc, oracle)
head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
print(f"checker smoke.py sha256 {sha(ROOT / 'src/miq_demo/smoke.py')}; HEAD {head}")
print(f"recover-4.json {sha(E / 'recover-4.json')}; results-probe-response.json {sha(E / 'results-probe-response.json')}")
print("failures identical:", a.failures == b.failures, "| verdict", a.verdict, b.verdict)
print("web_sources identical:", web_sources(base) == web_sources(probe), "| tool_output_text identical:",
      tool_output_text(base) == tool_output_text(probe))
print("captured web_search_results (probe):", [(r["action"], len(r["results"])) for r in web_search_results(probe)],
      "| baseline:", web_search_results(base))
