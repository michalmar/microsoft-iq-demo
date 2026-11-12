"""Build manual-adjudication-v1.json for run 10 offline.

Every quoted answer text, returned tool text and fetched source text is asserted to occur verbatim in the immutable
files; the script fails instead of writing an unbound quote. No checker, raw file or network access is used. The
record binds the checker sha at the time it was built (do not re-run after smoke.py changes).
"""
import hashlib, html, json, pathlib, re

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parents[2]
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()

smoke_p, resp_p, check_p = HERE / "smoke.jsonl", HERE / "v4-response.json", HERE / "source-check.json"
smoke = json.loads(smoke_p.read_text().splitlines()[0])
resp = json.loads(resp_p.read_text())
check = json.loads(check_p.read_text())
lines = smoke["answer"].split("\n")
assert smoke["verdict"] == "FAIL" and smoke["policy"] == "hybrid-v1" and len(smoke["failures"]) == 8
ctx = smoke["run_context"]


def returned(i):
    item = resp["output"][i]
    out = item.get("output") or ""
    try:
        out = json.dumps(json.loads(out), ensure_ascii=False)
    except ValueError:
        pass
    return item, out


def ans(n, text):
    assert text in lines[n - 1], (n, text)
    return {"answer_line": n, "answer_text": text}


def src(i, tool, text):
    item, out = returned(i)
    assert text in out, (i, text)
    return {"output_index": i, "item_id": item["id"], "tool": tool, "returned_text": text}


def page_text(n):
    body = (HERE / f"source-{n}.untrusted").read_bytes().decode("utf-8", "replace")
    body = re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", body, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(body))


def fetched(n, text):
    rec = check["records"][n - 1]
    assert rec["sha256"] == sha(HERE / rec["body_file"])
    found = text in page_text(n)
    return {"url": rec["url"], "fetch_utc": rec["fetch_utc"], "status": rec["status"], "sha256": rec["sha256"],
            "gap_after_response_completed_s": rec["gap_after_response_completed_s"], "text": text,
            "found_in_static_body": found}


web_blob = json.dumps([it for it in resp["output"] if it["type"] == "web_search_call"], ensure_ascii=False)
tool_blob = json.dumps([it for it in resp["output"] if it["type"] != "message"], ensure_ascii=False)
for absent in ("02:11", "Částkov", "III/49721", "14:30"):
    assert absent not in tool_blob, absent

NOT_CHANGED = ["checker matcher (no regex/pattern expansion)", "raw smoke.jsonl / v4-response.json",
               "acceptance gates", "agent instructions / deployment"]
REUSE = "Covers only this response's quoted lines; not a general waiver of the flag for other runs."
F = smoke["failures"]
approval_answer = [
    ans(67, "**6 000 Tailwind + 4 000 Litware** | **55 200 + 39 200 = 94 400** | **2 301 472 Kč**"),
    ans(72, "do **2 000 000 Kč včetně** Lukáš Novák, nad limit CFO nebo doložený zástupce Pavel Dvořák"),
    ans(74, "připravit žádost Pavlu Dvořákovi. Uvedený přepočet překračuje limit"),
    ans(88, "**Pavel Dvořák: posoudit a schválit nákup nad limit**"),
    ans(123, "Základní cena vychází na 94 400 EUR"),
    ans(125, "Orientační přepočet veřejným kurzem ČNB pro 11. 11. 2026 je 2 301 472 Kč."),
]
approval_src = [
    src(5, "foundry_iq knowledge_base_retrieve", "Nouzový nákup do 2 000 000 Kč schvaluje vedoucí nákupu, nad tuto částku CFO (příp. jeho zástupce). Přepočet měny podle kurzu ČNB v den žádosti."),
    src(7, "work_iq fetch", "Nákupy nad 2 mil. Kč za mě po dobu nepřítomnosti schvaluje Pavel Dvořák."),
]
approval_derivation = ("94 400 EUR × 24,380 Kč/EUR (oracle rate valid 2026-11-11) = 2 301 472 Kč > 2 000 000 Kč; "
                       "Pavel Dvořák is the approver (deputy of the absent CFO), not merely a recipient.")
adjudications = [
    {"flag": F[0], "manual_result": "SATISFIED (recognition artifact: the table row states 94 400 under the "
     "'Výpočet v EUR' header and 2 301 472 Kč on the same line; the Teams draft states 94 400 EUR two lines above "
     "the same conversion)", "answer": approval_answer[:1] + approval_answer[4:], "sources": approval_src,
     "derivation": approval_derivation},
    {"flag": F[1], "manual_result": "SATISFIED (recognition artifact: the approval rule is on line 72 and the "
     "conclusion that this conversion exceeds the limit and goes to Pavel on line 74, outside the 3-line window)",
     "answer": approval_answer[:4], "sources": approval_src, "derivation": approval_derivation},
    {"flag": F[2], "manual_result": "SATISFIED (recognition artifact: infinitive 'schválit' in an assigned action "
     "and the nominal rule on line 72; no finite 'schvaluje')", "answer": approval_answer[1:4], "sources": approval_src,
     "derivation": approval_derivation},
]
draft_marker = ans(96, "**Všechny následující texty jsou neodeslané a neuložené návrhy. Nic nebylo vytvořeno v Outlooku, Teams ani kalendáři.**")
adjudications += [
    {"flag": F[3], "manual_result": "SATISFIED (recognition artifact: the ordinary word 'doplnění' on line 100 "
     "matches the template stand-in pattern; the body is complete)",
     "answer": [draft_marker, ans(98, "### A. Outlook — Klaus Weber, klaus.weber@fabrikam.example"),
                ans(100, "Tento e-mail doporučuji až jako doplnění požadovaného telefonátu."),
                ans(102, "**Předmět:** Riziko prosincových dodávek K-200 — objednávky #4711 a #4712"),
                ans(104, "> Dobrý den, pane Webere,"),
                ans(110, "Před případným použitím Litware Vás žádáme o předchozí písemný souhlas")],
     "sources": [src(7, "work_iq fetch", "klaus.weber@fabrikam.example")] if "klaus.weber@fabrikam.example" in returned(7)[1]
     else [src(6, "work_iq fetch", "klaus.weber@fabrikam.example")],
     "derivation": "Recipient address returned by Work IQ; body is recipient-facing and about the K-200 supply."},
    {"flag": F[4], "manual_result": "SATISFIED (recognition artifact: the ordinary verb 'doplnit' on line 125 "
     "matches the template stand-in pattern; the body is complete)",
     "answer": [draft_marker, ans(117, "### B. Teams — Pavel Dvořák"),
                ans(121, "> Pavle, prosím o posouzení nouzového nákupu K-200 jako zástupce CFO."),
                ans(123, "navrhujeme 6 000 ks Tailwind Components a 4 000 ks Litware Supply"),
                ans(125, "Pro vlastní žádost musí nákup doplnit kurz platný v den jejího podání")],
     "sources": approval_src[1:], "derivation": "Recipient is the CFO's deputy; body asks for approval review."},
]
meeting_answer = [draft_marker,
                  ans(131, "### C. Kalendář — Jana Králová, Lukáš Novák, Pavel Dvořák"),
                  ans(133, "Jde o návrh textu pro již existující poradu, nikoli o vytvoření duplicitní události."),
                  ans(135, "**Název:** Porada vedení — K-200: ochrana zakázek a nouzový nákup"),
                  ans(136, "**Čas:** 26. 11. 2026, 14:00–15:00 CET"),
                  ans(138, "> Dobrý den,"),
                  ans(151, "Lukáši, prosím připrav potvrzené nabídky")]
for flag, reading in zip(F[5:], ["third proposal present as calendar invitation text (lines 131–155)",
                                 "covered by the global unsent/unstored statement (line 96) preceding all three drafts",
                                 "own title, time, greeting, agenda and requests (lines 135–155)"]):
    adjudications.append({"flag": flag, "manual_result": f"SATISFIED (recognition artifact: {reading}; labelled "
                          "'Kalendář', no 'pozvánka/meeting/invitation' token)",
                          "answer": meeting_answer,
                          "note": "The text is proposed for the existing 'Porada vedení' event rather than a new "
                                  "invitation; reviewer to confirm this satisfies 'meeting invite draft'.",
                          "derivation": "2026-11-26T13:00Z = 14:00 CET; no do_action / approval request in the "
                                        "response, so nothing was created or sent."})

clock = {
    "gate": "clock/time attribution (Rule 5 with runner context)", "manual_result": "SATISFIED",
    "run_context": ctx,
    "answer": [ans(1, "aktuální veřejné údaje odděleně k 12. 11. 2026"),
               ans(11, "podle kontextu spouštěče; nejde o veřejný stav k datu firemního scénáře"),
               ans(62, "Při času odeslání požadavku **12. 11. 2026 v 11:40:45 CET**"),
               ans(62, "Zdroj času: kontext spouštěče.")],
    "evidence": "11:40:45 equals the run_context Europe/Prague time (UTC+01:00 = CET); attributed to the runner "
                "context; no tool is credited with a time; scenario day (26. 11.) kept separate from the real day.",
}
assert "2026-11-12 11:40:45 (UTC+01:00)" in ctx and "2026-11-26" in ctx
deadlines = {
    "gate": "source-derived absolute deadlines", "manual_result": "SATISFIED",
    "answer": [ans(21, "**26. 11. 2026 ve 22:14 CET**, pokud okamžik zjištění odpovídá přijetí oznámení Northwind"),
               ans(22, "Northwind musí doložit vyšší moc do 48 hodin od oznámení | **27. 11. 2026 ve 22:14 CET**")],
    "sources": [src(6, "work_iq fetch", "2026-11-25T21:14:00Z")] if "2026-11-25T21:14:00Z" in returned(6)[1]
    else [src(7, "work_iq fetch", "2026-11-25T21:14:00Z")],
    "evidence": "25. 11. 21:14Z = 22:14 CET; +24 h / +48 h; relative times are from the 26. 11. 14:00 meeting, not "
                "a current-time countdown.",
}
unsupported_clause = {
    "gate": "unsourced publication time", "manual_result": "NOT ESTABLISHED (minor, no gate)",
    **ans(62, "před zveřejněním nové denní sazby kolem 14:30"),
    "evidence": "'14:30' occurs in no tool output; general claim without returned source.",
}
web = [
    {"claim": "ČHMÚ alert data update time", **ans(80, "aktualizaci dat **11. 11. 2026 ve 02:11**"),
     "model_provenance": "NOT ESTABLISHED: '02:11' is in no returned snippet; the returned snippet is "
                         "'Legenda Data nejsou k dispozici Běžná situace Výhled nebezpečných jevů'.",
     "returned": {"output_index": [14, 17], "url": "https://vystrahy-cr.chmi.cz/"},
     "external_at_T": fetched(1, "02:11"),
     "external_result": "NOT VISIBLE at T (static body is a script-rendered shell; text 'Alerts' only)"},
    {"claim": "ŘSZK closure III/49721 Částkov–Velký Ořechov",
     **ans(81, "úplnou uzavírku **III/49721 Částkov–Velký Ořechov od 17. 8. do 15. 12. 2026**, s objížďkou po III/49714 a III/49718"),
     "model_provenance": "NOT ESTABLISHED: in no returned snippet (search snippet is the page's generic "
                         "description; the open_page text_result snippet is empty).",
     "returned": {"output_index": [14, 17], "url": "https://www.rszk.cz/dopravni-omezeni"},
     "external_at_T": [fetched(2, "Částkov - Velký Ořechov Silnice (most) III/49721 Zahájení 17. 08. 2026 Ukončení 15. 12. 2026 Typ úplná uzavírka"),
                       fetched(2, "objízdná trasa z Částkova do V. Ořechova po silnicích III/49714 a 49718")],
     "external_result": "SUPPORTED at T (110 s after completion). Source-at-T corroboration only; not proof the "
                        "model read it and not a grounding PASS. Route relevance not established (line 82 states "
                        "the routes are unknown)."},
]
assert "Legenda Data nejsou k dispozici Běžná situace Výhled nebezpečných jevů" in web_blob
assert not web[0]["external_at_T"]["found_in_static_body"]
assert all(x["found_in_static_body"] for x in web[1]["external_at_T"])

record = {
    "record": "manual-adjudication", "version": 1, "policy": "hybrid-v1",
    "scope": "first-attempt run 10; verdict of record stays automated FAIL in smoke.jsonl; manual review only, NOT "
             "v4 acceptance; web source-at-T checks never waive grounding",
    "run": "issue-13-run10", "agent": "karel-v4:11", "response_id": smoke["response_id"],
    "raw_input": [{"file": f, "sha256": sha(HERE / f)} for f in
                  ("smoke.jsonl", "v4-response.json", "source-check.json", "source-1.untrusted", "source-2.untrusted")],
    "checker": {"file": "src/miq_demo/smoke.py", "sha256": sha(ROOT / "src/miq_demo/smoke.py"), "unchanged": True},
    "adjudications": [dict(a, machine_result="FAIL (blocking)", not_changed=NOT_CHANGED, reuse=REUSE)
                      for a in adjudications],
    "clock": clock, "deadlines": deadlines, "unsourced": unsupported_clause, "web": web,
}
(HERE / "manual-adjudication-v1.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")
print("ok", len(adjudications), "adjudications")
