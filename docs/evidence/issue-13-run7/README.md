# Issue #13 run 7: karel-v4 on gpt-6.1-sol after the audit corrections, FAIL (12 raw checks)

Staged validation requested by the coordinator after audit integration 438b9de. Code pin: `1a4b4923236d1377f7ec588481a60d5f66fd8226`
(438b9de plus `workiq_seed seed --only chat:<key>`). Scenario date 2026-11-26 (recorded `demo_date`). Rehearsal date 12 Nov.

| Stage | Result | Files |
|---|---|---|
| Readiness | F8 **Active** (`capacity status`, 08:20:03Z). Read-only seed `verify`: every item OK except Martina's chat (count 0); exactly one marked meeting at 2026-11-26T13:00Z, attendees Lukáš and Pavel only. **That pre-seed verify output was not saved; this cell is the operator's record only.** The post-seed verify (6/6) is in `seed-martina.json`. No exploratory model prompt or warm-up. | `capacity-status-before.txt` |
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
| `meeting invitation proposal with its own text` | Recognition (auditor f443720b): the meeting body is complete, but \`_DIRECT_SPEECH\` rejects "Projednáme" while it accepts "Navrhuji projednat". |
| `workiq-time` Lukáš | Recognition: the answer gives "11. 11. 2026 07:42:45.353 UTC", the returned time. **Correction (auditor f443720b):** the \`classify.py\` probe also removed the seconds, so it does not show that milliseconds are the cause. Per the auditor, removing ".353" alone still fails; the checker ignores HH:MM:SS(.sss) and misreads the citation marker "【8:10†…】" on the same line as a time. Removing the citation marker clears it. |

Auditor f443720b adjudicated 11 of the 12 raw flags as recognition artifacts and web-alerts as a genuine failure of the current-day grounding requirement; its ranked report is being amended. Any checker fix will use the auditor's exact controls. No checker or instruction change was made for these; they are held for source-linked offline adjudication.

## Web alerts: genuine miss, reachable on 12 Nov (coordinator question)

The future-dated scenario does not make this check unreachable. Rule 9 asks for alerts *as of today*: web data is
valid for the run day, and the dates from company data must not be changed. The check (`smoke.web_checks`) needs
no 26 Nov alert and no official host. It passes if any weather or transport line cites a URL the web tool
returned, other than cnb.cz. This run's returned sources included traffic and weather pages: `tudyne.cz`
(Zlín traffic), `nehody-uzavirky.cz`, `meteogram.cz` and `meteoskop.cz`. The answer cites none of them.

The raw trace has 2 `open_page` calls, both on cnb.cz, and 3 searches. Two queries targeted the official sites
(`site.chmi.cz "12.11.2026" výstraha`, `site.dopravniinfo.gov.cz Zlín "12.11.2026"`). No search returned a chmi.cz or
dopravniinfo.gov.cz source. There was no `open_page` on either site and no error record. So the answer's claim
"přímé načtení ČHMÚ a Dopravniinfo selhalo" is **unsupported**: no direct load was attempted, and no service failure
is shown. The two URLs it lists as "pokusy" were never returned by the tool, which goes against Rule 9 ("URL, kterou
nástroj vrátil"). The line does correctly warn that today's state must not be used for a future shipment.

"Reachable" here means only that the checker's URL condition could be met on 12 Nov. The returned third-party URLs
do not prove that fresh, dated alert content was available. A 26 Nov alert is not required, and no alert may be
invented to force a PASS. Classification: genuine omission of a reachable alert check. Nothing here is a lexical or layout
issue, and the requirement stays as it is.

## Rescore under acceptance policy hybrid-v1 (offline; raw unchanged)

`rescore-hybrid-v1.py` → `rescore-hybrid-v1.txt` rescored the frozen `v4-response.json` with the checker at
6cd0e21 (smoke.py sha256 `9bed33d7…`; the verdict is unchanged from 277b431, sha256 `666acbb3…`). The output records:

- the policy, and the raw sha256 hashes;
- the response id, scenario date 2026-11-26, and ČNB oracle 24.38 valid for 2026-11-11.

Each assertion is checked against the raws. The jsonl `tool_outputs` keep no call `arguments`, so the full
frozen response is the scoring input. A jsonl rebuild cannot bind Work IQ messages to their fetches.

**Verdict: FAIL, 1 blocking failure: `web-alerts`.** The raw verdict of record (FAIL, 12) stays as is.

The other 11 raw flags clear, each linked to the answer line that satisfies it:

| Answer line | Flags cleared |
| --- | --- |
| 9 | "pět dní" |
| 57 | 94 400 and 2 301 472, in cells under the EUR and Kč headers |
| 77 | the shared unsent/unstored label in the heading |
| 86, 94, 104 | the three proposal bodies |
| 10 | the Lukáš time "07:42:45.353 UTC", with the citation marker no longer read as a time |

Line 62 binds the 301 472 Kč excess to the CFO, or to Pavel in her absence.

The `web-alerts` gap is genuine:

- **What ran.** The two `open_page` calls were both ČNB. Of the three searches, one held ČNB queries, one a
  calculator, and one combined a ČNB query with `site.chmi.cz "12.11.2026" výstraha` and
  `site.dopravniinfo.gov.cz Zlín "12.11.2026"`. Neither official site was opened. See
  [web-alerts-diagnosis.md](web-alerts-diagnosis.md).
- **What was returned.** No ČHMÚ or Dopravniinfo URL was returned. The returned third-party weather and traffic
  pages were never cited. Being returned does not prove fresh, dated alert content was available.
- **The unsupported claim.** Line 75 says direct loading of ČHMÚ/Dopravniinfo failed. Only site-restricted
  searches ran: no `open_page` of either site and no error. "The search returned no official page" would be
  supported; "loading failed" is not.

No future 26 Nov alert is required, and none is invented.
