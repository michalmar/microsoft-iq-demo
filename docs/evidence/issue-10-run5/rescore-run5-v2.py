"""Offline replay of run 5 karel-v2 against frozen App Insights provenance (no cloud calls).
Usage (repo root): PYTHONPATH=src python3 docs/evidence/issue-10-run5/rescore-run5-v2.py
Inputs (same dir): smoke-v0-v2-run5.json (client artifact) and run5-v2-provenance-frozen.json
(raw KQL text + raw Log Analytics results: 'byResponseId' rows filtered on gen_ai.response.id and
'operationWide' = every AppDependencies/AppRequests row of the operation)."""
import hashlib, json, pathlib
from miq_demo.smoke import evaluate, knowledge_citations
from miq_demo.scenario import load_scenario
d = pathlib.Path(__file__).parent
RID = "resp_06ed073e14e74963006af490e6f05081939c74d8aa011f5780"
OP, ROOT = "1fb90100be834480224a37c5788b9e63", "ec2347fbf4286077"
CALLS = ["call_962654cc9ed14942904115e5568f7777", "call_e0fbbffba32b44c9ae4fb3e120e3fa7f", "call_43c928e0e1f64663b2f262e223bdeef5",
         "call_866fb267b9ff4250b7d93541b08816a1", "call_556b5347695648408eef2f77164c4d02"]

def rows(t):
    t = t["tables"][0]; c = [x["name"] for x in t["columns"]]; return [dict(zip(c, r)) for r in t["rows"]]
frozen = json.load(open(d / "run5-v2-provenance-frozen.json"))
assert frozen["responseId"] == RID and RID in frozen["queries"]["byResponseId"] and OP in frozen["queries"]["operationWide"]
by, op = rows(frozen["results"]["byResponseId"]), rows(frozen["results"]["operationWide"])

# 1. per-row response id -> one operation, one root span (invoke_agent karel-v2:3), tools are its direct children
assert all(r["responseId"] == RID for r in by)
assert {r["OperationId"] for r in by} == {OP}
root = [r for r in by if r["Id"] == ROOT]; assert len(root) == 1 and root[0]["Name"] == "invoke_agent karel-v2:3"
assert all(r["ParentId"] == ROOT for r in by if r["Id"] != ROOT)
tools = [r for r in by if r["Name"].startswith("execute_tool mcp_")]
assert [r["toolCallId"] for r in tools] == CALLS, [r["toolCallId"] for r in tools]
# 2. operation-wide: every span succeeded, unsampled, and every RID row is part of it; no other karel tool spans exist
assert {r["OperationId"] for r in op} == {OP} and all(r["Success"] in (True, "True") for r in op)
assert all(int(r["ItemCount"]) == 1 for r in op + by)
assert {r["Id"] for r in by} <= {r["Id"] for r in op}
assert [r["toolCallId"] for r in op if r["Name"].startswith("execute_tool mcp_")] == CALLS
# 3. output completeness (KB end marker; Fabric single JSON object) and server-side length
for r in tools:
    assert len(r["result"]) == r["resultLen"]
    if "foundry_iq" in r["toolName"]: assert r["result"].rstrip().endswith("Visible: 0% - 100%")
    else: assert {"response", "documents"} <= set(json.loads(r["result"]))
# 4. client artifact correspondence: same response id, same tool sequence (client mcp_call items; mcp_list_tools excluded)
run = [json.loads(l) for l in open(d / "smoke-v0-v2-run5.json")]
v2 = next(r for r in run if r["agent"] == "karel-v2"); assert v2["response_id"] == RID
client_calls = [x["item"] for x in v2["timeline"] if x.get("type") == "mcp_call"]
server_calls = ["foundry_iq" if "foundry_iq" in r["toolName"] else "fabric" for r in tools]
assert client_calls == server_calls, (client_calls, server_calls)
print("linkage OK: rid->op", OP, "root", ROOT, "tools", len(tools), "op spans", len(op), "all Success, ItemCount=1")
print("answer sha256:", hashlib.sha256(v2["answer"].encode()).hexdigest())

# Each item's server label and tool name come from the recorded span's toolName ("mcp_<label>.<name>"), so the
# strict per-server tool allowlist is checked against what actually ran.
recorded = [r["toolName"].removeprefix("mcp_").split(".", 1) for r in tools]
assert [label for label, _ in recorded] == server_calls, recorded
items = [{"type": "mcp_call", "server_label": label, "name": name, "output": r["result"]}
         for (label, name), r in zip(recorded, tools)]
resp = {"status": "completed", "output": [*items, {"type": "message", "content": [{"type": "output_text", "text": v2["answer"]}]}]}
e = evaluate("v2", resp, load_scenario())
print("with returned outputs:", e.passed, e.failures)
print("citations (supported, unsupported, other):", knowledge_citations(v2["answer"], resp))
b = evaluate("v2", {**resp, "output": [*[{**i, "output": ""} for i in items], resp["output"][-1]]}, load_scenario())
print("control, outputs blanked:", b.passed, len(b.failures), "failures")
