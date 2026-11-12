# Proposed next v4 run (after review; not authorized)

This plan is for review only. It authorizes no live call.

## What changed since run 8 (all offline)

- **Smoke `--background` poll retry.** A poll GET that fails with a connection error (refused, reset or aborted)
  is re-sent for the same response id with the same include.
  - 3 retries per response id, with 5/10/20 s capped backoff, inside the original 900 s deadline. Failed GETs are
    counted over the response's whole wait (not reset by a successful poll); the 4th failed GET is fatal, so
    consecutive failures mean at most 4 GET attempts (1 initial + 3 retries).
  - The deadline is exclusive: a response read or returned exactly at it is not accepted.
  - Each failure is kept in `poll_errors` and the timeline, and exhausted retries still fail the version.
  - POSTs, HTTP errors, timeouts and malformed polls are never retried.
  - The cause of run 8's refused poll is still unknown.
- **Rule 5 sentence (shared instructions).** The current time and a countdown from now are stated only when a
  tool or the question returned them. Otherwise deadlines are absolute and source-derived, and the story date is
  kept separate from today's web date. It contains no expected fact.
- **Web evidence limit documented** in `docs/web-grounding.md`. The stored trace has source URLs but no search
  snippets or page text. Current-day alert content therefore still needs manual review against the live source.
  `web_search_call.results` was then probed (below).
- **Search-snippet capture.** One authorized read-only GET of run 8 (`results-probe.md`) showed the endpoint
  accepts `web_search_call.results` on a GET and returns url/title/snippet per search (none for `open_page`).
  Background poll GETs now request it; POST includes are unchanged. Results are saved as `web_results`, are never
  checker provenance (run 8 scores identically, `score-probe-invariance.txt`), and are not page bodies.

## Plan

1. **Done:** the read-only results GET probe (accepted; snippets only). Applied to GETs only, not POSTs.
2. **Readiness, read-only:**
   - F8 Active;
   - seed verify 6/6;
   - only this session running live Karel traffic;
   - a snapshot of v0–v3 and v4:10.
3. **Deploy only v4** (`MIQ_CHAT_MODEL=gpt-6.1-sol python3 -m miq_demo.agents --versions v4`), giving karel-v4:11.
   - The only change in the definition should be the Rule 5 sentence.
   - v0–v3 must stay byte-identical.
   - v4:10, v4:9 and v4:8 stay as rollback.
4. **One first-attempt Jana run:** `--versions v4 --background --json`, with the manifest written before the start.
   The manifest records the transport (Responses `background: true` with GET polling), the POST include
   (`web_search_call.action.sources`), the GET include (plus `web_search_call.results`) and the poll-retry policy (3 retries per
   response id, 4th failed GET fatal, at most 4 GET attempts on consecutive failures, exclusive 900 s deadline).
   - Only poll GETs are retried, and every retry is recorded.
   - There is no re-post and no rerun on FAIL.
   - Evidence is immutable: raw output, response ids and the timeline.
5. **Review, under unchanged hybrid-v1:**
   - automated score;
   - essential semantics;
   - manual check of dated current-day alert content against the returned URL, `web_results` snippets and
     relevance (a URL or snippet alone is not page content; unsupported dated detail stays "not established",
     and an honest unknown is not a PASS);
   - actual tool-failure claims;
   - current-time provenance.
6. **v0–v3 stay unchanged** until v4 acceptance is cleared.
