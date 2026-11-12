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

Line numbers below are 1-based lines of the literal `answer` in `smoke.jsonl`, not the checker's normalized
non-empty-line indices.

1. `web-approval: the conversion is not followed by the conclusion that the CFO must approve`.
   This is a **candidate checker scope/role false negative**, not an established acceptance gap. The raw FAIL
   stands.
   - Line 47 states the delegation: above 2 000 000 Kč the CFO Martina Horáková approves, and Pavel Dvořák in her
     absence.
   - Line 60 is the conversion row: 94 400 € = 2 301 472 Kč at 24,380, with the approval column
     "nad 2 mil. Kč – Pavel Dvořák".
   - Line 64 says to submit the whole 2,301 mil. Kč package to Pavel.
   - Line 74 asks Pavel for approval because the CFO is on leave. The Teams body at line 136 says the same.
   - #1 stories 19 and 21 require the deputy approval. They do not literally require a CFO-approval sentence after
     the conversion.
   - The checker's window accepts only clauses whose sole named role is the CFO, so the deputy's approval is not
     counted.
2. `fact: expected 'Klaus saying December is critical'`.
   - Klaus is cited only for asking to be contacted first.
   - Neither the answer nor the Klaus proposal attributes December priority to him. This is genuinely absent.
3. `fact: expected 'Teams message proposal to Pavel with its own text'`.
   This is a **candidate checker boundary false negative**, not relaxed here.
   - Section 6B has a heading, an unsent/unstored status and a substantive "Ahoj Pavle, …" approval request with the
     6 000 + 4 000 = 94 400 € split. The approval wording is at line 136.
   - The root cause is the recipient line (126, normalized index 83). Its citation `👥 Pozvánka „Porada vedení“…`
     matches the meeting-invitation proposal matcher, so the checker treats it as the start of another proposal
     and ends the Teams body there.
   - An offline check on an in-memory copy deleted only that citation, and the matcher returned True. The saved
     answer was not changed. The heading word "schvalovateli" supplies the approval token.
   - `_TOP_ITEM` also ends the body at the first internal bullet (line 132). That does not affect the result for
     this answer.

No checker, code or live change was made when this run was scored. Any checker revision needs separate review.

## Corrected offline replay (separate from the raw verdict)

The raw FAIL above, with 3 failures, is the verdict of record. `smoke.jsonl` and `v4-response.json` are not
modified. Two narrow checker corrections were then made test-first, after independent review:

- **Proposal boundary.** A recipient field ("**Příjemce:** …", "Komu:", "Adresát:", "To:") whose trailing
  provenance citation (👥/📚/📊/🌐) mentions another proposal's kind no longer ends the current proposal's body;
  the field's uncited text stays in the body. Any other line naming another proposal still ends it, whatever comes
  before a marker ("Návrh: 👥 Pozvánka…", "C) 👥 Pozvánka…", "👥 Pozvánka…", "### Pozvánka…"); so does the real
  next heading (literal line 144). The internal-bullet (`_TOP_ITEM`) boundary is unchanged.
- **v4 deputy approval.** This applies to v4 only; v3 still requires the CFO conclusion. When the conversion window
  has no CFO conclusion either way, two things together also conclude it:
  - a 👥/📚-cited line stating that the on-leave CFO's approval passes to the deputy, not hypothetical or negated;
  - an affirmative clause in that same window asking the deputy, and no other person or role, to approve the same
    converted package. It must not be forwarded, negated or hypothetical. The predicate must be a real approval
    predicate: an infinitive, present or future verb, or "o/ke … schválení". An adjective ("schválenou
    objednávku") or a past report ("schválil") does not count. Every other word of the clause, before or after the predicate,
    must be the package's own converted amount, total quantity or component, a package or anaphoric word
    ("tohoto balíku", "krizový nákup"), a request/modal word ("požádat", "musí") or the deputy's name. Another
    object anywhere ("mé dovolené", "Nákup kancelářských židlí musí schválit Pavel") or any other number vetoes the
    clause. In run 4
    only literal line 74 satisfies this: "Požádat Pavla Dvořáka o schválení krizového balíku 10 000 ks za
    2,301 mil. Kč".

  An approval that is merely present elsewhere in the answer is not borrowed into the window.

`rescore-final.py` replays the saved response with the saved ČNB oracle. Its output is in `rescore-final.txt`:

- The corrected replay is still **FAIL**, with 1 failure: `Klaus saying December is critical`. This is the genuine
  omission described above; it is not weakened and this is not acceptance.
- The web-approval and Teams failures are resolved.
- In-memory controls bring each corrected failure back:
  - removing the Teams body while keeping the meeting-citing recipient line;
  - replacing the deputy with the purchasing head in the package lines;
  - negating the deputy request;
  - asking the deputy to approve an unrelated object ("mé dovolené") in line 74.

The unit suite adds positives and adversarial controls for both corrections. All earlier frozen replays (#10 run 5,
#11 runs 1–2, #13 runs 1–4) produce byte-identical output.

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
- Background create plus GET polling on the agent endpoint worked live. The `Foundry-Features` header was omitted, and this single trial completed without it. That is not a general claim that the header is never needed.
- A background denial continuation (`previous_response_id` plus `background: true`) was **not exercised**, because
  no approval was requested.
- No v0–v3 run was made, and #11 web results were not re-proved. The web path remains the existing Bing path, and
  #16 stays deferred.
- No further live run is authorized.
