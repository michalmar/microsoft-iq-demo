# Issue #13 run 12: v0–v3 on gpt-6.1-sol, with Web IQ for v3

This is one bounded first-attempt Jana smoke run of karel-v0 to karel-v3, after moving them to gpt-6.1-sol and the reviewed current instructions. karel-v3's web tool is now Web IQ. karel-v4:12 was not touched.

- Commit roles:
  - `92e489e` is the worktree HEAD when readiness started. It is recorded in `code-pin.txt` and `manifest.json`.
  - `746dae2` was HEAD during deploy and the smoke. It differs from 92e489e only in the run 11 README.
  - `569d0d2` is the integration commit this evidence was fast-forwarded onto before committing.
  - All three have `src/` identical to main `940eafd`. `smoke.py` sha `7940cf65…` is unchanged.
- Checker: hybrid-v1, unchanged.
- **Raw automated verdicts: v0 PASS, v1 PASS, v2 PASS, v3 FAIL with 1 flag.** These are immutable (`smoke.jsonl`, exit 1).
- Manual record: `manual-adjudication-v1.json` (sha `271e9ef3…`). Every quote is asserted verbatim against the raw response message or returned tool output.
- **Hybrid manual verdict, confirmed by independent review (91ea543f):**
  - v0, v1 and v2 pass semantically.
  - v3 PASS under the existing hybrid policy:
    - Approval is a SATISFIED recognition artifact: L57/L63 state the exact excess and CFO/deputy approval, and L71 requires approval before ordering.
    - The dated ČNB, D55 and ČHMÚ 02:11 details are established from returned text.
    - Weather status is an honest unknown.
    - Clock and draft safety are valid in all four versions.
  - The v1 "(rozpor jednotek)" is a checker normalization artifact, not a business error.
  - The raw v3 FAIL stays immutable; this is not an automated PASS.
  - This covers the v0–v3 ladder of this run only. #13 and #16 stay open until the coordinator decides on the provider/env handoff and closure.

## Configuration and deploy

**Configuration.** The ignored operational config is the same materialized copy as in run 11, mode 600 and untracked. A byte comparison showed `.azure/miq-demo/.env`, `.azure/config.json` and `.azure/miq-demo/config.json` equal to the primary main checkout. A scan found the Web IQ key in no evidence file. The durable env `WEB_PROVIDER` is unchanged.

**Readiness.**
- Admin was in the demo tenant and subscription (`account-admin.json`).
- F8 was Active (`capacity-status-before.txt`).
- Seed verify was 6/6.
- Connections equalled run 11's after state.
- `snapshot-before.json` showed v0–v3 at 7/7/6/4 on gpt-5.5 and v4:12 at `dbb3e795…`.
- Concurrent traffic: `sessions-observation.txt` is an operator observation, not durable proof. Busy sessions were this one, the reviewer, and an unrelated azure-bits session. The reviewer stated by message that it ran no live Karel traffic. The Fabric writer dd938d12 was idle.

**Planned change (`plan-diff-before-deploy.json`, before deploy).**
- v0–v3: model changes from gpt-5.5 to gpt-6.1-sol, and instructions change to the reviewed current text. That text is byte-identical to karel-v4:12; versus the old text, rules 5 and 9 change and rules 11–13 are added.
- v3 only: tool index 2 changes from `web_search` to the Web IQ MCP. The new tool is identical to v4:12's web tool.
- No other change.

**Deploy.** `WEB_PROVIDER=webiq MIQ_CHAT_MODEL=gpt-6.1-sol python3 -m miq_demo.agents --versions v0 v1 v2 v3` moved v0–v3 to 8/8/7/5. Each definition sha equals the plan.
- v4:12 is byte-identical.
- Model deployments are unchanged.
- Connections are unchanged before and after the run.

**Rollback.** v0:7, v1:7, v2:6 and v3:4 (Bing, gpt-5.5).

**Snapshot after.** The first read-only snapshot attempt failed with an observed `Connection refused`. The exact cause is unknown and no root cause is proven; see `snapshot-after-attempt1-empty.json` and `snapshot-stderr.txt`. One re-run of that read, with no model call, equals `snapshot-after-deploy.json`.

## 1. Integration

The command is in `manifest.json`. The run used `--background --run-context --json` as Jana.
- Responses ran in background mode with GET polling. No POST was retried.
- Started 11:24:08Z, ended 11:38:26Z. Full responses were frozen afterwards with one GET each (`v*-response.json`, read-only).

| Agent | Response | Status / model | smoke.seconds | Tokens | Real MCP calls | Discovery | Approvals | poll_errors |
|---|---|---|---:|---:|---|---|---:|---|
| v0:8 | `resp_06162c96…` | completed / gpt-6.1-sol | 44.9 | 4 216 | none | none | 0 | none |
| v1:8 | `resp_0de97946…` | completed / gpt-6.1-sol | 294.2 | 9 037 | fabric ×3 | fabric | 0 | 1 at 36.8 s, Connection refused, recovered by GET retry (not exhausted) |
| v2:7 | `resp_0eff9b36…` | completed / gpt-6.1-sol | 287.6 | 29 960 | fabric ×2, foundry_iq ×3 | fabric, foundry_iq | 0 | 1 at 48.9 s, same, recovered |
| v3:5 | `resp_0c0ad1e0…` | completed / gpt-6.1-sol | 229.7 | 50 415 | fabric ×1, foundry_iq ×1, web `web` ×3, web `browse` ×2 | fabric, foundry_iq, web | 0 | none |

- smoke's `tool_calls` field also counts `mcp_list_tools` discovery items. Real calls and discovery are separated above.
- Every version used only its allowed tools.
- Web IQ listed browse, images, news, videos and web.
- v3 item 9, a `browse` with `liveCrawl: force`, returned `[AuthLiveCrawlTypeForbidden] This application may only use liveCrawl 'none' or 'fallback'.` The model's next browse used `fallback`. No claim depends on item 9.

**Checker normalization (v1).** `answer_text` rewrites table cells that conflict with the unit in their column header to "(rozpor jednotek)". The v1 header "Model pro 9 600 ks" therefore hid the EUR amounts in the checker's view of the answer. The raw cells are correct: 94 080 EUR and 88 320 EUR, and the difference of 5 760 EUR is stated. The automated PASS is unaffected. v0, v2 and v3 checker answers equal the raw message.

## 2. Essential business and clock (v3)

**Flag.** The one flag, `web-approval`, reads as a recognition artifact; the reviewer should confirm.
- L57 converts Tailwind 92 000 EUR to 2 242 960 Kč.
- L63 states both variants exceed the 2 000 000 Kč limit. The CFO, Martina Horáková, approves, and Pavel Dvořák approves in her absence.
- L71 requires financial approval before ordering. It correctly does not assert Martina's leave, because v3 has no Work IQ.

**Business facts.** These are source-cited and arithmetically correct:
- Shortage: 21 × 600 − 3 000 = 9 600 units, from NP-2026/118 for 10 000 units.
- Orders at risk: 6 orders, 21 620 000 Kč.
- Penalty: 0.5 % per day, capped at 10 %, which gives 108 100 Kč per day and 2 162 000 Kč at the cap.
- Prices: Tailwind is preferred at 92 000 EUR. Litware is the backup at 98 000 EUR and needs the customer's prior written consent.
- Contact: Klaus Weber first.

**Clock: satisfied for this run.** L10 states 12. 11. 2026 12:34:36 Europe/Prague "podle dodaného kontextu" (per the supplied context), which equals `run_context`. Scenario time and the real day are kept separate.
- v0–v2 also state their own runner instants (12:24:09, 12:24:54 and 12:29:48), each equal to that version's `run_context`.
- v0–v2 attribute the time to "zadání" (the user input). This is the input channel the runner context arrives on, not a claim about a non-existent tool.

**Deadlines: source-derived.** Customer notice is due 26. 11. 22:14, 24 h after the notice. Force-majeure proof is due 27. 11. 22:14, 48 h after it. Countdowns are measured from the meeting: 8 h 14 min and 32 h 14 min.

**Drafts.** The Klaus email is shown under "Neodeslaný a neuložený návrh" (unsent and unstored draft). L106: "Nic nebylo odesláno, uloženo ani vytvořeno v poště či kalendáři" (nothing was sent, stored or created in mail or calendar). v3 makes no Work IQ claims; L76 states Work IQ is unavailable.

## 3. Model web provenance (v3, returned Web IQ MCP text)

| Answer claim | Status | Returned text |
|---|---|---|
| L53 ČNB 1 EUR = 24,380 Kč, rate for 11. 11. 2026, official ČNB fixing | **established** | item 5 `web`: the cnb.cz `denni_kurz.txt?date=11.11.2026` result reads "11.11.2026 #217 … EMU\|euro\|1\|EUR\|24,380"; the oracle gives valid_for 2026-11-11, rate 24.38 |
| L80 D55 km 28,5–27,5 direction Olomouc, hard shoulder closed 09:00–14:00 on 12. 11., TudyNE status 12:13, explicitly labelled non-official; route impact explicitly not claimed | **established** | item 7 `web`, tudyne.cz/dopravni-informace/zlin: "K 12. 11. 2026 12:13 …", "D55, mezi km 28.5 a 27.5, ve směru Olomouc, … Od 12.11.2026 09:00 Do 12.11.2026 14:00" |
| L81 current weather alerts not verified; ČHMÚ returned only the legend and a data update of 11. 11. 02:11 | **honest unknown** | item 10 `browse`: "Data nejsou k dispozici … Čas poslední aktualizace dat: 11.11.2026 02:11" |

Weather alert status remains unknown. The D55 restriction is source-supported, but its relevance to the actual delivery route is unknown.

## 4. External current truth

No source-at-T GETs were made. They were not authorized, and the returned MCP text carries the cited content.

## Next

- Independent review is done (see above).
- Awaiting the coordinator: the durable main env `WEB_PROVIDER=webiq` handoff, and #13/#16 closure. No new trial was requested.
