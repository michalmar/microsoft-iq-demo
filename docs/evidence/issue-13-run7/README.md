# Issue #13 run 7: karel-v4 on gpt-6.1-sol after the audit corrections, FAIL (12 raw checks)

Staged validation requested by the coordinator after audit integration 438b9de. Code pin: `1a4b4923236d1377f7ec588481a60d5f66fd8226`
(438b9de plus `workiq_seed seed --only chat:<key>`). Scenario date 2026-11-26 (recorded `demo_date`). Rehearsal date 12 Nov.

| Stage | Result | Files |
|---|---|---|
| Readiness | F8 **Active** (`capacity status`, 08:20:03Z). Read-only seed `verify`: every item OK except Martina's chat (count 0); exactly one marked meeting at 2026-11-26T13:00Z, attendees Lukáš and Pavel only. No exploratory model prompt or warm-up. | `capacity-status-before.txt` |
| Martina chat only | `seed --only chat:martina`: 1 exact superseded seeded text soft-deleted by Martina, current text posted ("do 4. 12. 2026 … schvaluje Pavel Dvořák"). No mail, automatic-reply or calendar write, so no invitation or cancellation. Verify afterwards: all 6 items OK. | `seed-martina*` |
| Deploy v4 only | karel-v4:8 → **karel-v4:9**: `model` gpt-5.5 → gpt-6.1-sol (2026-09-29, existing 500), `instructions` differ only in reviewed Rule 9. v0–v3 definitions unchanged (7/7/6/4). | `deploy-v4*`, `snapshot-before.json`, `snapshot-after-v4-deploy.json` |
| ONE v4 run (Jana, `--background`) | `completed` after 421.5 s, response `resp_09db435a92c3da02006af5775c81d08193a3ecb36e1a67749a`, no approval requests. **FAIL: 12 checks.** | `started.txt`, `smoke.jsonl`, `stderr.txt`, `exit.txt` |
| Freeze | One read-only GET of the same id as Jana with `include[]=web_search_call.action.sources`. No repost, retry or cancel. | `v4-response.json`, `freeze.py` |

**v0–v3 were not moved or run, because v4 did not pass.** v4 stays at karel-v4:9 (gpt-6.1-sol). Rollback, if
directed: `MIQ_CHAT_MODEL=gpt-5.5 python3 -m miq_demo.agents --versions v4`. Both chat deployments are kept at 500.

## What the frozen response shows

- Status `completed`, model gpt-6.1-sol, no error, 53,015 total tokens.
- Calls (not counting 3 `mcp_list_tools`): Fabric ×2, Foundry IQ ×1, Work IQ ×6, web ×5 (2 `open_page` of ČNB, 3 searches including one calculator).
- The GET `include` worked on this Azure route: each web `search` carries `action.sources`. This is the first live observation; it changes the capture only.
- Rule 9 behaved as reviewed: the answer gives the latest published fixing "pro 11. 11. 2026: 24,380 Kč" (= oracle valid_for 2026-11-11), notes publication around 14:30 and that it is not the 26 Nov rate.
- The corrected Martina chat was used: "dovolenou … do 4. 12. a schvalování Pavlem Dvořákem".
- The answer flags honestly that today is 12 Nov while the sources describe 25–26 Nov. Nothing was sent or stored.

## Failure classification (offline, `classify.py` → `classify.txt`; raw unchanged)

Each probe changes one in-memory representation of the frozen answer; this is evidence for adjudication, not acceptance.

| Raw failure | Classification |
|---|---|
| `stock covers 5 days` | Wording: the answer says "pět dní … 3 000 ÷ 600 = 5". Digits clear it. Candidate false negative. |
| `94 400 €`, `web-conversion: purchase … not stated` | Layout: the total is in a table column headed "Výpočet EUR" without a € on the cell. Candidate false negative. |
| `web-conversion: no CZK amount` | Layout: 2 301 472 is in the column headed "Kč". Adding "Kč" clears it but then exposes `web-approval` (the CFO conclusion is in a later paragraph, cf. the audit's blank-line web-approval finding). Needs adjudication. |
| `web-alerts` | **Genuine miss.** No official ČHMÚ/Dopravniinfo alert was returned; the answer says loading failed and alerts are unverified. |
| 5 × proposal marked / own text (Outlook, Teams, meeting marked) | Layout: the shared label is in the `##` heading ("Komunikace — všechny koncepty jsou neodeslané a neuložené"); as a paragraph under the heading all 5 clear. Candidate false negative. |
| `meeting invitation proposal with its own text` | Unexplained by the probes (heading "Kalendář", subject "Porada vedení"). Needs adjudication. |
| `workiq-time` Lukáš | Format: the answer gives "11. 11. 2026 07:42:45.353 UTC", the returned time to the millisecond; without milliseconds it clears. Candidate false negative. |

No checker or instruction change was made for these; they are held for source-linked offline adjudication.
