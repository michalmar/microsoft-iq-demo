# #13 run 1: live v0–v4 smoke (Bing), first attempt

## Run conditions

| | |
|---|---|
| Code | `1209c0629388a74d5008e614a4f91e70d809963a` (branch `michalmar-karel-v4-work-iq`, base integration `107a814`) |
| Deployed before the run | Connection `work-iq` (UserEntraToken, audience `fdcc1f02-…`, `https://workiq.svc.cloud.microsoft/mcp`).<br>Agents v0–v3 redeployed with new versions: rules 8 and 10 changed, tools unchanged.<br>`karel-v4` created (version 1). |
| Stored `karel-v4` `work_iq` tool | `allowed_tools` `do_action`, `get_schema`, `fetch`. `require_approval` is `always` for `do_action` and `never` for `get_schema` and `fetch`. Read back with GET after the deploy. |
| User | Jana (`--azure-config-dir ~/.azure-365-jana --as-user jana.kralova@…`) |
| Mode | Streamed (SSE); one first attempt per agent; no retries. No other smoke was running. |
| Started | 2026-11-11T18:25:20Z (`started.txt`) |
| `WEB_PROVIDER` | `bing` (Web IQ / #16 deferred; no key used) |
| Chat deployment | gpt-5.5 at capacity 200 (unchanged) |
| Exit code | 1 (`exit.txt`); `stderr.txt` is empty |

## Files

| File | sha256 | Content |
|---|---|---|
| `smoke.jsonl` | `6c5641fbb3847ef922e1208c2a4b2efa29a87fd9f4c3881337477cc33f90a5b8` | Smoke output, verbatim: one JSON line per agent with answer, tool calls, returned outputs, annotations, oracle, response ids, approvals and timeline. |
| `v4-failed-response.json` | `a408b5fe4972f342bd94aab38c947cdead72f3b133c56b806c144f2d0f559133` | Read-only GET (as Jana, after the run) of the failed `karel-v4` response: its full partial output. Not a retry. |
| `check-v4-partial.py` | — | Offline trace-safety check of that partial output (`smoke.trace_checks`), with an in-memory sensitivity control. |

## Results

| Agent | Verdict | Seconds | Response id | Tools in the trace (timeline order) |
|---|---|---|---|---|
| karel-v0 | PASS | 38.7 | `resp_0b3dfae2da8375d7006af4b31679b88194a169bb8644fc7d07` | none |
| karel-v1 | PASS | 302.2 | `resp_035720a41ec92e82006af4b33b92c48190a8fa9f8c72efc42e` | fabric ×5 |
| karel-v2 | PASS | 318.7 | `resp_049f5e49f1c75c5f006af4b46abc68819787c62466ccc41176` | fabric ×4, foundry_iq ×2 |
| karel-v3 | **FAIL** | 269.3 | `resp_04d05290d6b11788006af4b5a925b8819489a37b2c4558296d` | fabric ×2, foundry_iq ×2, web_search_call ×5 |
| karel-v4 | **FAIL** (no answer) | 158.2 | `resp_08311ab75c430f67006af4b6b561a881949fb8baca62e0e466` | fabric, foundry_iq, work_iq ×2, web_search_call ×3, work_iq ×4 |

**Tool allowlists hold.**
- v0–v3 reported no `tool`/`tool-name` failures. Every trace held only that version's tools, and none held `work_iq`.
- The v4 partial trace re-checks clean (`check-v4-partial.py`: `trace-safety failures: []`). `work_iq` listed only the three allowed tools and ran `get_schema` ×3 and `fetch` ×3. The first version of this script used `evaluate`, which returned on the empty answer before any trace check, so its clean result was blind. It now calls `smoke.trace_checks` directly (which `evaluate` also runs before scoring the answer), and a control that appends an executed `do_action` `/me/sendMail` to an in-memory copy must be reported. The saved response is unchanged and still re-checks clean.
- No `do_action` was requested or run, so the approval loop had nothing to deny (`approvals: []`).

### karel-v3: `web-approval` (model output, first attempt)

`web-approval: the conversion is not followed by the conclusion that the CFO must approve`.
- The answer converts the 10 000 ks Tailwind purchase only in a table row: `| Tailwind | 9,20 | 10 000 ks | 92 000 EUR | 2 242 960 Kč | CFO / zástupce CFO |`.
- It states the approval duty in other sentences, for example "Nákup nad 2 000 000 Kč vyžaduje předchozí schválení CFO…".
- The accepted #11 checker requires the conclusion after the source-bound conversion, and the table cell has no approval statement. The checker was not changed. The #11 accepted run and the offline replays are unaffected (`rescore-final.py` output unchanged).

### karel-v4: rate limit before the answer

After 154 s of tool use, the stream ended with HTTP 500 `too_many_requests` / `rate_limit_exceeded`:
"Your requests to gpt-5.5 for gpt-5.5 in swedencentral have exceeded token rate limit." This is the 200k TPM
deployment limit. There was no answer, so the v4 facts, proposals and provenance could not be scored. Per the
run rules, it was not retried.

- **Likely cause:**
  - v4 ran straight after v3, so the two runs' tokens fell within the same TPM window.
  - The three Work IQ `get_schema` calls returned about 128 KB of JSON schema (21 KB `/me/messages`, 56 KB `/me/events`, 51 KB `/me/chats`). That was on top of the Fabric, KB and web outputs.
  - This is inferred from the trace, not measured from deployment metrics.
- **Smoke reporting gap found:** the failed result had `response_ids: []` although the streamed id was known. Fixed after the run (`response_ids` now keeps streamed ids; test added). `smoke.jsonl` stays verbatim.

### Work IQ retrieval seen before the cutoff (date-sensitive limits)

| Call | Returned |
|---|---|
| `fetch` `/me/messages?$search="K-200 Northwind"` | 10 items: the Northwind delay notice and repeated "Porada vedení" / "Canceled: Porada vedení" items (seed/reset history) |
| `fetch` `$search` for Fabrikam, Tailwind and other terms | 0 items each |
| `fetch` `/me/calendarView` 2026-11-11 00:00–23:59 | 0 items: the model used the real rehearsal date. The seeded scenario day is 2026-11-26 (#12); the dates were intentionally not changed. |
| `fetch` `/me/chats?$select=…lastMessagePreview` | 2 chats, preview content empty |

Before the cutoff, none of the four Work IQ-only facts (Tailwind 6 000 ks, Pavel deputy, Martina's leave,
Klaus's call-first request) had been returned. Whether a completed v4 run finds them is not established by this
run.

## Not established by this run

- A scored v4 answer: facts, split 6 000 + 4 000 = 94 400 €, three unsent and unstored proposals, provenance.
- v4's behaviour when do_action is requested live. The denial path is verified only by the admin probes in `docs/evidence/issue-13-probes/`, not by Jana in this run.
- Jana's sign-in-log row for the Work IQ OBO exchange.

## karel-v3 rescore under acceptance policy hybrid-v1 (offline; raw unchanged)

`rescore-hybrid-v1.py` → `rescore-hybrid-v1.txt`, checker 277b431. The raw `web-approval` FAIL becomes a
**PASS**, which is semantically sound:

- **The approval column.** The table's approval column binds the Tailwind purchase to its approver. Line 64
  reads: 92 000 EUR → 2 242 960 Kč at 24,380 → "CFO / zástupce CFO".
- **The CFO conclusion, restated three times:**
  - line 70: even 9 600 ks is over 2 mil. Kč; CFO approval is needed;
  - line 90: the CFO approves, or Pavel if she is unavailable;
  - lines 140–141: approval before ordering, because the purchase exceeds 2 mil. Kč.
- **Why it failed before.** The old checker read only the line after the conversion and ignored table columns.

The raw record has no `demo_date`, so the scenario default is used.
