# microsoft-iq-demo

## Infrastructure, Karel v0 and smoke test (ticket #3)

All Azure commands use the demo tenant only:

```sh
export AZURE_CONFIG_DIR=$HOME/.azure-365 AZD_CONFIG_DIR=$HOME/.azd-365 PYTHONPATH=src
azd config set auth.useAzCliAuth true
azd env new miq-demo --subscription 7bc68c68-f434-49ad-ab3e-b883ec39da86 --location swedencentral
azd up                                   # preflight guard, then idempotent Bicep deployment to rg-microsoft-iq-demo
```

Config lives in the azd env (`.azure/`, gitignored) or a gitignored `.env`. `MIQ_CHAT_MODEL` (`gpt-5.5` default, `gpt-6.1-sol` explicit opt-in, `gpt-5.4-mini` fallback) selects the chat model; see [docs/chat-model.md](docs/chat-model.md).

```sh
python3 -m miq_demo.capacity status|suspend|resume|scale F2|F4|F8   # Fabric capacity
python3 -m miq_demo.agents                                          # create/update karel-v0 (idempotent)
python3 -m miq_demo.smoke --versions v0 [--azure-config-dir DIR --as-user UPN]
python3 -m unittest discover -s tests
```

## Demo identities and consent (ticket #4)

Run as Global Admin from the repo root holding the azd env (idempotent; safe to re-run):

```sh
python3 -m miq_demo.identities [--skip-wait] [--timeout 3600]
```

It creates/repairs the four personas and their licenses, the `miq-demo-seeder` and `miq-demo-kb-reader`
app registrations with admin consent, attempts tenant-wide consent for Work IQ and Fabric, assigns Jana's
roles, then polls until every mailbox and Teams account is provisioned. Details: [docs/identities.md](docs/identities.md).

## UserEntraToken passthrough spike (ticket #5)

```sh
python3 -m miq_demo.spike_workiq [--azure-config-dir DIR --as-user UPN] [--save FILE]
```

Creates throwaway `spike5-*` resources, calls Work IQ as the given user, diagnoses the outcome, and always cleans up.
Findings and human gates: [docs/spike-workiq-passthrough.md](docs/spike-workiq-passthrough.md).

## Karel v1 with Fabric IQ (ticket #8)

```sh
python3 -m miq_demo.connections                 # Fabric data-agent MCP connection (UserEntraToken, Power BI audience)
python3 -m miq_demo.agents --versions v0 v1
python3 -m miq_demo.warmup [--azure-config-dir DIR --as-user UPN]   # calls the data agent once
python3 -m miq_demo.smoke --versions v0 v1 --azure-config-dir ~/.azure-365-jana --as-user jana.kralova@…
```

Details, live evidence and caveats: [docs/fabric.md](docs/fabric.md#karel-v1-fabric-data-agent-as-a-foundry-tool-issue-8).

## Foundry IQ knowledge base and Karel v2 (ticket #10)

```sh
python3 -m miq_demo.knowledge [--source sharepoint|index] [--check]   # KB kb-contoso-moravia, gpt-4.1 synthesis
python3 -m miq_demo.connections                 # + foundry-iq-kb (KB MCP, knowledge_base_retrieve)
python3 -m miq_demo.agents --versions v0 v1 v2
python3 -m miq_demo.smoke --versions v0 v1 v2 --azure-config-dir ~/.azure-365-jana --as-user jana.kralova@…
```

The primary source is indexed SharePoint. The fallback is a pushed Search index of the same documents,
under the same KB name. This replaces the spec's blob fallback; the change was authorized by the user.
Details, evidence and caveats: [docs/knowledge-base.md](docs/knowledge-base.md).

## Web grounding and Karel v3 (ticket #11)

```sh
python3 -m miq_demo.connections --only web      # web-iq (Web IQ MCP, x-apikey) only when WEBIQ_API_KEY is set
python3 -m miq_demo.agents --versions v0 v1 v2 v3   # WEB_PROVIDER=bing (default) | webiq
python3 -m miq_demo.smoke --versions v0 v1 v2 v3 --azure-config-dir ~/.azure-365-jana --as-user jana.kralova@…
```

`karel-v3` is v2 plus one web tool. Set `WEB_PROVIDER` to choose which one; the switch changes only that
tool. The smoke test checks v3's rate, conversion, CFO conclusion and route alerts against the live ČNB fixing
and the URLs the web tool returned. Switching to Web IQ (#16), key handling, quota and evidence:
[docs/web-grounding.md](docs/web-grounding.md).

## Work IQ and Karel v4 (ticket #13)

```sh
python3 -m miq_demo.connections --only work_iq      # work-iq: UserEntraToken, Work IQ audience
python3 -m miq_demo.agents --versions v0 v1 v2 v3 v4   # or --versions v4: only karel-v4, v0–v3 stay as stored
python3 -m miq_demo.smoke --versions v0 v1 v2 v3 v4 --azure-config-dir ~/.azure-365-jana --as-user jana.kralova@…
```

`karel-v4` is v3 plus Work IQ, limited to `do_action`, `get_schema` and `fetch`. Every `do_action` waits for
approval, and the smoke test denies it. The e-mail, the Teams message and the meeting invitation are unsent,
unstored proposals in the answer. Nothing is sent or stored. Details, observed tenant limits and evidence:
[docs/work-iq.md](docs/work-iq.md).

`--run-context` (opt-in) sends the runner's real UTC send time, its company-zone time and the scenario date as a
separate labelled message before the unchanged question and records it as `run_context`; see
[docs/knowledge-base.md](docs/knowledge-base.md) (Current time).

`--background` is an opt-in alternative to streaming. It posts with `background: true` (preview long-running
mode) and polls the same agent endpoint. The agent, tools and checks are the same, one 900 s deadline covers each
version (no request starts or is accepted after it), every poll must return the same id with a known status,
every poll repeats the create's `include` (web sources) and also asks for `web_search_call.results`, and no POST
is ever re-sent. The POST include is unchanged. The returned search results (url, title, snippet) are saved as
`web_results`; they are captured snippets, not page bodies, and never count as checker provenance. Only a poll GET that fails
with a connection error (refused, reset or aborted) is re-sent for the same id with capped backoff
and inside the same deadline. The budget is 3 retries per response id: failed GETs are counted over the whole wait
(a successful poll does not reset the count), and the 4th failed GET of that id is fatal. So consecutive failures
mean at most 4 GET attempts (1 initial + 3 retries). Each such failure is recorded in `poll_errors` and the timeline, and
exhausted retries still fail the version. HTTP errors, timeouts and malformed polls are never retried. Run 8 first
saw this failure mode (one refused poll; cause unknown, see
[run 8](docs/evidence/issue-13-run8/README.md)). Earlier analysis:
[fabric-failure-analysis.md](docs/evidence/issue-13-run3/fabric-failure-analysis.md).

The smoke test checks the story for the same `DEMO_DATE` as the seed and documents: `--date YYYY-MM-DD`, else
`DEMO_DATE` from the azd env, else the scenario default. It prints the date, and `--json` records it as
`demo_date`. Use the date Jana's content was seeded for.

Each version gets a verdict under the acceptance policy `hybrid-v1`: `PASS`, `NEEDS-REVIEW` or `FAIL`. Integration
health and the essential fact, source, math, recipient/channel and draft-safety gates block. Equivalent Czech
wording and formatting never block. See [docs/acceptance.md](docs/acceptance.md).

## Work IQ content seeding and reset (ticket #12)

Seed Jana's Work IQ evidence for a `DEMO_DATE` (default: scenario default or `$DEMO_DATE`), check it, or remove it:

```sh
python3 -m miq_demo.workiq_seed seed   [--date YYYY-MM-DD] [--only chat:KEY] [--non-interactive]
python3 -m miq_demo.workiq_seed verify [--date YYYY-MM-DD]
python3 -m miq_demo.workiq_seed reset          # marker-scoped; then `seed --date <new>` to reseed
python3 -m miq_demo.workiq_seed auth lukas martina   # one-time device-code sign-in for Teams senders
```

It seeds the Northwind and Klaus emails as received mail with backdated MAPI timestamps, Lukáš's and Martina's
Teams messages posted by the senders themselves, Martina's out-of-office naming Pavel, and Jana's 14:00 meeting.
Details, reset scope and auth gates: [docs/workiq-seed.md](docs/workiq-seed.md).

## One-command demo-day preparation (ticket #14)

From the configured checkout, after the manual sign-ins and deployed v0-v4 are ready:

```sh
PYTHONPATH=src python3 -m miq_demo.demo_day --date 2026-11-26 --execute --scale F8 --background
# Optional afterwards, also on failure: --scale-down F2 --suspend
```

`--execute` explicitly authorizes real capacity writes, destructive reset and reseeding (including the demo
meeting's invitations/cancellations to Pavel and Lukáš), warm-up calls and one smoke attempt per version.
Without it, the command refuses before reading cloud configuration. This is not a deployment command: it never
changes agents, models, connections or the selected provider. `WEB_PROVIDER` must be explicitly configured;
Web IQ requires `WEBIQ_API_KEY` (M1), with no automatic Bing fallback. Keep the existing ignored azd environment
and `.env.apps`/sender credentials or token cache in this checkout; local secret files must be ignored and mode 600.
The command does not copy configuration from another checkout or print keys.

Preflight verifies the operator and Jana against the fixed demo tenant/subscription, checks the scenario, and
reads current Foundry consent grants for both Fabric and Work IQ (M2). Tenant-wide grants or grants specifically
for Jana qualify; stale saved consent flags are not proof. A failed/forbidden lookup names consent as unverified
and stops. This cannot prove a subsequent Foundry OBO exchange will succeed: Jana still needs her first portal
sign-in, and live authentication errors remain blocking with M2 guidance. Sender authentication is checked
noninteractively before capacity/reset; an MFA/expired-token failure names the interactive `workiq_seed auth`
action rather than waiting for a device code.

The sequence is resume, optional scale, marker-scoped Work IQ reset, seed for the supplied `DEMO_DATE`, both
Fabric and KB warm-ups, then v0-v4 smoke **as Jana**. `--azure-config-dir DIR` selects Jana's profile; the operator
profile stays in the existing configuration. The trusted real-clock run context is passed separately from the
company date. Existing fixture facts (including the absolute leave end) are not rewritten to force another date
to pass; the scenario validator and smoke remain authoritative. Fabric tables and KB documents are not rebuilt.

Every stage prints its result and elapsed seconds. A new private directory under `out/demo-day/` contains raw
stdout/stderr plus `summary.json` with exit codes, hashes, per-version verdicts and timings. `--output-dir DIR`
must name a **new** directory; an existing attempt is never overwritten. Preparation stops on the first failure;
subsequent stages are listed as skipped. Only explicitly requested capacity cleanup runs afterwards, scale-down
before suspend, once each, including after a failed/interrupted resume attempt. Nothing is rolled back or reseeded
on failure; partial state/evidence stays available. Cleanup failure also prevents GO. No cleanup runs if preflight
or sender authentication fails, and without cleanup flags the capacity is left as-is.

Exit codes: **0 GO**, **1 NO-GO**, **2 invocation/evidence-directory refusal**, **3 NEEDS-REVIEW**, **130 interrupted**.
Under the current [hybrid-v1 policy](docs/acceptance.md), even all machine PASS results still require source-linked
manual confirmation of v3/v4 `web-alerts`, so this command holds at **NEEDS-REVIEW**, not automatic GO. Record the
review separately against this attempt's raw hashes; historical adjudications never approve a new run. Formatting
diagnostics do not become business failures, and raw FAIL/NEEDS-REVIEW records are never rewritten. Stages are never
retried or model requests re-posted by this wrapper. `--background` opts into the smoke's existing bounded same-id
GET polling retries described above; it does not add another smoke attempt.

## Combined offline validation

With `PYTHONPATH=src`, run `python3 -m unittest discover -s tests` and
`python3 -m miq_demo.validate [--date YYYY-MM-DD] [--documents DIR]`.
The validator retains scenario, generated Fabric CSV, Work IQ content and document checks together.
See [Fabric generation](docs/fabric.md) and [DOCX/PDF generation](docs/documents-sharepoint.md).
Offline success does not satisfy the remaining live acceptance gates: Jana's MFA/passthrough and
SharePoint visibility, delegated Teams sender MFA, Work IQ portal billing configuration, or Fabric
data-agent creation diagnosis in #7. The [corrected spike findings](docs/spike-workiq-passthrough.md)
retain #13's draft-only path, pending real safe-draft testing.
