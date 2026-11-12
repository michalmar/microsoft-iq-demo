# Issue #13 run 6: karel-v4 on gpt-6.1-sol with Fabric Active, FAIL with rollback

The user resumed the F8 capacity and approved the gpt-6.1-sol v4 run, with v0–v3 to follow only if v4 passed. The
code pin is in `code-pin.txt`. The prompts, tools and checker are unchanged from run 4 and run 5; the only
difference is the model. All times are UTC on 2026-11-12.

| Stage | Result | Files |
|---|---|---|
| Readiness | `capacity status` was run before the deploy and printed F8 **Active**, but that output was not saved; `capacity-status-after.json` is a later read-only status (07:37:26, Active). One Jana `warmup --only fabric` call succeeded in 75.1 s (761-character answer); this proves the data agent answered, not the ARM state. App Insights showed no Karel span after 07:12 before the run. | `warmup-*`, `capacity-status-after.json` |
| Deploy v4 | karel-v4:6 → **karel-v4:7**. The only definition change is `model` → gpt-6.1-sol. v0–v3 unchanged (7/7/6/4). | `deploy-v4*`, `snapshot-before.json`, `snapshot-after-v4-deploy.json` |
| ONE v4 run (Jana, `--background`) | `completed` after 360.0 s (queued 2.8 s, in_progress 9.3 s). Response `resp_0501809d0a877803006af56a9a6d488190a7a48b1cf7cfa0ef`. **FAIL: 11 checks.** | `started.txt`, `smoke.jsonl`, `stderr.txt`, `exit.txt` |
| Freeze the response | after the run | One read-only GET of the same response id as Jana (owner). No repost, retry or cancel. | `v4-response.json` |
| Roll back v4 | `MIQ_CHAT_MODEL=gpt-5.5 agents --versions v4` → **karel-v4:8**, a definition identical to v4:6 and v4:4 (sha256 `cbf133fd94f9…`) | `rollback-v4*`, `snapshot-after-rollback.json` |

**v0–v3 were not moved or run, because v4 did not pass.** Both chat deployments remain at 500 units.

## What this run shows

From the frozen response (`v4-response.json`):
- Status `completed`, model `gpt-6.1-sol`, no error.
- Usage: 42,803 input tokens (0 cached, 8,077 cache-write), 6,971 output tokens (626 reasoning), 49,774 total. At
  the retail GlobalStandard rates in `docs/chat-model.md` ($2 input / $10 output per 1M) that is about $0.09 + $0.07
  in model tokens. Cache-write pricing and tool or Fabric costs are not included.
- Actual calls, not counting the three `mcp_list_tools` discovery items:
  - Fabric `DataAgent_da_contoso_moravia` ×2;
  - Foundry IQ `knowledge_base_retrieve` ×3;
  - Work IQ `fetch` ×4 and `get_schema` ×1;
  - web ×2: one `search` with three queries, and one `open_page` of the ČNB rates page, both `completed`.
  The smoke's `tool_calls` list also counts the discovery items.
- There were no approval requests and no draft-safety failures; nothing was sent or stored. The answer labels every
  communication text as unsent and unstored, and says nothing was created in Outlook, Teams or the calendar.

In this run gpt-6.1-sol executed Fabric, Foundry IQ, Work IQ and web tools with Fabric Active. That is consistent
with the run 5 diagnosis, but it does not prove the pause was the only cause of run 5, and it is not proof of every
tool capability.

## Failures (raw verdict; nothing rescored)

| Check | Classification |
|---|---|
| `web-rate` and `web-conversion`: no ČNB fixing and no CZK amount | **Genuine miss.** The model opened the ČNB rates page (`open_page`, status `completed`), but the response does not include page content. The answer says the official rate was not returned and gives no rate. Why the page yielded no usable rate is not visible, and the empty `output` in the smoke projection does not prove the web result was empty. |
| `Pavel approves` and `Teams message proposal to Pavel` (marked and own text) | **Valid temporal reasoning; data-fixture gap, not a model error.** Work IQ returned only Martina's Teams chat "tento a příští týden", sent 11 Nov, which ends about 22 Nov. Jana's `fetch` of Martina's and Pavel's `/users/{id}/mailboxSettings` was denied (statusCode 400, "Access denied for GET path"), so the seeded auto-reply "do 4. 12. 2026" was not reachable. Treating Pavel as conditional for 26 Nov is supported by what was returned. |
| `Klaus saying December is critical` | **Genuine.** The answer cites Klaus for order #4711 with a 12 Dec deadline and "kritická dle zákazníka", but no line attributes December priority to Klaus in matching wording. This is the same open requirement as in run 4. |
| Outlook and meeting proposals: `marked unsent and unstored` and `with its own text` | **Candidate checker false negative.** The texts exist with real bodies under `### 1. Outlook…` and `### 3. Kalendář…` headings. They are marked by one shared paragraph above the section ("Všechny následující texty jsou neodeslané a neuložené návrhy"), which unambiguously covers all three, but the checker does not accept it. Shared scope alone does not explain the Outlook failure: the body also hits the template-placeholder pattern on the ordinary word "doplnění" ("…Tailwind Components a doplnění od Litware Supply"), which is additional supply, not a stand-in. |
| `fact: '21,62'` | **Candidate checker false negative.** The answer gives the total as `21 620 000 Kč`, which equals 21,62 mil. Kč. |

## Corrected replay (offline; raw verdict unchanged)

After independent review, three checker false negatives were corrected test-first: the at-risk total in full
crowns (`21 620 000 Kč`), a label explicitly scoped to all following proposals, and "doplnění od <supplier>" read as
a stand-in. `rescore.py` replays the frozen `v4-response.json` with the saved ČNB oracle; its output is
`rescore.txt`. The corrected replay still FAILS with 6 checks: ČNB rate and conversion (genuine), Klaus's December
priority (genuine), and `Pavel approves` plus the Teams proposal to Pavel (data-fixture gap). In-memory controls
(longer amount, amount in euro, label without forward scope, negated label, label without "neuložené", section
ending before the meeting, deferred stand-in in the Outlook body) each bring their failure back. Historical
replays (#10 run 5, #11 runs 1–2, #13 runs 1–4) give identical output before and after the change.

A later independent audit found that the Klaus classification was a checker false negative. Run 6 attributes the
priority by surname and order deadline ("Weber … u objednávky #4711 požaduje dodání do 12. 12. 2026, jinak podle
něj hrozí zastavení linky", citing his returned mail of 25. 11. 2026 16:35), and the checker required his first
name and the word "prosinec". The checker now accepts that form, bound to the returned mail and its sender/time
check (see [`docs/work-iq.md`](../../work-iq.md)). `replay-klaus-priority.py` is a separate replay. Its output,
`replay-klaus-priority.txt`, shows the Klaus failure resolved, and each control brings a failure back: line stop
removed, wrong order, wrong deadline, wrong person, hypothetical, wrong cited time. `rescore.txt` is kept as
produced with checker 822e9dc. Re-running `rescore.py` with the current checker drops only the Klaus line. Raw
verdict unchanged; run 4's Klaus omission remains genuine (its replay output is unchanged).

The fixture gap is fixed in source: Martina's chat now states the absolute end of her leave (`do {leave_until}`,
the same date as her auto-reply), and `seed`/`reset` soft-delete only her exact earlier seeded text. See
[`docs/workiq-seed.md`](../../workiq-seed.md). This takes effect only after a reseed.

## Comparison with gpt-5.5

Run 4 (gpt-5.5, final rescore) failed only on Klaus's December priority. This is one run of each model under
different conditions, so it is not a model ranking. The user directed v4 back to gpt-5.5 with no further model A/B
trials.
