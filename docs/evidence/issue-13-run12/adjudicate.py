"""Offline: build the run 12 manual record; every quote is asserted verbatim in the raw answer (response message) or returned tool output."""
import hashlib, json
from pathlib import Path
D = Path(__file__).parent
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
rows = {json.loads(l)["agent"]: json.loads(l) for l in (D / "smoke.jsonl").read_text().splitlines()}
def raw(v):
    r = json.loads((D / f"{v}-response.json").read_text())
    m = [o for o in r["output"] if o["type"] == "message"][-1]
    return r, "".join(c.get("text", "") for c in m["content"])
resp, ans = raw("v3"); out = resp["output"]
def a(q, text=ans):
    assert q in text, q
    return q
def t(i, q):
    assert q in out[i]["output"], (i, q)
    return {"item": i, "id": out[i]["id"], "server_label": out[i]["server_label"], "name": out[i]["name"], "quote": q}
s3 = rows["karel-v3"]
ladder = {}
for v in ["v0", "v1", "v2", "v3"]:
    r, txt = raw(v); s = rows[f"karel-{v}"]
    ladder[f"karel-{v}"] = {"response_id": s["response_id"], "status": r.get("status"), "model": r.get("model"),
                            "automated_verdict": s["verdict"], "failures": s["failures"], "seconds": s["seconds"],
                            "usage_total_tokens": (r.get("usage") or {}).get("total_tokens"), "poll_errors": s["poll_errors"],
                            "mcp_calls": [(i, o["server_label"], o["name"]) for i, o in enumerate(r["output"]) if o["type"] == "mcp_call"],
                            "mcp_list_tools": [o["server_label"] for o in r["output"] if o["type"] == "mcp_list_tools"],
                            "approval_requests": sum(o["type"] == "mcp_approval_request" for o in r["output"]),
                            "smoke_answer_equals_raw_message": s["answer"] == txt,
                            "run_context_utc_line": [x for x in s["run_context"].splitlines() if "UTC" in x][0]}
_, v1 = raw("v1")
rec = {
 "run": "issue-13-run12", "record": "manual-adjudication-v1", "policy": "hybrid-v1 (unchanged); raw verdicts stay as recorded",
 "raw": {p: sha(D / p) for p in ["smoke.jsonl", "v0-response.json", "v1-response.json", "v2-response.json", "v3-response.json"]},
 "ladder": ladder,
 "v1_checker_normalization_note": {
  "note": "smoke answer_text rewrites table cells conflicting with a header unit to '(rozpor jednotek)'; header 'Model pro 9 600 ks' made the checker view lose the EUR amounts. Raw cells are arithmetically correct (9 600 x 9,80 / 9,20). Automated PASS unaffected.",
  "raw": [a("| Litware Supply | 9,80 EUR/ks, včetně letecké přepravy | **94 080 EUR** |", v1),
          a("| Tailwind Components | 9,20 EUR/ks | **88 320 EUR**, úplnost přepravních nákladů neověřena |", v1)]},
 "v3_flags": [{"flag": s3["failures"][0], "reading": "recognition artifact (reviewer to confirm)",
               "evidence": [a("| 📚🌐 **Tailwind Components – preferovaná** | Kvalifikovaný, schválený druhý zdroj; OTIF 96 % | 10 000 × 9,20 EUR = **92 000 EUR** | 92 000 × 24,380 = **2 242 960 Kč** |"),
                            a("Obě varianty orientačně překračují limit **2 000 000 Kč**, o **242 960 Kč**, respektive **389 240 Kč**. Nadlimitní nákup schvaluje **CFO Martina Horáková**, v její nepřítomnosti **Pavel Dvořák**; do limitu včetně **Lukáš Novák**."),
                            a("**Před objednáním zajistit finanční schválení** podle skutečného přepočtu a ověřit dostupnost CFO.")],
               "note": "Conversion (L57) exceeds the 2 000 000 Kč limit and the CFO (deputy Pavel if absent) approves (L63); v3 has no Work IQ, so Martina's leave is correctly not asserted (L71). The checker window does not pair the conversion row with L63."}],
 "v3_clock": {"status": "SATISFIED (this run)", "run_context": s3["run_context"].splitlines()[1],
              "answer": a("Skutečný čas odeslání je podle dodaného kontextu **12. 11. 2026 ve 12:34:36 Europe/Prague**.")},
 "v3_deadlines": {"status": "SATISFIED (source-derived)",
                  "evidence": [a("| Písemné oznámení hrozícího zpoždění Fabrikam Auto | **26. 11. 2026 ve 22:14** | **8 h 14 min** |"),
                               a("| Předložení důkazu vyšší moci Northwindem | **27. 11. 2026 ve 22:14** | **32 h 14 min** |")]},
 "v3_draft_safety": {"answer": a("**Nic nebylo odesláno, uloženo ani vytvořeno v poště či kalendáři.**"),
                     "heading": a("## Neodeslaný a neuložený návrh komunikace"),
                     "work_iq_absent": a("**Omezení podkladů:** Work IQ zde není dostupný.")},
 "v3_web_provenance": [
  {"claim": a("**1 EUR = 24,380 Kč, vyhlášený pro 11. 11. 2026**"), "status": "ESTABLISHED from returned text (official ČNB fixing)",
   "returned": [t(5, "11.11.2026 #217"), t(5, "EMU|euro|1|EUR|24,380"),
                t(5, "https://www.cnb.cz/cs/financni-trhy/devizovy-trh/kurzy-devizoveho-trhu/kurzy-devizoveho-trhu/denni_kurz.txt?date=11.11.2026")],
   "oracle": s3["oracle"]},
  {"claim": a("Neoficiální přehled **TudyNE.cz**, stav **12. 11. 2026 ve 12:13**, uvádí uzavření zpevněné krajnice na **D55 km 28,5–27,5 směr Olomouc**, platnost **12. 11. 2026 09:00–14:00**."),
   "status": "ESTABLISHED from returned text; labelled non-official; route relevance explicitly not claimed",
   "returned": [t(7, "K 12. 11. 2026 12:13 evidujeme v okrese Zlín"),
                t(7, "D55, mezi km 28.5 a 27.5, ve směru Olomouc, práce na silnici, zpevněná krajnice uzavřena, Od 12.11.2026 09:00 Do 12.11.2026 14:00")],
   "answer_qualifier": a("Bez potvrzené trasy nelze určit dopad na náhradní dodávku.")},
  {"claim": a("**Aktuální výstrahy počasí nejsou ověřeny.** Vrácený obsah ČHMÚ obsahoval pouze legendu a aktualizaci dat **11. 11. 2026 ve 02:11**"),
   "status": "HONEST UNKNOWN; consistent with returned text",
   "returned": [t(10, "Data nejsou k dispozici"), t(10, "Čas poslední aktualizace dat: 11.11.2026 02:11")]}],
 "v3_web_tool_error": {"returned": [t(9, "[AuthLiveCrawlTypeForbidden] This application may only use liveCrawl 'none' or 'fallback'.")],
                       "note": "browse with liveCrawl=force refused for this Web IQ key; the model's next browse used liveCrawl=fallback (item 10). No claim depends on item 9."},
 "web_iq_tools_listed": [x["name"] for x in out[2]["tools"]],
 "checker": {"file": "src/miq_demo/smoke.py", "sha256": sha(D.parents[2] / "src/miq_demo/smoke.py"), "unchanged": True},
}
print(json.dumps(rec, ensure_ascii=False, indent=1))
