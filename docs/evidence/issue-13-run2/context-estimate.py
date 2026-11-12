"""Offline what-if estimate over the stored run-2 output (characters, not tokens; not server accounting).

Counts, for each model turn (reasoning item), the prior output items it would re-read. Web-search result bodies,
Fabric internals, reasoning tokens and the TPM window are not visible in the stored response and are NOT included.
"""
import copy, json, pathlib

out = json.loads((pathlib.Path(__file__).parent / "v4-failed-response.json").read_text())["response"]["output"]


def resent(items):
    cum = total = 0
    for o in items:
        if o["type"] == "reasoning":
            total += cum
        cum += len(json.dumps(o, ensure_ascii=False))
    return total


def lean_mail(o, drop_invites=True):
    o = copy.deepcopy(o)
    d = json.loads(o["output"])
    for q in d["structuredResponse"]["results"]:
        q["data"]["value"] = [{k: v for k, v in m.items() if k not in ("toRecipients", "ccRecipients")}
                              for m in q["data"]["value"]
                              if not (drop_invites and str(m.get("@odata.type", "")).startswith("#microsoft.graph.eventMessage"))]
    o["output"] = json.dumps(d, ensure_ascii=False, indent=2)
    return o


def cap_docs(o, n):
    o = copy.deepcopy(o)
    d = json.loads(o["output"])
    d["documents"] = d["documents"][:n + 1]  # synthesized answer + n references
    o["output"] = json.dumps(d)
    return o


calls = [i for i, o in enumerate(out) if o["type"] == "mcp_call"]
fiq = [i for i in calls if out[i]["server_label"] == "foundry_iq"]
mail = next(i for i in calls if out[i]["server_label"] == "work_iq")
base = resent(out)
s_mail = [lean_mail(o) if i == mail else o for i, o in enumerate(out)]
s_dup = [o for i, o in enumerate(s_mail) if i not in (fiq[1], fiq[1] - 1)]
s_cap = [cap_docs(o, 4) if o["type"] == "mcp_call" and o["server_label"] == "foundry_iq" else o for o in s_mail]
s_sel = [lean_mail(o, False) if i == mail else o for i, o in enumerate(out)]
s_sel_dup = [o for i, o in enumerate(s_sel) if i not in (fiq[1], fiq[1] - 1)]
rows = {"baseline": base, "A1 mail $select without recipients": resent(s_sel),
        "A1 + B no repeated Foundry IQ retrieval": resent(s_sel_dup),
        "A1 + A2 kind:email excludes eventMessage (unverified)": resent(s_mail),
        "A1 + A2 + B no repeated Foundry IQ retrieval": resent(s_dup),
        "A1 + A2 + C KB maxOutputDocuments=4 (needs KB change)": resent(s_cap)}
for k, v in rows.items():
    print(f"{k:50} {v:>9,} chars  -{1 - v / base:.0%}  ~{v // 4:,}-{v // 3:,} tokens (chars/4..3, estimate)")
