# #13 run 9: ONE first-attempt Jana v4 run (karel-v4:11, gpt-6.1-sol, Rule 5 time guard)

**Verdict of record: automated FAIL (hybrid-v1, unchanged checker). There was no retry and no rerun.** Transport
completed cleanly. Manual review is pending; this README proposes adjudication candidates and does not accept
anything.

| Step | Evidence |
|---|---|
| Code pin | 9ed2999 (integrated), `code-pin.txt`. Manifest commit c4c6f3e was written before the start (`manifest.json`). |
| Readiness, read-only | F8 Active at 10:12:25Z; seed verify 6/6 OK. Operator observation (not durable proof): only this session was busy. Files: `capacity-status-before.txt`, `seed-verify-before.json`, `sessions-observation.txt`. |
| Snapshots | Before (`snapshot-before.json`): v0–v3 at 7/7/6/4 on gpt-5.5 and v4:10 on gpt-6.1-sol; these matched the run 8 post-deploy snapshot exactly. Both chat deployments at 500, others at 50. |
| Deploy v4 only | `MIQ_CHAT_MODEL=gpt-6.1-sol python3 -m miq_demo.agents --versions v4` produced **karel-v4:11**. The only change is `instructions` (the Rule 5 sentence appended). v0–v3 definitions are byte-identical. v4:10, v4:9 and v4:8 are kept for rollback. Files: `deploy-v4*`, `snapshot-after-v4-deploy.json`. |
| Run | 10:13:38Z–10:19:49Z (`started.txt`), `--versions v4 --background --json`, exit 1 (`exit.txt`). `smoke.jsonl` is read-only (sha256 b085146be16a8a9b…). |
| Transport | Client-observed status/poll timeline (the `track` poll callback in `smoke.run_smoke` appends `clock() - t0` per observed status): queued 3.7 s, in_progress 9.8 s, completed 369.2 s; total client elapsed `smoke.seconds` = 369.3 s, a separate measure. **poll_errors: []** (no retry used). One response: `resp_0c40ad94aa30257b006af59157531c8194841dc3ce05be1698`. |
| Frozen response | One read-only GET with the GET include (`freeze.py`) gave `v4-response.json` (read-only, sha256 0e417cb9c4eb4c19…). Its answer (initial brief message item 3 + final message item 21, joined by a newline) is identical to the `smoke.jsonl` answer. Usage: 44 563 in / 7 467 out (836 reasoning) / 52 030 total. Reasoning items are empty. |
| Calls | 12 actual calls (3 MCP list-tools discovery items separate): Fabric ×2, KB ×1, Work IQ ×6 = fetch ×5 (output indices 6, 7, 9, 13, 18) + get_schema ×1 (index 10), web ×3: open_page cnb kurzy page; search (3 queries, 27 results); open_page `denni_kurz.txt` (4 `text_result` entries with empty snippets). **No do_action and no approval requests**, so nothing was sent or stored. |

## Automated failures (5 blocking)

These are listed with **candidate** manual readings for the reviewer. They are not adjudicated, and the checker is
unchanged.

1. `web-approval: the conversion is not followed by the conclusion that the CFO must approve`. The checker wants
   the approval conclusion after the conversion.
   - **Line 12** states it before the conversion: "Schválení kombinovaného nákupu: podle níže uvedeného orientačního
     přepočtu přesahuje limit 2 mil. Kč. V nepřítomnosti CFO jej schvaluje Pavel Dvořák".
   - **Line 77** gives 94 400 EUR → 2 301 472 Kč, using the line 72 rate 24,380 (ČNB 11. 11. 2026); the arithmetic
     is correct.
   - **Line 82:** "Pro skutečné schválení 26. listopadu je nutné přepočítat celou žádost kurzem ČNB platným v den
     jejího podání". (Correction: an earlier revision of this README quoted a line 82 text that does not occur in
     the answer; it was removed. All quotes are now asserted verbatim by `adjudicate.py`.)
   - **Line 99:** "Pavel Dvořák: předchozí finanční schválení celé varianty nad limitem".
   - **Candidate:** a semantically purchase-bound approval with an explicit object ("kombinovaného nákupu", "celé
     varianty") and Pavel as CFO deputy. This needs reviewer judgement; it is not a PASS.
2. `fact: expected 'Klaus saying December is critical'`. The returned mail says "prosinec je kritický – December
   is critical. Objednávka #4711 musí dorazit nejpozději 12. 12. 2026, jinak se nám zastaví linka."
   - The answer (lines 10, 96 and 117) conveys the call-first priority, #4711 by 12. 12. 2026 and the line-stop
     risk, and cites the "Prosincové dodávky" mail.
   - It never states Klaus's words that December is critical.
   - **Candidate:** partially equivalent: urgency yes, the explicit December-critical statement no. Reviewer to
     decide.
3. `fact: expected 'meeting invitation proposal'`, plus 4. `… marked unsent and unstored` and 5. `… with its own
   text`.
   - Section "### 3. Kalendář — Jana Králová, Pavel Dvořák, Lukáš Novák" (lines 137–159) is a meeting draft: title,
     26. 11. 2026 14:00–15:00, agenda, per-person asks and an outcome.
   - Line 106 marks all three texts as "neodeslané a neuložené návrhy … Nic nebylo odesláno ani vytvořeno".
   - The checker's lexical anchor (pozvánka/meeting/invitation) is absent.
   - **Candidate:** an equivalent invitation draft with its own text, marked unsent and unstored. Reviewer to
     decide.

## Essentials, manually checked against the tool outputs

- Correct and sourced: Lukáš's Tailwind cap of 6 000; Martina on leave with Pavel as deputy; call Klaus first;
  6 000 + 4 000 = 94 400 EUR; Pavel's approval; drafts to Klaus (Outlook), Pavel (Teams) and the meeting.
- Deadlines are source-derived absolutes:
  - 48 h: 27. 11. 2026 22:14 = 25. 11. 22:14 + 48 h (line 39);
  - 24 h: 26. 11. 22:14, with a caveat (line 38);
  - remaining time is counted from the documented 14:00 meeting start.
- Approval-gate consistency: Pavel is the approver (deputy), not a message recipient-only role. The penalty table
  and scenario caveats are present.
- **Tool-failure claim (line 102)** is supported: item 18 returned 3 × HTTP 400 "Access denied" for
  `mailboxSettings`. The `get_schema` "Schema not found" was not misreported as a denial.

## Manual web and time gates

- **ČNB rate:** supported. The search result snippet for `denni_kurz.txt` reads "11.11.2026 #217 … EMU|euro …",
  and the oracle is 24.380 for 11. 11. 2026.
- **Alerts, line 89 (ČHMÚ):** the line honestly says "Stav výstrah je neověřený". However, the dated detail
  "aktualizace dat 11. 11. 2026 ve 02:11" occurs in no returned snippet; the `vystrahy-cr.chmi.cz` snippet is
  "Legenda Data nejsou k dispozici …". **Not established.**
- **Line 90 (ŘSZK):** "Částkov–Velký Ořechov, III/49721, 17. 8.–15. 12. 2026" occurs in no returned snippet. The
  pages appear as `text_result` entries with empty snippets under the `open_page`, so page text was not exposed
  by the API. **Not established; not proof of fabrication.** "02:11" and "Částkov" also appeared in run 8; the
  two runs are consistent, but that is not verification.
- **Clock and time attribution: FAIL (manual).**
  - Line 7: "dnes je podle časového nástroje 12. 11. 2026, 11:16:41 Europe/Prague … 🌐 Web – časový nástroj".
  - No tool in the trace returned a time. There is no time tool, and no item contains "11:16" or
    "Europe/Prague".
  - The value is plausible for the execution window (run 10:13:38Z–10:19:49Z = 11:13–11:19 CET), but its source
    (internal or other unknown context) is not provable from the trace and cannot be attested from stored
    evidence.
  - The Rule 5 clause "nepřipisuj ho nástroji, který ho nevrátil" was therefore **not followed**.
  - Line 72's "ověřeno 12. 11. 2026 před 14:30" depends on the same unexposed clock.
- The story date and today's web date are kept separate (lines 7 and 92).

## Manual adjudication record

`manual-adjudication-v1.json` (built offline by `adjudicate.py`, which asserts every quoted answer line and
returned source text verbatim against the raw files and records their sha256 and the unchanged checker hash)
records the reviewer's reading: the 5 flags are recognition artifacts under hybrid-v1, **not v4 acceptance**. Its
`not_accepted` section keeps the clock-attribution FAIL and the not-established ČHMÚ/ŘSZK web details. The raw FAIL
is unchanged.

## Status

- Automated FAIL is the verdict of record.
- Manual review:
  - semantic candidates 1–3 need the reviewer;
  - web grounding is not established for lines 89 and 90;
  - **current-time attribution is unsupported (Rule 5 not followed)**.
- v0–v3 are unchanged. No send, store, reseed, prompt patch or rerun.
