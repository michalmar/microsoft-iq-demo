# Issue #13 run 1: offline analysis of the v4 failure

This analysis is offline only. It used no agent runs, capacity changes or tenant changes.

Inputs:
- `smoke.jsonl` (the v4 timeline)
- `v4-failed-response.json` (a read-only GET as Jana)
- Azure Monitor metrics (read-only ARM)
- `docs/workiq-seed.md`
- `src/miq_demo/scenario.toml`

## 1. Why the run failed: token pressure

### The error

The stream ended at about 154 s with HTTP 500 `rate_limit_exceeded` on the `gpt-5.5` deployment (200K TPM). In Azure Monitor, `AzureOpenAIRequests` for the v4 minute bucket shows status **429**. There is no 500, so the 500 is the agent service wrapping the deployment's 429. The stored response has `usage = null`.

### What the agent re-sent

Each model iteration re-sends the whole conversation so far. Token counts below are estimated with tiktoken `o200k_base` on the stored output items, plus about 3.3K tokens for the instructions and tool lists. They are estimates, not billed numbers.

| Time (s) | Model iteration input (≈ tokens) | Item added before it |
|---|---|---|
| 0.1 | 3.3K | — |
| 115.3 | 18.8K | knowledge_base_retrieve 14.4K |
| 128.5 | 27.9K | get_schema `/me/messages` 4.5K, fetch messages 4.6K |
| 132.1 / 135.8 / 139.4 | 28.2K / 28.4K / 28.5K | three Bing searches |
| 146.8 | 40.3K | get_schema `/me/events` **11.6K** (+ fetch calendar) |
| 149.8 | 50.8K | get_schema `/me/chats` **10.5K** |
| 153.9 → 429 | 51.1K | fetch chats |

- Between 115 s and 154 s (about 39 s), eight model calls sent about **274K estimated input tokens**. That is more than 200K, even measured over a whole minute.
- The three get_schema outputs total about 26.6K tokens (about 128K characters). They are carried in every later iteration, so they add about 60K re-sent tokens in the last three calls alone.
- The Fabric call (4.3–101.6 s) adds idle time, not tokens. It is a small payload (2.3K characters).

### Supporting measurements

Azure Monitor, account `ais-miq-wpztnyltbku34`, deployment `gpt-5.5`, 1-minute buckets:

| Bucket (UTC) | Run | ProcessedPromptTokens | GeneratedTokens | Status |
|---|---|---|---|---|
| 18:26 | v0 | 1 290 | 3 351 | 200 |
| 18:27 | v1 | 5 913 | 5 318 | 200 |
| 18:32 | v2 | 23 915 | 7 366 | 200 |
| 18:37 | v3 | 45 713 | 9 210 | 200 |
| 18:41 | v4 | 61 510 | 1 795 | 429 |

- The v4 bucket shows only 61.5K prompt tokens, much lower than the 274K estimate. The most likely explanation is that repeated prefixes are served from the prompt cache and are not counted as processed prompt tokens. Splitting across bucket boundaries may also contribute. **This is not proven:** iteration-level usage needs App Insights `gen_ai` traces, and querying them requires an interactive Log Analytics login, which I did not do.
- Microsoft Learn ([quota](https://learn.microsoft.com/azure/ai-foundry/openai/how-to/quota), "Understanding rate limits") says:
  - Token limits use actual input and generated tokens. `max_output_tokens` is not reserved. This contradicts a secondary-source claim I had noted earlier, which I am withdrawing.
  - Requests are evaluated over short windows, typically 1 or 10 s.
- So **I don't propose a max-output cap as a fix**.

### Cause

**Likely cause (evidence-backed, not proven per call):** v4 hit the deployment's rate limit through a fast burst. Large, mostly redundant get_schema payloads plus a 14K knowledge-base result were re-sent across eight model iterations in about 39 s.

- v0–v3 completed because their context peaked at about 46K tokens, with no Work IQ schemas.
- This is not a Work IQ outage or a policy denial.
- Another 200K deployment run starting right after v3 would hit the same burst pattern, so a cooldown rerun alone would not fix it.

## 2. Retrieval: observed zero results ≠ absent seed content

The model ran on the real date, 2026-11-11, while the seeded story is set on 2026-11-26. Per `docs/workiq-seed.md`:
- the Klaus and Northwind mails carry D-1 (25 Nov) timestamps;
- the Teams messages carry their seeding time, because Teams cannot backdate.

| Work IQ call | Result | Interpretation |
|---|---|---|
| fetch `/me/messages` `$search="K-200 Northwind"` | 10 items: Northwind notice (2026-11-25T21:14Z) and nine "Porada vedení"/"Canceled" reseed artefacts | Northwind found. The reseed history uses up the 10-item page. |
| `$search` "Fabrikam K-200", "Tailwind K-200", "Litware K-200" (and one more) | 0 each | **Query artefact.** The Klaus mail ("Prosincové dodávky – objednávka #4711") contains "Fabrikam" only in the signature and does not contain "K-200", so a two-term AND search misses it. The Tailwind cap is in a Teams chat, not in mail. |
| calendarView for 2026-11-11 only | 0 | **Wrong window.** The seeded meeting is on the scenario date. Nothing about absence on 26 Nov was observed. |
| fetch `/me/chats` | 2 one-on-one chats (lastUpdated 2026-11-11T07:40Z), no preview | The chats exist. `lastMessagePreview` was in `$select` but needs `$expand`. Messages (`/me/chats/{id}/messages`) were never fetched before the failure. |
| Martina's automatic reply / out-of-office | not queried | Not observed in either direction. |

So the run gives **no evidence that the seeded Work IQ facts are missing**. The relevant data was never queried with an effective query before the run failed.

## 3. Proposal: generic, no story facts or seed IDs

This would be a generic instruction change (rule 10 in `karel_instructions.cs.md`), implemented test-first. Proposed rules:

1. **Reading data:** use `fetch` directly with `$select` and `$top` on standard paths (`/me/messages`, `/me/events`/`calendarView`, `/me/chats`, `/me/chats/{id}/messages`, `/users/{id}/mailboxSettings`).
   - Call `get_schema` only for a path you don't know, or after a fetch error about fields.
   - This matches the tool descriptions: get_schema is meant "before create_entity/update_entity" or "if unsure". It removes about 26K tokens per run.
2. **Search:** use one distinctive term per `$search` (a partner name or a product code), not AND combinations. If a query returns 0, retry with a different single term before concluding there is no data.
3. **Teams:** for chats, read messages from `/me/chats/{id}/messages?$top=…` (or `$expand=lastMessagePreview`). A chat list alone is not evidence.
4. **Dates:** derive the date range for calendar and mail from the dates in the retrieved messages, or the date the user mentions. Use a window around those dates, not just "today". Do not change or invent the date. If the business date differs from the system date, say so (an honest warning).
5. **Availability:** for a person involved in an approval, check their automatic reply (mailboxSettings, or the reply message) before naming a deputy.

Options I'm **not** proposing without a decision:
- **Removing `get_schema` from `allowed_tools`.** This changes the ticket's scope (do_action/get_schema/fetch), so it needs a decision.
- **`format: cddl`.** It is smaller, but its support for read-only fetch is unverified.
- **Capacity changes.** These are out of scope.

## 4. Bounded next validation plan

1. **Offline, test-first:** a unit test that the rendered v4 instructions contain the generic retrieval rules and no scenario facts (numbers, names, seed IDs). Keep the existing fact-injection guard. Redeploy only the instructions, after approval.
2. **Offline replay:** re-score the run-1 partial trace with the current checker. It stays a FAIL, which is the honest result.
3. **Live, only after coordinator approval:**
   - one first-attempt **v4-only** run as Jana, with no other smoke running and at least 5 minutes after any other gpt-5.5 run;
   - SSE timeline and response IDs saved;
   - afterwards, read-only metrics capture for that minute.
   - **Pass criterion:** the existing checks are unchanged (no acceptance relaxation).
   - If it fails on rate limit again, stop and report. Do not retry.
4. **Optional diagnostic, with approval:** an interactive Log Analytics login to read per-iteration `gen_ai` usage. This would confirm or refute the cache explanation in section 1.
