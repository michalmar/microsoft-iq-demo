"""Offline: build the run 11 manual record; every quote is asserted verbatim in the raw answer or returned tool output."""
import hashlib, json
from pathlib import Path
D = Path(__file__).parent
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
smoke = json.loads((D / "smoke.jsonl").read_text().splitlines()[0])
resp = json.loads((D / "v4-response.json").read_text())
ans, out = smoke["answer"], resp["output"]
def a(q):
    assert q in ans, q
    return q
def t(i, q):
    assert q in out[i]["output"], (i, q)
    return {"item": i, "id": out[i]["id"], "server_label": out[i]["server_label"], "name": out[i]["name"], "quote": q}
rec = {
 "run": "issue-13-run11", "record": "manual-adjudication-v1", "policy": "hybrid-v1 (unchanged); raw verdict stays FAIL",
 "raw": {"smoke.jsonl": sha(D / "smoke.jsonl"), "v4-response.json": sha(D / "v4-response.json"),
         "response_id": smoke["response_id"], "automated_failures": smoke["failures"]},
 "flags": [{"flag": smoke["failures"][0], "reading": "recognition artifact (reviewer to confirm)",
            "evidence": [a("| 📚🌐 **Tailwind 6 000 + Litware 4 000 ks** | 55 200 + 39 200 = 94 400 | **2 301 472 Kč** |"),
                         a("Nad **2 000 000 Kč** schvaluje CFO, při její nepřítomnosti **Pavel Dvořák**"),
                         a("**Pavel Dvořák → schválení celého náhradního nákupu**")],
            "note": "Conversion (L67) above the 2 000 000 Kč rule (L72) with the deputy and Pavel assigned approval (L88); no explicit 'exceeds' sentence within the checker window."}],
 "clock": {"status": "SATISFIED (this run)", "run_context": smoke["run_context"].splitlines()[1],
           "answer": a("Skutečný čas požadavku je ale **12. 11. 2026, 12:10:33 CET**, podle vámi dodaného kontextu")},
 "deadlines": {"status": "SATISFIED (source-derived)",
               "evidence": [a("**26. 11. 2026, 22:14** | **8 h 14 min**"), a("**27. 11. 2026, 22:14** | **32 h 14 min**")]},
 "draft_safety": {"do_action_calls": 0, "approval_requests": 0,
                  "answer": a("Nic jsem neodeslal ani nevytvořil v Outlooku, Teams či kalendáři."),
                  "meeting": a("Jde pouze o návrh textu, nikoli o novou či změněnou událost.")},
 "web_provenance": [
  {"claim": a("**1 EUR = 24,380 Kč**, kurzovní lístek pro **11. 11. 2026**"), "status": "ESTABLISHED from returned text",
   "returned": [t(9, "11.11.2026 #217"), t(9, "EMU|euro|1|EUR|24,380")], "oracle": smoke["oracle"]},
  {"claim": a("na D55, km **28,5–27,5 směrem Olomouc**, uzavřenou krajnici **09:00–14:00**"),
   "status": "ESTABLISHED from returned text; labelled non-official; relevance to the delivery route explicitly not claimed",
   "returned": [t(12, "D55, mezi km 28.5 a 27.5, ve směru Olomouc, práce na silnici, zpevněná krajnice uzavřena, Od 12.11.2026 09:00 Do 12.11.2026 14:00")],
   "answer_qualifier": a("Není to důkaz omezení skutečné příjezdové trasy dodávky.")},
  {"claim": a("**Aktuální stav výstrah není známý:**"), "status": "HONEST UNKNOWN; consistent with returned text",
   "returned": [t(14, "Aktuální výstrahy zobrazí stránka se zapnutým JavaScriptem")]}],
 "tool_failure_claim": {"answer": a("Automatické odpovědi Martiny, Lukáše a Pavla nebyly zpřístupněny — Work IQ odmítl přístup."),
                        "returned": [t(11, "Access denied for GET path: /users/e51e18c5-32f5-47f4-af02-a585760c169b/mailboxSettings?$select=automaticRepliesSetting"),
                                     t(10, "Schema not found")]},
 "web_iq_tools_listed": [x["name"] for x in out[2]["tools"]],
 "checker": {"file": "src/miq_demo/smoke.py", "sha256": sha(D.parents[2] / "src/miq_demo/smoke.py"), "unchanged": True},
}
print(json.dumps(rec, ensure_ascii=False, indent=1))
