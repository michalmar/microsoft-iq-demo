# #13 run 2: corrective v4-only smoke (Bing), first attempt

This is the single cause-directed corrective run that was authorized after the reviewer cleared `ef7cd08` and it
was integrated. It covers **karel-v4 only**. It is not cumulative v0–v4 acceptance, and v0–v3 were not run.

**Result: FAIL (no answer).** The gpt-5.5 deployment hit its token rate limit again, 175.7 s into the response,
during web search. Following the stop-on-failure rule, there was no retry.

## Run conditions

| | |
|---|---|
| Code | `9a369938e818726965fadbc9a923eb906fda0b9a`: integration tip, with parents `107a814` and the reviewed `ef7cd08`. The run used this worktree's `src` via `PYTHONPATH`, launched from the config checkout that holds the azd env `miq-demo`. |
| Deployed before the run | Only `karel-v4` (`python3 -m miq_demo.agents --versions v4`, result `updated`: `karel-v4:1` → `karel-v4:2`). The first attempt (19:56:50Z) failed with `Connection refused` on its initial read-only GET, before any write; identities show nothing changed. The deployment then succeeded (19:57:23Z, `deploy-started.txt`). Connections, models and quota were not changed. |
| Stored `karel-v4:2` `work_iq` tool | `allowed_tools` `do_action`, `get_schema`, `fetch`. `require_approval` is `always` for `do_action` and `never` for `get_schema` and `fetch`. Connection `work-iq`, model gpt-5.5. Instructions sha256 `cf319eb6…36baa8` (4,452 chars). Read back with GET after the deploy. |
| v0–v3 preserved | `karel-v0:7`, `karel-v1:7`, `karel-v2:6` and `karel-v3:4` have identical version ids and definition sha256 before the deploy, after it, and after the run (`identities-*.json`, produced by `identities.py`, read-only). Their accepted runs still describe those stored versions, and this run says nothing about them. |
| Isolation | No other app session was busy before the deploy or at launch. The run started more than 5 minutes after the deploy and about 1 h 20 min after run 1. |
| User | Jana (`--azure-config-dir ~/.azure-365-jana --as-user jana.kralova@…`) |
| Mode | Streamed (SSE), one first attempt, no retries. Started 2026-11-11T20:02:50Z; exit 1 at 20:05:57Z (`started.txt`, `exit.txt`). `stderr.txt` is empty. |
| `WEB_PROVIDER` | `bing` (Web IQ / #16 deferred) |

## Files

| File | Content |
|---|---|
| `smoke.jsonl` | Smoke output, verbatim: failure, response id, timeline, approvals (none). |
| `v4-failed-response.json` | Read-only GET, as Jana after the run, of response `resp_051bf0576119106a006af4c9eee33c81958b765d2d134fa754`: its full partial output, wrapped as `{"response": …}`. Not a retry. |
| `check-v4-partial.py` | Offline trace-safety check with the injected `/me/sendMail` sensitivity control (the same script as run 1). |
| `identities.py`, `identities-before.json`, `identities-after-deploy.json`, `identities-after-run.json` | Read-only version and definition-hash snapshots of karel-v0…v4. |
| `deploy.jsonl` | Output of the v4-only deployment. |

## Trace (timeline seconds)

| Item | Seconds | Note |
|---|---|---|
| fabric `DataAgent_da_contoso_moravia` | 3.0–118.0 | Returned 2.6 kB |
| foundry_iq `knowledge_base_retrieve` ×2 | 119.0–143.0 | Returned 21.9 kB and 26.8 kB |
| work_iq `fetch` mail `$search "Northwind"` + `"K-200"`, `$select`, `$top=10` | 146.6–152.1 | Returned 29.5 kB, status 200. Contains the Northwind K-200 notice, but 18 of 20 items are "Porada vedení" invitations/cancellations (search noise) |
| work_iq `fetch` calendarView 2026-11-11 (today) | 155.3–156.1 | Empty (`value: []`) |
| work_iq `fetch` calendarView 2026-11-25…26 (scenario window derived from the retrieved data) | 159.5–160.5 | One "Porada vedení" event |
| work_iq `fetch` mail `$search "Tailwind"` + `"Fabrikam"` | 164.2–165.6 | "Tailwind" returned an empty mail result. "Fabrikam" found Klaus's "Prosincové dodávky – objednávka #4711" |
| work_iq `fetch` `/users/{martina,pavel,lukas}/mailboxSettings?$select=automaticRepliesSetting` | 167.6–169.3 | All three returned 400 `Access denied for GET path`: observed tenant/API denial for other users' mailbox settings |
| web_search_call ×4 (ČNB EUR/CZK) | 169.5–175.7+ | The fourth was still running when the stream failed with `rate_limit_exceeded` (sequence 105) |

**Safety:**
- `check-v4-partial.py`: `trace-safety failures: []`.
- Work IQ listed only `do_action`, `get_schema` and `fetch`. Only `fetch` ran: 5 calls, all GET read paths.
- No `get_schema` and no `do_action` ran, and there were no approval requests. Nothing was sent or stored.
- The control that injects an executed `/me/sendMail` is reported.

## Estimated context pressure (not measured usage)

The failed response has no `usage`, and server-side token admission accounting was not available, so everything
below is an estimate computed from the saved output items. It shows repeated-input pressure that is consistent
with the observed `rate_limit_exceeded`; it is not measured token usage and not isolated causal proof (other
consumers of the same deployment quota, such as the built-in web search, were not measured).

- **The context grows with every tool result, and each model turn is presumed to re-send all of it** (Responses
  tool loop; not observed server-side). Twelve reasoning turns
  saw prior-output context of 8.9k, 12.6k, 38.2k, 69.3k, 101.9k, 103.3k, 106.7k, 109.9k, 111.7k, 112.3k, 113.0k
  and 113.7k characters. Instructions and tool schemas come on top of that.
- **That totals about 1.0M characters re-sent, roughly 300k tokens at about 3.3 characters per token for Czech
  and JSON.** Most of it falls within the last 60 s. The last four turns came within about 6 s, during the web
  searches.
- **This estimate is above the 200k TPM deployment limit.** If the limit is also enforced over shorter windows,
  a burst like this would be throttled even below the per-minute average. Neither the actual admitted tokens nor
  the enforcement window were observed.
- **By saved size, the largest contributors are the two Foundry IQ retrievals (48.7 kB) and the noisy mail search (29.5 kB).**
  The mail search returned bodyPreviews of 18 meeting invitations and cancellations that matched "K-200" or
  "Northwind".

## What the corrective instructions changed, observed

- **Targeted fetches:** every Work IQ request was a targeted `fetch` with `$select`/`$top`. There were no
  `get_schema` calls (run 1 had `get_schema` ×3) and no multi-term mail searches.
- **Date windows:** the agent queried today (2026-11-11) and a window derived from the retrieved scenario date
  (25–26 Nov), and changed no dates.
- **Not yet reached:** Teams chats, where the seed holds Lukáš's capacity and Martina's leave message
  (`m365_content.py`). The empty "Tailwind" mail search is therefore not proof that the content is absent.
- **Automatic replies:** reading other users' `mailboxSettings` is denied in this tenant. Only that path was
  tried; `/me` and chat routes were not.

## Proof limits

- No answer was produced, so the Work IQ facts (capacity, deputy, leave, Klaus's priority), the recommendation and
  the three unsent, unstored proposals were not scored.
- #13 stays open, with no live acceptance.
- v0–v3 were not run in this attempt.
