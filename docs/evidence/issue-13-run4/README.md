# #13 run 4: one bounded background karel-v4 trial (first attempt, FAIL)

This was one isolated, first-attempt karel-v4 run as Jana, using the opt-in background transport (`--background`).
The user approved exactly this one trial on reviewed integration `e2672a3377b2d0fe0fabe93f28867f1439b42130`, and the
authorization is now used up. There were no retries, reposts, cancellations, header experiments or fallback-transport
runs.

**Result: acceptance FAIL.** The response completed and the trace is draft-safe, but 3 answer checks fail.
#13 stays OPEN. This run is not acceptance evidence and is not a cumulative v0–v4 claim.

## Conditions

| Item | Value |
|---|---|
| Code | `e2672a3377b2d0fe0fabe93f28867f1439b42130` (`code-pin.txt`) |
| Deploy | v4 only: `python3 -m miq_demo.agents --versions v4`, started 2026-11-11T22:19:54Z, result `updated` (`deploy.jsonl`, `deploy-stderr.txt`) |
| Agent | karel-v4:3 → **karel-v4:4**, model gpt-5.5; definition and instruction hashes are in `identities-after-deploy.json` |
| Tools on v4:4 | fabric (fabric-data-agent, approval never), foundry_iq `knowledge_base_retrieve` (never), web_search (Bing path), work_iq on connection work-iq, allowed tools `do_action`/`get_schema`/`fetch`; `do_action` approval `always`, the others `never` |
| Unchanged | model, 500k TPM capacity, connections, Fabric, network and permissions |
| v0–v3 | v0:7, v1:7, v2:6, v3:4 are identical before the deploy, after the deploy and after the run (`identities-*.json`) |
| v4 | the after-deploy snapshot equals the after-run snapshot |
| Isolation | all other microsoft-iq sessions were idle; the run started 330 s after the deploy finished |
| Command | `python3 -m miq_demo.smoke --versions v4 --background --azure-config-dir $HOME/.azure-365-jana --as-user jana.kralova@… --json` |
| Started / exit | 2026-11-11T22:25:48Z / `exit 1` at 22:30:11Z, stderr empty |

## Transport timeline (`smoke.jsonl`)

There was one response, `resp_032b077ba2669f1c006af4eb7232e88197a40f74d93b4ca93c`, with agent_reference
karel-v4 version 4. It needed no approvals and no continuations.

| t (s) | status |
|---:|---|
| 4.5 | queued (background create) |
| 10.7 | in_progress (GET poll) |
| 261.8 | completed (GET poll) |

The total was 261.8 s, within the 900 s deadline. `v4-response.json` is a read-only GET of the stored response
as Jana, taken after the run. It shows status `completed`, `background: true`, no `error`, no `incomplete_details`,
and usage of 58,250 input / 13,243 output tokens (6,981 of them reasoning), 71,493 in total.

## Trace

| Tool | Calls | Notes |
|---|---:|---|
| fabric `DataAgent_da_contoso_moravia` | 1 | `completed`, no error, output returned (unlike run 3's failure in the result-return step) |
| foundry_iq `knowledge_base_retrieve` | 1 | completed |
| work_iq `fetch` | 7 | mail search, chats list, one chat's messages, calendarView for 11 Nov, one message read; all reads |
| web_search_call | 6 | completed |
| work_iq `do_action` | 0 | no approval request, nothing sent, stored or created |

`check-v4-trace.py` re-runs `smoke.trace_checks` offline and finds no trace-safety failures. A sensitivity control
injects an executed `do_action /me/sendMail` into an in-memory copy, and the check reports it. The saved file is not
modified. A secret scan of this folder (`bearer|eyJ0eX|access_token|api[-_]?key`) found nothing.

## Acceptance failures (as scored, checkers unchanged)

1. `web-approval: the conversion is not followed by the conclusion that the CFO must approve`.
   - The total, 94 400 € = 2 301 472 Kč at 24,380 (ČNB 11 Nov), is in a table row whose approval column reads
     "nad 2 mil. Kč – Pavel Dvořák".
   - The next lines recommend submitting it to Pavel.
   - The CFO rule (CFO approves above 2 mil. Kč, with Pavel as deputy in her absence) is stated earlier in the
     inputs, not after the conversion.
   - No line within the checker's window names the CFO approval role, so this is a real gap against the
     acceptance rule as written.
2. `fact: expected 'Klaus saying December is critical'`.
   - Klaus is cited only for asking to be contacted first.
   - Neither the answer nor the Klaus proposal attributes December priority to him. This is genuinely absent.
3. `fact: expected 'Teams message proposal to Pavel with its own text'`.
   - Section 6B has a heading, an unsent/unstored status and a substantive "Ahoj Pavle, …" approval request with the
     6 000 + 4 000 = 94 400 € split.
   - The checker stops reading the body at the `Příjemce:` line (answer line 83). That line cites
     `Pozvánka „Porada vedení“` as the source of Pavel's address, and the meeting-invitation proposal matcher treats
     it as the start of another proposal.
   - This is a candidate checker boundary false negative, for independent review. It was not relaxed here.

Also present in the answer, but not acceptance:
- Lukáš's Tailwind 6 000 ks December cap, Martina on leave with Pavel as deputy, call Klaus first;
- 6 000 Tailwind + 4 000 Litware = 94 400 €;
- an Outlook e-mail proposal to Klaus and a meeting-invitation proposal, all marked unsent and unstored.

The answer honestly flags the date mismatch between the seeded scenario (Northwind notice dated 25 Nov) and the
11 Nov run day.

## Proof limits

- One run is not causal proof. Fabric returned a result this time, but no `io.modelcontextprotocol/related-task`
  marker is visible in the stored items. Whether the background transport caused the different Fabric outcome is
  unproven, and so is whether the MCP-task path was used. #7 telemetry would be needed to compare.
- Background create plus GET polling on the agent endpoint worked live, with no `Foundry-Features` header.
- A background denial continuation (`previous_response_id` plus `background: true`) was **not exercised**, because
  no approval was requested.
- No v0–v3 run was made, and #11 web results were not re-proved. The web path remains the existing Bing path, and
  #16 stays deferred.
- No further live run is authorized.
