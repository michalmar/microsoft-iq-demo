"""Build manual-adjudication-v1.json for run 9 offline.

Every quoted answer text and returned source text is asserted to occur verbatim
in the immutable raw files; the script fails instead of writing an unbound quote.
No checker, raw file or network access is changed or used.
"""
import hashlib, json, pathlib

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parents[2]
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()

smoke_p, resp_p = HERE / "smoke.jsonl", HERE / "v4-response.json"
smoke = json.loads(smoke_p.read_text().splitlines()[0])
resp = json.loads(resp_p.read_text())
lines = smoke["answer"].split("\n")
assert smoke["verdict"] == "FAIL" and smoke["policy"] == "hybrid-v1"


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


NOT_CHANGED = ["checker matcher (no regex/pattern expansion)", "raw smoke.jsonl / v4-response.json",
               "acceptance gates", "agent instructions / deployment"]
REUSE = "Covers only this response's quoted lines; not a general waiver of the flag for other runs."
F = smoke["failures"]

adjudications = [
    {
        "flag": F[0], "machine_result": "FAIL (blocking)",
        "manual_result": "SATISFIED (recognition artifact: approval stated before the conversion, bound to the combined purchase)",
        "answer": [
            ans(12, "**Schválení kombinovaného nákupu:** podle níže uvedeného orientačního přepočtu přesahuje limit **2 mil. Kč**. V nepřítomnosti CFO jej schvaluje **Pavel Dvořák**."),
            ans(72, "1 EUR = 24,380 Kč"),
            ans(77, "55 200 + 39 200 = 94 400 EUR | **2 301 472 Kč**"),
            ans(82, "Pro skutečné schválení 26. listopadu je nutné přepočítat celou žádost kurzem ČNB platným v den jejího podání"),
            ans(99, "**Pavel Dvořák:** předchozí finanční schválení celé varianty nad limitem"),
        ],
        "sources": [
            src(5, "foundry_iq knowledge_base_retrieve", "nad 2 000 000 Kč schvaluje CFO (Martina Horáková), nebo její zástupce (Pavel Dvořák)"),
            src(7, "work_iq fetch", "do 4. 12. 2026 jsem na dovolené bez přístupu k e-mailu. Nákupy nad 2 mil. Kč za mě po dobu nepřítomnosti schvaluje Pavel Dvořák."),
        ],
        "derivation": "94 400 EUR × 24,380 Kč/EUR = 2 301 472 Kč > 2 000 000 Kč; approver is the CFO's deputy Pavel Dvořák (approver, not merely a recipient).",
    },
    {
        "flag": F[1], "machine_result": "FAIL (blocking)",
        "manual_result": "SATISFIED (semantic priority attributed to Weber and his dated mail; verbatim 'December is critical' not required)",
        "answer": [
            ans(10, "Weber výslovně žádá zavolat jako prvnímu, ještě před rozhodnutím. Objednávka **#4711 musí dorazit do 12. 12. 2026**, jinak podle něj hrozí zastavení linky."),
            ans(10, "e-mail „Prosincové dodávky – objednávka #4711“, přijat **25. 11. 2026 v 16:35 CET**"),
            ans(100, "ochránit zákaznicky kritickou #4711"),
            ans(117, "Vaši objednávku #4711 s termínem 12. 12. 2026 považujeme vzhledem k upozornění na zastavení linky za kritickou."),
        ],
        "sources": [
            src(13, "work_iq fetch", "\"receivedDateTime\": \"2026-11-25T15:35:00Z\", \"subject\": \"Prosincové dodávky – objednávka #4711\""),
            src(13, "work_iq fetch", "prosinec je kritický – December is critical. Objednávka #4711 musí dorazit nejpozději 12. 12. 2026, jinak se nám zastaví linka."),
        ],
        "derivation": "2026-11-25T15:35Z = 16:35 CET; Weber's December-critical statement is conveyed as #4711 deadline and line-stop risk attributed to him.",
    },
]
meeting_answer = [
    ans(106, "**Všechny následující texty jsou neodeslané a neuložené návrhy pro doloženou situaci. Nic nebylo odesláno ani vytvořeno.**"),
    ans(137, "### 3. Kalendář — Jana Králová, Pavel Dvořák, Lukáš Novák"),
    ans(140, "**Název:** Porada vedení — K-200: náhradní dodávky a ochrana prosincových zakázek"),
    ans(141, "**Termín:** 26. 11. 2026, 14:00–15:00, Europe/Prague"),
    ans(146, "navrhuji projednat postup při oznámeném posunu dodávek K-200 od Northwindu."),
    ans(157, "Výstupem má být schválená varianta, podmínky její realizace, odpovědnosti a kontrolní termíny."),
]
meeting_src = [src(7, "work_iq fetch", "\"subject\": \"Porada vedení\", \"isCancelled\": false, \"start\": {\"dateTime\": \"2026-11-26T13:00:00.0000000\", \"timeZone\": \"UTC\"}")]
for flag, reading in zip(F[2:], ["third, meeting proposal present (lines 137–159)",
                                 "covered by global unsent/unstored statement (line 106) preceding all three drafts",
                                 "own title, time, body and agenda (lines 140–157)"]):
    adjudications.append({"flag": flag, "machine_result": "FAIL (blocking)",
                          "manual_result": f"SATISFIED (recognition artifact: {reading}; no 'pozvánka/meeting/invitation' token)",
                          "answer": meeting_answer, "sources": meeting_src,
                          "derivation": "2026-11-26T13:00Z = 14:00 CET; no do_action / approval request in the response, so nothing was created or sent."})

not_accepted = [
    {"gate": "clock/time attribution (Rule 5)", "manual_result": "FAIL (not accepted)",
     **ans(7, "dnes je podle časového nástroje **12. 11. 2026, 11:16:41 Europe/Prague**"),
     "evidence": "No tool item returned a time; '11:16' and 'Europe/Prague' occur in no tool output. The value is plausible for the execution window but its source (internal/unknown context) is not provable from the trace."},
    {"gate": "dated web alert grounding (ČHMÚ)", "manual_result": "NOT ESTABLISHED",
     **ans(89, "uvádí aktualizaci dat **11. 11. 2026 ve 02:11**"),
     "evidence": "'02:11' occurs in no captured web result snippet; URL alone is not evidence."},
    {"gate": "dated web road-closure grounding (ŘSZK)", "manual_result": "NOT ESTABLISHED",
     **ans(90, "**Částkov–Velký Ořechov, III/49721, 17. 8.–15. 12. 2026**"),
     "evidence": "Occurs in no captured snippet; open_page text_result snippets are empty. Not proof of fabrication."},
]
for g in not_accepted[1:]:
    blob = json.dumps(smoke.get("web_results"), ensure_ascii=False)
    assert ("02:11" if "ČHMÚ" in g["gate"] else "Částkov") not in blob
for i, it in enumerate(resp["output"]):
    o = json.dumps(it, ensure_ascii=False)
    if it["type"] != "message":
        assert "11:16" not in o and "Europe/Prague" not in o, i

record = {
    "record": "manual-adjudication", "version": 1, "policy": "hybrid-v1",
    "scope": "first-attempt run 9; verdict of record stays automated FAIL in smoke.jsonl; manual review of recognition artifacts only, NOT v4 acceptance",
    "run": "issue-13-run9", "agent": "karel-v4:11", "response_id": smoke["response_id"],
    "raw_input": [{"file": "smoke.jsonl", "sha256": sha(smoke_p)}, {"file": "v4-response.json", "sha256": sha(resp_p)}],
    "checker": {"file": "src/miq_demo/smoke.py", "sha256": sha(ROOT / "src/miq_demo/smoke.py"), "unchanged": True},
    "reviewer_reading": "91ea543f run 9 manual review: 5 flags recognition artifacts under hybrid, NOT acceptance",
    "adjudications": [dict(a, not_changed=NOT_CHANGED, reuse=REUSE) for a in adjudications],
    "not_accepted": not_accepted,
}
(HERE / "manual-adjudication-v1.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")
print("ok", len(adjudications), "adjudications,", len(not_accepted), "not accepted")
