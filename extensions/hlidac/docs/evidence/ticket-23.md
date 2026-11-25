# Ticket #23 — offline shared-state acceptance evidence

Observed 2026-11-25. **SIMULATION only; no live Teams/Foundry acceptance.**

## Scope and preflight

- Read canonical issues [#21](https://github.com/michalmar/microsoft-iq-demo/issues/21)
  and [#23](https://github.com/michalmar/microsoft-iq-demo/issues/23), including
  comments and native blockers. #23 was assigned; its sole blocker #22 was closed.
- Read root AGENTS.md, tracker guidance and supplied Foundry research. No root
  GLOSSARY.md or docs/adr directory existed at this revision.
- Loaded the `tdd` skill before implementation. The user/spec pre-agreed seam
  was Activity handler → simulated transport, observing destination, content
  and send attempts. Public store diagnostics supplement, not replace, it.
- Worked only in the specified `files/worktrees/issue-23` worktree, branch
  `hlidac-ticket-23`. Starting HEAD and integration tip both were
  `7983df70d1be37fb57e4a98c4188efa40b34c3fa`.
- No tracker writes, pushes, PRs, SDK installations, cloud/Teams mutations,
  model/Graph/IQ calls or original demo/fixture/seed changes.

## Red → green slices

Existing focused baseline: **6 passed, 99 subtests passed**. Each new slice was
run red before its implementation; the focused file was rerun green after it.
The first slice added explicit store/incident-instance configuration to the
existing handler API, with no unsafe in-memory default.

All commands ran from the isolated worktree using the existing interpreter:

```sh
PY=/Users/mimarusa/.copilot/session-state/93ed0117-abe6-41c7-a4da-ffd22baa2521/files/validation-venv/bin/python
# Python 3.14.6; implementation/tests use only Python 3.11+ stdlib.
```

For each row, the red command was
`PYTHONPATH=src "$PY" -m pytest -q tests/test_hlidac.py::<selector>`.
The green command was `PYTHONPATH=src "$PY" -m pytest -q tests/test_hlidac.py`.
Full runner output is preserved in the linked transcripts.

| Slice / selector | Observed red | Green focused file |
| --- | --- | --- |
| `ActivityHandlerTest::test_duplicate_activity_and_repost_for_one_incident_send_only_once` | [3 attempts, expected 1](ticket-23-red-1.txt) | [7 passed, 99 subtests](ticket-23-green-1.txt) |
| `ActivityHandlerTest::test_unknown_delivery_is_diagnosable_and_never_automatically_retried_after_restart` | [raw TimeoutError, no explicit safe unknown diagnostic](ticket-23-red-2.txt) | [8 passed, 99 subtests](ticket-23-green-2.txt) |
| `OfflineSimulatorTest::test_persistent_rehearsal_can_be_repeated_only_with_a_new_isolated_incident_instance` | [CLI rejected persistent-state/instance arguments](ticket-23-red-3.txt) | [15 passed, 108 subtests](ticket-23-green-3.txt) |
| `OfflineSimulatorTest::test_cli_surfaces_unknown_delivery_and_does_not_resend_on_next_run` | [CLI rejected unknown-delivery simulation](ticket-23-red-4.txt) | [16 passed, 108 subtests](ticket-23-green-4.txt) |
| `ActivityHandlerTest::test_outcome_storage_failure_is_reported_and_retains_claim_without_retry` | [raw storage OSError after send returned](ticket-23-red-5.txt) | [18 passed, 113 subtests](ticket-23-green-5.txt) |

Between slices 2 and 3, additional concurrency/crash/gating regression coverage
already passed against the atomic claim: [14 passed, 108 subtests](ticket-23-concurrency-crash.txt).
There is no claim that these already-supported cases produced a separate red.
Transport/storage error details in red transcripts are deliberately fake test
sentinels, not credentials. The local absolute scratch path in red-3 is redacted
for publication; trailing whitespace is normalized. Assertions, diagnostics
and counts are unchanged.

## Acceptance exercised at the transport boundary

- First complete verified-human Activity without mention emits the original
  Czech alert to the configured source chat. Identical redelivery and a repost
  with a different Activity ID, using independently recreated store objects,
  produce only one attempt.
- Eight concurrent independent handlers use separate SQLite connections.
  Four simultaneous **spawned OS processes** use one initially absent shared
  file. A simulated send remains blocked while the claim is `in_flight`;
  all processes then complete with a single recorded alert. A new process
  reposts after restart without another attempt.
- A child actually exits with code 73 immediately before, or immediately after,
  the simulated transport records an attempt. Restarted children do not send:
  recorded totals remain zero / one respectively, with durable `in_flight`.
- A simulated transport accepts the alert then raises a lost-ack exception.
  State becomes `unknown`, the caller receives an explicit safe exception,
  and re-created handlers/reposts plus an independent CLI restart do not retry.
- Failure to record either outcome retains the durable claim and surfaces a
  safe explicit error. Unavailable storage before a claim prevents transport.
- Invalid events/configuration never create a state file. Public diagnostics
  expose only status/timestamps. A second isolated instance or separately
  configured chat gets its own positive path without clearing the first.
- The persistent CLI preserves state across invocations, rejects missing/blank
  instance configuration, and labels the default run as a **new ephemeral
  isolated rehearsal**, not restart evidence.

## Validation commands and results

Focused handler/CLI suite:

```sh
PYTHONPATH=src "$PY" -m pytest -q tests/test_hlidac.py
```

**18 passed, 113 subtests passed**, [transcript](ticket-23-green-5.txt).

Tightly related regressions, without changing their tests:

```sh
PYTHONPATH=src "$PY" -m pytest -q --basetemp=out/pytest-issue-23 tests/test_hlidac.py tests/test_agent_definition.py tests/test_webapp.py tests/test_run_context.py tests/test_workiq_seed.py
```

**77 passed, 117 subtests passed**, [transcript](ticket-23-regression.txt).
No unrelated/full-suite rerun or dependency installation was needed.

Stdlib-only runner and repeated real-process/crash checks:

```sh
PYTHONPATH=src "$PY" -m unittest tests.test_hlidac -q
for run in 1 2 3; do
  PYTHONPATH=src "$PY" -m pytest -q tests/test_hlidac.py -k 'simultaneous_os_processes or concurrent_independent_handlers or process_crash'
done
```

**18 unittest tests OK**, [transcript](ticket-23-stdlib.txt).
Each repetition: **3 passed, 15 deselected, 2 subtests passed**,
[transcript](ticket-23-concurrency-repeat.txt). `git diff --check` also passed.

## Reproducible simulation output

[ticket-23-simulation.json](ticket-23-simulation.json) records actual parsed CLI
stdout, stderr, exit codes and arguments for six separate invocations against
one persistent file. All chat/person identifiers and messages are synthetic.
The interpreter is the validation Python above; no account environment was
passed (only a default PATH).

```sh
mkdir -p out
python3 -m extensions.hlidac.simulate --state-file out/hlidac-ticket-23-evidence.sqlite3 --incident-instance ticket-23-rehearsal-a
# Repeat exactly: no new attempts.
python3 -m extensions.hlidac.simulate --state-file out/hlidac-ticket-23-evidence.sqlite3 --incident-instance ticket-23-rehearsal-a
# New isolated instance, same file: one fresh attempt, no deletions.
python3 -m extensions.hlidac.simulate --state-file out/hlidac-ticket-23-evidence.sqlite3 --incident-instance ticket-23-rehearsal-b
python3 -m extensions.hlidac.simulate --state-file out/hlidac-ticket-23-evidence.sqlite3 --incident-instance ticket-23-rehearsal-a
# Expected exit 1, diagnostic on stderr and persisted unknown.
python3 -m extensions.hlidac.simulate --state-file out/hlidac-ticket-23-evidence.sqlite3 --incident-instance ticket-23-rehearsal-unknown --simulate-unknown-delivery
# Expected exit 0 with status still unknown; no send, not a delivery confirmation.
python3 -m extensions.hlidac.simulate --state-file out/hlidac-ticket-23-evidence.sqlite3 --incident-instance ticket-23-rehearsal-unknown
```

Observed positive/ordinary attempt counts: **[1,0], [0,0], [1,0], [0,0],
[1], [0,0]**. The first run assumes new isolated instance names. The evidence
database is deliberately retained under ignored `out/`; for a fresh rehearsal
use new instance names, **not deletion/reset**. The audit in the JSON shows
the only columns: chat ID, incident ID, instance, status and two UTC timestamps;
two `sent` records and one `unknown`. No input messages, sender/Activity IDs,
history, tokens or error text are stored in the incident database.

## Limits / #24 handoff

This is **at-most-one automatic send attempt**, not exactly-once delivery.
A crash after claim but before transport can intentionally lose an alert.
No automatic retry, expiry or claim release exists for `in_flight` or `unknown`.
`sent` means transport returned, not that Teams delivery was proven.

SQLite only coordinates independent processes sharing the **same local file
with SQLite locking**. Foundry sandboxes/FoundryStorage are session-scoped;
this is not a hosted cross-session shared store. #24 must supply a truly shared,
durable atomic implementation of `IncidentStore`, stable configuration across
sessions, approved identity/governance and **disabled connector/SDK send retries**.
No live SDK or hosted/Teams acceptance was attempted here.

See [../README.md](../README.md) for the contract and operator instructions.
