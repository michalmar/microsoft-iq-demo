# Issue #13 run 8: karel-v4:10 (gpt-6.1-sol, Rule 9 alert-grounding sentence), FAIL: transport (answer later recovered for diagnosis only)

The coordinator authorized one bounded v4 validation after integration `0e8e76a` (code pin `code-pin.txt`). The
transport was pinned before the start (`manifest.json`): Responses API `background: true` with GET polling
(`smoke --background`), not SSE. Scenario date 2026-11-26; rehearsal date 12 Nov.

| Stage | Result | Files |
|---|---|---|
| Readiness | F8 **Active** (09:37:50Z). Read-only seed `verify` (admin): all 6 facts OK, including Martina's chat. Operator observation (not durable proof): no other app session was busy. No warm-up prompt. | `capacity-status-before.txt`, `seed-verify-before.json` |
| Deploy v4 only | karel-v4:9 → **karel-v4:10**, gpt-6.1-sol. The definitions differ only in `instructions`, by exactly the reviewed Rule 9 sentence appended. v0–v3 definitions are byte-identical (7/7/6/4). Deployments unchanged (gpt-5.5 and gpt-6.1-sol at 500, others at 50). | `deploy-v4*`, `snapshot-before.json`, `snapshot-after-v4-deploy.json` |
| ONE v4 run (Jana, `--background`) | Posted 09:39:07Z; response `resp_005cbe5023d0bd94006af5893fbf54819585133cbc9850abd0` polled `queued` (3.5 s), `in_progress` (9.5 s). At 109.8 s a poll failed: `URLError [Errno 61] Connection refused`. Per the no-retry contract the version FAILED, uncancelled and not re-posted. **FAIL (transport), no answer scored.** | `started.txt`, `smoke.jsonl`, `stderr.txt` (empty), `exit.txt` (1) |
| Freeze (raw) | One read-only GET of the same id as Jana with the web-sources include, at ~09:41Z: status **`in_progress`**, no output items, no error. No repost, retry or cancel. | `v4-response.json`, `freeze.py`, `freeze-started.txt` |

## Offline diagnosis

- A poll got `Errno 61` (`Connection refused`): a TCP connection refusal with no HTTP status. **The exact cause and
  location are unknown.** The data cannot tell a client, network or service-listener cause apart. Afterwards the operator
  observed no configured HTTP proxy and a successful TCP connection to the project host. Those outputs were not saved;
  they are an operator report, not evidence of the cause.
- The service kept running the response; the freeze shows `in_progress` about 2 minutes after the post. Run 7 took 421.5 s.
- At the initial failure, the answer content, current-day grounding and tool trace of this response were **not observed**
  (they were recovered later; see the recovery item below). No acceptance or
  grounding claim follows from this run. The raw verdict of record is FAIL (transport).
- The smoke's background mode fails the version on a single poll transport error, by design (no retry). This
  run does not change that.

## Post-failure retrieval (coordinator option (a); offline diagnosis only)

The coordinator authorized one read-only GET of the exact stored id, with the same web-sources include. There was no
POST, rerun, cancel, deploy or rollback, and no polling loop.

At 09:42:20Z the GET succeeded (exit 0). Status was still **`in_progress`**: no output items, no usage, no error. Files:
`v4-response-postfailure.json`, `postfailure-get-*.txt`. As instructed, no further retrieval was made at that stage; the later
bounded recovery was a separate authorization. The first attempt's
transport FAIL stays unchanged; this retrieval cannot relabel it.

## Retained service trace (read-only App Insights summary; not response-correlated)

One read-only Log Analytics query over 09:38–09:50Z: `appinsights-query.kql`, `appinsights-summary.json`, `appinsights-query-started.txt`.
It made no Karel or model call. The query is workspace-wide and groups by span name and time only. It has no filter on
operation, response or request id, so its aggregate counts cannot be attributed to this run's response. The window
contains these matching spans, which is consistent with continued activity. They are not tied to the response:

- Fabric data agent: `execute_tool`/`invoke_agent` and ontology or semantic-model spans, with records timestamped
  09:39:19 through 09:42:49. A timestamp is a record time, not a span end or duration.
- Foundry IQ `knowledge_base_retrieve`, one record at 09:41:52.
- Work IQ: `fetch` ×3 (records 09:42:06–09:42:22) and `get_schema` ×1 (09:42:27).
- No `do_action` record was among the ingested rows. Because of ingestion lag and the lack of correlation, this does not
  prove the response had no `do_action`. The recovered response below is the per-response record.

## State and next decision (not taken)

- karel-v4 stays at **10**. Rollback snapshots: v4:9 (`snapshot-before.json`) and v4:8
  (`../issue-13-run7/snapshot-before.json`). v0–v3 were not moved or run.
- **Bounded recovery (coordinator-authorized, read-only):** GETs of the same id at 60 s intervals against the
  ORIGINAL deadline (09:39:07Z + 900 s = 09:54:07Z). GETs 1–3 (09:44:06Z–09:46:06Z) returned `in_progress`. GET 4 at
  09:47:06Z (420 s remaining) returned **`completed`** with 26 output items and 66,629 tokens. Polling then stopped. Files:
  `recover.py` (see the helper note below), `recover-log.jsonl`, `recover-1..4.json`, `recover-*.txt`. This is post-failure diagnostic recovery,
  not the first attempt; the transport FAIL above is unchanged.
- **Diagnostic adjudication of the recovered answer:** `adjudication-recovered.md` and `score-recovered.{py,txt}`.
  - hybrid-v1 gives 1 blocking flag: the force-majeure deadline is written as a date (27. 11. 22:14) rather than as
    "48 h", which is equivalent and source-supported.
  - Current-day web grounding is **not established**. It is an honest unknown, and the cited dated details cannot be
    verified from stored content.
  - The failure claim is supported by a 400 Access denied.
  - The time is attributed to the web without a supporting call.
  - No `do_action`; nothing was sent or stored.

## Note on the archived `recover.py` helper

`recover.py` is not a strict enforcer of the deadline:
- If the deadline had already passed at start, it would make one GET. That path mirrors the coordinator's
  "one final GET" instruction.
- Its per-GET timeout has a 10 s floor, so a GET started close to the deadline could finish after it.

Neither path was exercised. All four logged GETs started and completed well before 09:54:07Z (see
`recover-log.jsonl`). The helper and the raw logs are kept unchanged as the archived record; they were not rerun.

