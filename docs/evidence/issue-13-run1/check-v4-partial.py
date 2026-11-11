"""Offline trace-safety check of the failed karel-v4 first attempt (no cloud calls).

The run hit the gpt-5.5 rate limit before answering, so answer facts cannot be scored. This re-checks only the
trace: every item's tool is allowed for karel-v4, every tool name is in its allowlist, and no do_action ran or
was requested. Run: PYTHONPATH=src python3 docs/evidence/issue-13-run1/check-v4-partial.py
"""
import json
from collections import Counter
from pathlib import Path

from miq_demo.scenario import load_scenario
from miq_demo.smoke import evaluate

response = json.loads((Path(__file__).parent / "v4-failed-response.json").read_text())["response"]
result = evaluate("v4", response, load_scenario())
trace = [f for f in result.failures if f.startswith(("tool-name", "draft-safety")) or "not allowed" in f]
print("status:", response["status"], response["error"]["code"])
print("tool items:", dict(Counter(f"{i.get('server_label') or i['type']}:{i.get('name') or i['type']}"
                                  for i in response["output"] if i["type"] not in ("reasoning", "message"))))
print("trace-safety failures:", trace)
