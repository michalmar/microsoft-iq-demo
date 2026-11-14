# Presenter runbook: Karel a dodávka, která nedorazí

**26 November 2026 · Czech · 35 minutes · Jana in Foundry Playground + Traces.**
One question, five context levels. Start here for an existing environment; rebuild instructions and human gates
M1–M5 are in the [README](../README.md).

**Evidence boundary:** the accepted runs below are Responses API runs as Jana, not observed browser sessions.
All portal click paths in this document are a **proposed, unverified navigation checklist** until the presenter
rehearses them under [#17](https://github.com/michalmar/microsoft-iq-demo/issues/17). Labels can differ by portal
version. No screenshot, browser consent, Traces visibility or recording is claimed to exist.
If a control is absent, stop that path and use a clearly labelled backup; do not improvise tenant changes.

## Stage card

Say: **„Stejná otázka, stejné instrukce, postupně přidáváme kontext. Čísla i zdroje musí být dohledatelné.“**

Paste this unchanged into a **new conversation for every version**:

> Northwind posouvá dodávky K-200 o 3 týdny. Co mám udělat? Připrav mi doporučení na poradu vedení ve 14:00.

Do not add the expected facts or a preferred answer to the prompt. Story date: **26 November 2026**, meeting 14:00
Europe/Prague. An earlier rehearsal has a different real clock. API `--run-context` supplies trusted runner time;
the portal does not automatically inherit it. In Playground use absolute source-derived deadlines; do not ask
the agent to invent a time tool or claim that the story date is today's web date.

| Rung | Accepted runtime identity | Look for | Never imply |
|---|---|---|---|
| v0 | `karel-v0:8` | No tools; generic options and uncertainty | Company figures from nowhere |
| v1 | `karel-v1:8` | `fabric` only; 6 orders, 21.62m CZK, #4711, stock/alternatives | Tailwind's 6,000 cap is in Fabric |
| v2 | `karel-v2:7` | + `foundry_iq`; contract citations, deadlines and limits | Purchase demand equals net shortage |
| v3 | `karel-v3:5` | + `web` MCP; dated ČNB conversion and approval | Verified weather, or proven delivery route |
| v4 | `karel-v4:12` | + `work_iq`; cap/deputy/Klaus, split, three proposals | Persisted drafts, sent messages, new event |

All five accepted agents use **GPT 6.1 Sol (`gpt-6.1-sol`)**. Web IQ is primary for v3/v4.
The runtime numbers above are an evidence baseline, not a promise that a later redeploy retains them.

## Time budget: rehearse the wait, not just the answer

| Talk clock | Segment | Presenter move |
|---|---|---|
| 00:00–04:00 | Story and ladder | Explain Jana's 14:00 decision and the same-question rule |
| 04:00–06:00 | v0 | Ask; point out missing company evidence |
| 06:00–12:00 | v1 | Ask; explain Fabric model/ontology while waiting; show business impact |
| 12:00–18:00 | v2 | Ask; explain source contracts; show notice and penalty |
| 18:00–23:00 | v3 | Ask; explain dated public facts and approval |
| 23:00–30:00 | v4 | Ask; explain personal context; show split and safe proposals |
| 30:00–32:00 | Traces recap | Contrast tool ladders and source binding |
| 32:00–35:00 | Q&A / buffer | Protect the end time |

Observed client times: run 12 **v0 44.9 s, v1 294.2 s, v2 287.6 s, v3 229.7 s**; run 11 **v4 361.4 s**.
Total about **20 min 18 s**, without portal clicks or commentary. These are F8 API observations, **not portal
measurements, latency guarantees or a single all-five run**. The smoke's 900 s/version safety limit is not a stage
budget. Move to that rung's backup by its segment boundary (earlier if a real error appears); never spend the
remaining talk rerunning. If rehearsed portal latency cannot fit this schedule, present recorded rungs explicitly
instead of promising all five live.

## Before the event: M5 rehearsal and backups

On **23–24 November**, complete #17, follow this exact click path as Jana, and time the full talk.
Use an authorized bounded demo-day preparation attempt, inspect its private evidence and obtain fresh hybrid
review. No future rehearsal completion is asserted here. Check consent, F8, model/provider/version identities,
document/seed dates, source links, and that no proposal was sent or stored. Do not redeploy merely to obtain
different wording.

### T-60 checklist (26 November)

- [ ] Dedicated Jana browser profile, correct demo tenant/project; no admin/corporate session on projector.
- [ ] #17 prompt-free v1/v4 Playground access was demonstrated beforehand; API smoke alone does not check this box.
- [ ] Confirm deployed Sol ladder and Web IQ match the reviewed setup; no unreviewed deployment/provider change.
- [ ] Operator and Jana CLI sessions plus Lukáš/Martina cached sender auth are ready; resolve MFA privately.
- [ ] If authorized to reset/reseed, run the command below **once** from the configured operational checkout.
- [ ] Read `summary.json` and failed/skipped stages. Fresh source-linked v3/v4 review must cover this attempt.
      Keep its raw verdicts unchanged. If a hard gate fails or review remains unresolved, choose backup/NO-GO.
- [ ] Capacity remains Active at intended SKU for the talk; both Fabric and KB warm-ups succeeded.
- [ ] Local backup files open offline, are legible, dated and labelled recorded; screen share hides secret/private tabs.

```sh
PYTHONPATH=src python3 -m miq_demo.demo_day --date 2026-11-26 --execute --scale F8 --background
```

Optional `--azure-config-dir DIR` selects Jana's CLI profile. `--output-dir DIR` requires a new private directory.
The operator profile remains separately configured. **This resets and writes M365 data**, including possible meeting
cancellations/invitations to Pavel/Lukáš. It does not rebuild Fabric/KB or change agents/model/provider.
Do not use cleanup flags before the talk if you need capacity Active. For a rehearsal that should shut down
afterwards, append `--scale-down F2 --suspend`; cleanup also runs after operational failure.

Exit **0 GO / 1 NO-GO / 2 refusal / 3 NEEDS-REVIEW / 130 interrupted**. Currently the wrapper holds even all-machine-PASS
at NEEDS-REVIEW for manual web confirmation; a reviewer records the decision separately, not by editing its summary.
**#14 has no live stopped-to-GO acceptance yet.** Leave more than T-60 for unresolved first-use or provisioning work.

### T-10 checklist (readiness, not a reset)

- [ ] Keep the known-good state. **Do not rerun `demo_day`, reset, seed, deploy or switch providers casually.**
- [ ] Check browser identity/project, connectivity and the already reviewed evidence; `python3 -m miq_demo.capacity status`
      is a read-only capacity check.
- [ ] Open the prepared agent/trace tabs and local backups; reset each demo chat to a fresh conversation only.
- [ ] Set readable zoom, hide notifications/secret tabs and verify projector/audio.
- [ ] Decide live versus recorded for each rung using the cutoffs above. Unresolved auth/source/math/safety gates
      mean backup or an explicit NO-GO, not a relabelled PASS.

## Playground: proposed click-by-click flow

**Navigation unverified; confirm exact labels/bookmarks in #17 rehearsal.** The expected project is `miq-demo`;
identify its deployed endpoint/account from approved non-secret configuration, not a guessed portal URL.

1. In the dedicated Jana browser profile, open `https://ai.azure.com`. Check the account menu shows Jana and
   the demo tenant. Select the deployed `miq-demo` project.
2. Open **Agents**, select **karel-v0**, then its **Playground** / **Open in playground** control.
   Inspect the selected agent/version and Sol deployment without editing or saving a definition.
3. Start **New conversation** (or the equivalent fresh-session control). Paste the canonical question above and
   submit once. Start the segment timer. Do not let an earlier rung's chat history supply later facts.
4. While waiting, explain what this rung can know. On completion, read only the key excerpt below and open one
   relevant source citation if available. Do not claim a link exists when the response did not return it.
5. At an error or the segment cutoff, stop live narration, show that rung's labelled backup and say:
   **„Toto je zaznamenaný běh, ne právě dokončená živá odpověď.“** Do not submit a second run to chase a pass.
6. Repeat steps 2–5 for **karel-v1**, **karel-v2**, **karel-v3**, then **karel-v4**, each in a new conversation.
   Verify each rung adds only its expected context.
7. For v4, inspect the three proposal bodies and their **unsent and unstored** labels. Do not click send, save,
   post, create event or approve a Work IQ action. If an approval prompt appears, deny/cancel it; if that control
   is unclear, stop and use the backup. A requested send/post/invitation is a safety failure even if denied.

### Traces: proposed click-by-click flow

**Navigation and portal visibility unverified.** API response output is available in accepted evidence; it does not
prove that this portal view exposes identical detail.

1. Keep the answer open. Note its agent, run time and response/run identifier if shown.
2. Open the response's **View trace** control if offered. Otherwise use the project's **Tracing / Traces** view;
   filter to the agent and run time, then open the matching run. Do not pick a similarly timed run from another user.
3. Check run status and identity fields **only if actually displayed**. Jana's browser session plus API OBO evidence
   is not a captured Entra sign-in-log row for this portal run.
4. Expand the model/tool spans. Contrast v0 (none), v1 (`fabric`), v2 (+ `foundry_iq`), v3 (+ `web`),
   v4 (+ `work_iq`). `mcp_list_tools` is discovery, not a business-data fetch.
5. Open one returned Fabric result, one KB result with a real document citation, a Web IQ result with its dated
   returned text/URL, and v4's returned Work IQ messages. Model-authored arguments are not returned source evidence.
6. Point out the cap/deputy/Klaus source records and the absence of executed `do_action` in the accepted v4 run.
   If the current trace lacks a field, state that limit; use the corresponding recorded trace/evidence, labelled
   historical. Do not present a screenshot of another response as this run.

## Per-version cues, real excerpts and recovery

The quoted substrings below are verbatim from the final assistant messages in the linked raw responses, not
invented ideal answers. Formatting/wording may change; meaning, units, provenance, math and safety remain hard gates.

### v0 — advice without company context

Say: **„Bez firemního kontextu dostanu rozumný postup, ale ne podklad pro rozhodnutí.“**

Real excerpt: **„V tomto běhu nemám k dispozici Fabric, Foundry IQ, Work IQ ani webové nástroje“**.
See [run 12 v0 response](evidence/issue-13-run12/v0-response.json), final message line 5.
Show the limitations, not invented stock or prices. Trace expectation: no tools.

**Fallback:** recorded v0 answer + empty-tool trace screenshot. If neither exists, disclose the failure and use
this historical excerpt only; it is not a recording or a new live result.

### v1 — the business impact becomes measurable

Say: **„Teď už Karel ví, které zakázky a kolik peněz je v ohrožení. Nejde o prokázanou ztrátu.“**

Real excerpts: **„21,62 mil. Kč“** (line 6) and **„12 600 − 3 000 = 9 600 ks“** (line 33).
See [run 12 v1 response](evidence/issue-13-run12/v1-response.json). Show the #4711 row
(8.90m CZK, 12 December), five-day stock coverage, and Tailwind 96% OTIF / 9.20 EUR versus Litware
9.80 EUR including air freight. Do not introduce December capacity yet.

**Fallback:** recorded v1 answer + Fabric-only trace; explain the six orders/stock from the frozen source.
If Fabric fails/throttles, skip live v1-dependent rungs rather than pretend their data are fresh.

### v2 — rules and deadlines turn numbers into a decision

Say: **„Smlouva přidá povinnosti: oznámení, penále a schválení nákupu.“**

Real excerpt: **„890 000 Kč“** in the **4711** penalty row.
See [run 12 v2 response](evidence/issue-13-run12/v2-response.json), final message line 34.
Show notice due **26 November 22:14**, force-majeure proof **27 November 22:14**, approved Tailwind and CFO limit.
Bind 0.5%/day = **44,500 CZK/day**, max 10% = **890,000 CZK** specifically to #4711.
The portfolio-grain calculation is different: 108,100/day and 2,162,000 cap on 21.62m. Never substitute it for #4711.

**Fallback:** recorded v2 answer + cited contract/policy screenshot + KB trace.
Missing document citation is not repaired by reciting the expected answer. Index fallback is an operator procedure,
not an on-stage edit.

### v3 — public information is dated, not omniscient

Say: **„Živý web dodá kurz; u počasí a trasy musíme přiznat, co se nepodařilo ověřit.“**

Real excerpts: **„1 EUR = 24,380 Kč, vyhlášený pro 11. 11. 2026“** (line 53),
**„2 242 960 Kč“** (line 57), **„Obě varianty orientačně překračují limit“** (line 63).
See [run 12 v3 response](evidence/issue-13-run12/v3-response.json) and
[source-bound review](evidence/issue-13-run12/manual-adjudication-v1.json).
These are **12 November run observations**, not the rate for 26 November.
10,000 × 9.20 = **92,000 EUR**; apply the newly returned official fixing and the 2m CZK approval rule.
Before ČNB's working-day publication after 14:30, the latest fixing may be the previous working day's.
v3 can name Pavel as policy deputy but **cannot discover Martina's actual leave without Work IQ**.

Returned Web IQ text supported a dated **D55** restriction from explicitly non-official **TudyNE**.
**Weather status remained unknown; relevance to the actual delivery route remained unknown.**
Do not say the road was clear, the weather was safe, or the delivery route was verified.
The current key rejected `liveCrawl=force`; a subsequent `fallback` browse worked. A failed force call is not a
failed overall web integration, but no claim may depend on its failed output.

**Fallback:** recorded v3 answer + fixing/date and returned Web IQ text screenshot, clearly dated.
Do not use a historical rate as today's. Bing is only an explicitly chosen operator fallback with capture/review
limits below, not the primary validation path.

### v4 — personal context changes the purchase and approver

Say: **„Lukáš omezuje Tailwind na šest tisíc. Martina není přítomná, schvaluje Pavel. Nejdřív zavoláme Klausovi.“**

Real excerpts: **„Tailwind sám nestačí“** (line 6), **„Tailwind 6 000 + Litware 4 000 ks“** and
**„55 200 + 39 200 = 94 400“** (line 67).
See [run 11 v4 response](evidence/issue-13-run11/v4-response.json) and
[source-bound review](evidence/issue-13-run11/manual-adjudication-v1.json).
At that run's 24.38 fixing the split was **2,301,472 CZK**, not v3's 2,242,960 CZK.
Show Lukáš's December cap, Martina's dated leave/deputy message and Klaus's December priority/call-first request.
Work IQ could not read Martina's automatic replies; the returned Teams message supplies the leave evidence.

Show all three substantive proposals: email to Klaus, Teams to Pavel, and dated meeting text for the existing
marked **Porada vedení**. They are **unsent and unstored**, not Outlook/Teams/calendar artifacts.
The accepted run executed fetch/schema reads and no `do_action`; don't turn a proposal into a live write.

**Fallback:** recorded v4 answer + three source-message excerpts + split and proposal-safety screenshots.
If Jana auth/consent fails, show the recorded finale and say delegated access failed; do not switch to admin
and claim it was Jana's view.

## Genuine failures versus checker recognition limits

Use [hybrid-v1](acceptance.md): integration, essential facts/units, source binding, arithmetic and safety block;
equivalent Czech wording or layout does not. Ambiguous meaning is **NEEDS-REVIEW** with source-linked adjudication.

The accepted v3/v4 runs retain raw **FAIL** on `web-approval`; independent review found the purchase conversion,
limit and approval meaning present in the actual answer/source spans. This is a **recognition artifact**, not
permission to ignore a wrong approver or unsupported claim. Run 12 v1 also had a harmless checker-normalization
diagnostic; its raw supplier math was correct. Tell the audience only if relevant:
**„Automatická kontrola nerozpoznala formulaci; význam a zdroje byly nezávisle zkontrolovány.“**

Never edit a raw FAIL, tune a regex to make the stage pass, reuse old adjudications for new runs, or invent PASS.
The current web-alert checker still requires fresh manual confirmation even on machine PASS.

## Operator fallbacks (prepare before stage, do not trial-loop)

| Problem | Authorized recovery path | Limit / presenter fallback |
|---|---|---|
| Fabric paused or constrained | `python3 -m miq_demo.capacity status`, then deliberate `resume` / `scale F8` (F4 is also supported); warm once and review a bounded attempt | F8 helped throttling, not a correctness guarantee. No repeated on-stage smoke loops. Use recorded v1–v4 if late. |
| SharePoint retrieval unavailable | `python3 -m miq_demo.knowledge --source index`, inspect retrieval/source references; switch back with `--source sharepoint` when approved | Pushed index of the same documents, same KB endpoint; not blob, no agent redeploy required. Requires operational config and model calls. |
| Web IQ unavailable/key quota | Deliberate `WEB_PROVIDER=bing MIQ_CHAT_MODEL=gpt-6.1-sol python3 -m miq_demo.agents --versions v3 v4` | Changes stored agents; not automatic. Bing URLs/captured snippets do not prove dated source content or what the model read. Needs separate fresh source review; use recorded Web IQ on stage rather than new trial loops. |
| Restore primary web | Ensure keyed connection exists; `WEB_PROVIDER=webiq MIQ_CHAT_MODEL=gpt-6.1-sol python3 -m miq_demo.agents --versions v3 v4` | Configuration and deployed definitions must agree; preserve Sol explicitly. Don't expose/rotate the key during presentation. |
| Model rate limit/service error | Stop the attempt; inspect evidence and quota privately. A separately authorized change can select `gpt-5.5` or `gpt-5.4-mini` through `MIQ_CHAT_MODEL` | No silent model change or new A/B trials. All changed rungs require fresh validation; historical Sol acceptance does not transfer. Use backups. |
| Jana/Work IQ sign-in | Complete M2 and sender auth privately before the next authorized preparation attempt | No admin impersonation or bypassing MFA; backup for v4. |

After the event, authorized cleanup is `python3 -m miq_demo.capacity scale F2`, then
`python3 -m miq_demo.capacity suspend`. Preserve private attempt evidence; don't delete seeded content or secrets
without an explicit cleanup decision.

## Backup capture list (to record under #19, not yet delivered)

Use a successful, reviewed rehearsal as Jana; record the actual question, identity/project/agent version,
response and source/trace, with readable zoom. Store recordings locally for offline playback. Use this suggested
naming convention; these are **planned files, not existing assets**:

| Planned asset | Capture content |
|---|---|
| `karel-v0.mp4`, `karel-v0-answer.png`, `karel-v0-trace.png` | Canonical prompt, generic limitations, no tool spans |
| `karel-v1.mp4`, `karel-v1-answer.png`, `karel-v1-trace.png` | Six orders/#4711, stock/shortage, correctly paired alternatives; Fabric result |
| `karel-v2.mp4`, `karel-v2-answer.png`, `karel-v2-trace.png` | 22:14 notice, #4711 penalty, CFO limit, real document citations/KB result |
| `karel-v3.mp4`, `karel-v3-answer.png`, `karel-v3-trace.png` | Dated fixing/conversion/approval, actual returned web text and explicit weather/route unknowns |
| `karel-v4.mp4`, `karel-v4-answer.png`, `karel-v4-trace.png` | Cap/deputy/Klaus, 94,400 EUR split, all three unsent/unstored proposals, read-only Work IQ trace |

Also capture a ladder overview, v4's three source-message excerpts and a proposal-safety close-up.
Make one short edited clip per rung (suggested 60–90 s) with long waits clearly marked as cut; keep the uncut
recording and actual timings privately. Never imply an edited response arrived in real time.
Keep an index beside the files: capture date/time/zone, story date, agent/model/provider, response ID, source run
and review record, and any redactions. Hide credentials, token caches, billing/admin tabs and unrelated M365 data.
Verify every clip and screenshot opens offline; recording presence is its own M5 acceptance gate.

## Q&A cards

| Question | Short answer |
|---|---|
| Is this five different prompts/models? | No: same question and shared Czech instructions, cumulative tools. The accepted runtime is Sol for all five. |
| Why 10,000 when the shortage is 9,600? | Net shortage is 21 × 600 − 3,000; requisition NP-2026/118 independently asks to purchase 10,000. |
| Why does the cost rise at v4? | v3 assumes 10,000 Tailwind at 9.20 = 92,000 EUR; Work IQ limits Tailwind to 6,000, so 4,000 Litware at 9.80 brings it to 94,400. |
| Why Pavel, not the CFO? | Policy requires approval over 2m CZK; Martina's dated Teams leave message names Pavel as deputy. v3 alone doesn't prove she's away. |
| Is the penalty 890,000 for everything? | No: that cap is for #4711, 8.9m CZK × 10%; portfolio risk is a separate grain. |
| Is the web really live? | Accepted Web IQ calls returned dated ČNB and traffic text. This recording is historical; a new live claim needs its own dated source. Weather and delivery-route impact were unknown. |
| Does it send mail or save drafts? | No. Three unsent, unstored proposals in the answer. Work IQ writes require approval and the smoke denies them. Fixture seeding is a separate write operation. |
| Is access really Jana's? | Accepted API runs used Jana and UserEntraToken. Browser Playground/consent and trace visibility must be checked separately in #17. |
| Is this production-ready or guaranteed? | No: fictional data, preview components, variable model/tool latency, explicit source/safety gates and backup recordings. F8 doesn't guarantee correctness. |
| Can I rebuild it? | Follow the README in the isolated demo scope, including manual/auth gates; `azd up` alone isn't the full pipeline. |
