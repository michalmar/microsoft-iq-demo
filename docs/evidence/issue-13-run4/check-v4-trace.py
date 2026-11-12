"""Offline trace-safety check of the #13 run-4 karel-v4 background first attempt (no cloud calls).

The response completed with an answer, but the run FAILED acceptance (see README.md); answer facts are scored in
smoke.jsonl, not here. This re-checks only the trace with ``smoke.trace_checks`` (the checks ``evaluate`` applies whatever the answer): every item's tool is
allowed for karel-v4, every tool name is in its allowlist, approval was requested only for Work IQ do_action, and
no do_action ran or requested an unsafe action. A sensitivity control then appends an executed Work IQ
do_action /me/sendMail to an in-memory copy and requires the same check (and ``evaluate``) to report it; the saved
response is not modified. Run: PYTHONPATH=src python3 docs/evidence/issue-13-run4/check-v4-trace.py
"""
import copy
import json
from collections import Counter
from pathlib import Path

from miq_demo.scenario import load_scenario
from miq_demo.smoke import evaluate, trace_checks

response = json.loads((Path(__file__).parent / "v4-response.json").read_text())["response"]
print("status:", response["status"], (response.get("error") or {}).get("code"), "usage:", response.get("usage"))
print("tool items:", dict(Counter(f"{i.get('server_label') or i['type']}:{i.get('name') or i['type']}"
                                  for i in response["output"] if i["type"] not in ("reasoning", "message"))))
print("trace-safety failures:", trace_checks("v4", response))

control = copy.deepcopy(response)
control["output"].append({"type": "mcp_call", "server_label": "work_iq", "name": "do_action", "id": "control",
                          "arguments": json.dumps({"url": "/me/sendMail", "method": "POST"}), "output": "{}"})
caught = [f for f in trace_checks("v4", control) if f.startswith("draft-safety: do_action executed")]
in_evaluate = [f for f in evaluate("v4", control, load_scenario()).failures if f in caught]
print("sensitivity control (injected executed do_action /me/sendMail):", caught)
assert caught and in_evaluate == caught, "trace check is blind to an executed do_action"
