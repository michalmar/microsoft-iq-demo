# Issue #13 run 8: karel-v4:10 (gpt-6.1-sol, Rule 9 alert-grounding sentence), FAIL: transport (answer unobserved)

The coordinator authorized one bounded v4 validation after integration `0e8e76a` (code pin `code-pin.txt`). The
transport was pinned before the start (`manifest.json`): Responses API `background: true` with GET polling
(`smoke --background`), not SSE. Scenario date 2026-11-26; rehearsal date 12 Nov.

| Stage | Result | Files |
|---|---|---|
| Readiness | F8 **Active** (09:37:50Z). Read-only seed `verify` (admin): all 6 facts OK, including Martina's chat. No other app session was running live Karel traffic. No warm-up prompt. | `capacity-status-before.txt`, `seed-verify-before.json` |
| Deploy v4 only | karel-v4:9 → **karel-v4:10**, gpt-6.1-sol. The definitions differ only in `instructions`, by exactly the reviewed Rule 9 sentence appended. v0–v3 definitions are byte-identical (7/7/6/4). Deployments unchanged (gpt-5.5 and gpt-6.1-sol at 500, others at 50). | `deploy-v4*`, `snapshot-before.json`, `snapshot-after-v4-deploy.json` |
| ONE v4 run (Jana, `--background`) | Posted 09:39:07Z; response `resp_005cbe5023d0bd94006af5893fbf54819585133cbc9850abd0` polled `queued` (3.5 s), `in_progress` (9.5 s). At 109.8 s a poll failed: `URLError [Errno 61] Connection refused`. Per the no-retry contract the version FAILED, uncancelled and not re-posted. **FAIL (transport), no answer scored.** | `started.txt`, `smoke.jsonl`, `stderr.txt` (empty), `exit.txt` (1) |
| Freeze (raw) | One read-only GET of the same id as Jana with the web-sources include, at ~09:41Z: status **`in_progress`**, no output items, no error. No repost, retry or cancel. | `v4-response.json`, `freeze.py`, `freeze-started.txt` |

## Offline diagnosis

- `Errno 61` (`Connection refused`) on one poll is the observed symptom. **The root cause is not determined.** No HTTP
  proxy was configured, and a TCP probe to the project host succeeded right after the run. That later probe does not
  locate where or why the refusal happened.
- The service kept running the response; the freeze shows `in_progress` about 2 minutes after the post. Run 7 took 421.5 s.
- The answer content, current-day grounding and tool trace of this response are **not observed**. No acceptance or
  grounding claim follows from this run. The raw verdict of record is FAIL (transport).
- The smoke's background mode fails the version on a single poll transport error, by design (no retry). This
  run does not change that.

## Post-failure retrieval (coordinator option (a); offline diagnosis only)

The coordinator authorized one read-only GET of the exact stored id, with the same web-sources include. There was no
POST, rerun, cancel, deploy or rollback, and no polling loop.

At 09:42:20Z the GET succeeded (exit 0). Status was still **`in_progress`**: no output items, no usage, no error. Files:
`v4-response-postfailure.json`, `postfailure-get-*.txt`. As instructed, no further retrieval was made. The first attempt's
transport FAIL stays unchanged; this retrieval cannot relabel it.

## State and next decision (not taken)

- karel-v4 stays at **10**. Rollback snapshots: v4:9 (`snapshot-before.json`) and v4:8
  (`../issue-13-run7/snapshot-before.json`). v0–v3 were not moved or run.
- The answer remains unobserved. Any further retrieval or new run needs a new coordinator decision.
