# Microsoft IQ: Karel a dodávka, která nedorazí

A Czech, 35-minute demonstration for **26 November 2026**: fictional manufacturer Contoso Moravia loses
three weeks of Northwind K-200 connector deliveries. Operations director Jana Králová asks Karel the same question
five times; only the available context changes.

> Northwind posouvá dodávky K-200 o 3 týdny. Co mám udělat? Připrav mi doporučení na poradu vedení ve 14:00.

**Presenting an existing environment? Start with the [presenter runbook](docs/demo-runbook.md).**
The commands below are an operator rebuild recipe, not instructions to redeploy before every presentation.
The [original specification #1](https://github.com/michalmar/microsoft-iq-demo/issues/1) records the intended design;
the implementation and qualified evidence below record what actually works.

## Final presentation and architecture

The only final presentation is
[`docs/presentation/microsof-iq-frontier-day-final.html`](docs/presentation/microsof-iq-frontier-day-final.html).
Download it and open it in a browser; the HTML is self-contained and works offline.
The [one-slide PowerPoint](docs/presentation/microsof-iq-frontier-day-final.pptx) contains a clickable GitHub
link and a QR code pointing to that same HTML file. The GitHub link shows the repository file; download it
to run the presentation.

The architecture is available as an [interactive HTML diagram](docs/architecture/webapp-architecture.html)
and a [PNG export](docs/architecture/webapp-architecture.png).
`presentations/microsoft-iq-demo/` retains historical sources, assets and process notes only;
its generator does not rebuild the final presentation. The obsolete `demo-output/` exports have been removed.

## Story and architecture

| Agent | Cumulative context | Business improvement |
|---|---|---|
| v0 | None | Generic advice, no invented company facts |
| v1 | Fabric IQ | Six at-risk orders, 21.62 million CZK; #4711 worth 8.9 million, due 12 December; five days of stock, 9,600-unit shortage; supplier alternatives |
| v2 | + Foundry IQ | Contracts and purchase policy: notice by 26 November 22:14, 48-hour force-majeure proof, approved second source, CFO limit 2 million CZK |
| v3 | + Web IQ | Dated official ČNB fixing, 92,000 EUR purchase conversion and approval; supported traffic information or honest unknowns |
| v4 | + Work IQ | Tailwind's December cap 6,000; Martina's leave and deputy Pavel; Klaus's priority; 6,000 Tailwind + 4,000 Litware = 94,400 EUR |

The **10,000-unit requisition is not the 9,600-unit net shortage**. The fifth knowledge document supplies that
purchase demand. The 890,000 CZK penalty cap applies to #4711, not the entire order portfolio.
The finale contains three substantive **unsent, unstored communication proposals in the answer**: email to Klaus,
Teams message to Pavel, and text for the dated leadership meeting. It does not create Outlook/Teams/calendar
drafts or a duplicate meeting. Seeding the fixture meeting is a separate operator write that can send invitations.

[`scenario.toml`](src/miq_demo/scenario.toml) is the single source for Fabric tables, five Czech DOCX/PDF document
pairs, and M365 seed content. [`scenario.py`](src/miq_demo/scenario.py) resolves `DEMO_DATE`;
[`validate.py`](src/miq_demo/validate.py) checks facts and cross-artifact consistency.
Tailwind's December cap and Martina's leave belong only in Work IQ, not Fabric or the KB.

Five Foundry prompt agents share [Czech instructions](src/miq_demo/karel_instructions.cs.md) and the
[tool ladder](src/miq_demo/agent_definition.py). Fabric uses seven Delta tables, a Direct Lake semantic model,
an ontology and a published Preview-runtime data agent. Foundry IQ retrieves indexed SharePoint documents through
`kb-contoso-moravia`; the authorized fallback is a pushed Search index of the same documents, **not blob storage**.
Web IQ uses a keyed MCP connection. Fabric and Work IQ use `UserEntraToken` on behalf of Jana; the KB connection
uses project managed identity. App Insights/Log Analytics provide tracing.

## Accepted baseline and remaining gates

The reviewed integration baseline is `8ebc3d2f2239e8623f76a3a5bc13e0bffa95e123`.
Its accepted core came through main `227075ca`. Runtime: **GPT 6.1 Sol (`gpt-6.1-sol`)**,
agents **v0:8, v1:8, v2:7, v3:5, v4:12**, with **Web IQ for v3/v4**.
The user confirmed `WEB_PROVIDER=webiq` in the durable operational `miq-demo` azd environment.
Code defaults still differ: chat defaults to `gpt-5.5` and web to `bing`. Preserve explicit overrides on rebuild.

[Run 12](docs/evidence/issue-13-run12/README.md) records v0–v2 raw PASS and v3 hybrid manual PASS;
[run 11](docs/evidence/issue-13-run11/README.md) records v4 hybrid manual PASS. Both web rungs retain immutable
raw `web-approval` FAILs, independently reviewed as source-bound recognition artifacts. These are **not automated
passes**, and neither record approves a future attempt. #13/#16 are closed; contemporaneous evidence READMEs
retain their then-pending handoffs.

Playground/Traces as Jana is still a separate [#17 manual gate](https://github.com/michalmar/microsoft-iq-demo/issues/17);
API success is not browser sign-in/consent evidence. Backup recordings and the 23–24 November dress rehearsal remain
[#19](https://github.com/michalmar/microsoft-iq-demo/issues/19). The #14 demo-day command is integrated and offline-tested,
**not live accepted from stopped capacity to GO**. See [acceptance policy](docs/acceptance.md).

## Prerequisites

Use a configured checkout of this repository, Python **3.11+** (`tomllib`), Git, Azure CLI, Azure Developer CLI
(`azd`), Node/npm for the Fabric SQL helper, LibreOffice (`soffice`) for PDF generation, and Poppler
(`pdftotext`) for document checks/index fallback. Python runtime dependencies are stdlib-only; `uv` is optional.
The Fabric SQL stage installs its existing `tools/sql_query` npm dependencies on demand.

The operator needs Global Administrator and deployment/role-assignment permissions in the dedicated demo scope:

| Setting | Fixed value |
|---|---|
| Tenant | `MngEnvMCAP372348.onmicrosoft.com` / `a7b1484c-f66a-496a-b1cf-35631a50396c` |
| Subscription | `7bc68c68-f434-49ad-ab3e-b883ec39da86` |
| Resource group / location | `rg-microsoft-iq-demo` / `swedencentral` |
| Operator CLI profile | `$HOME/.azure-365` |
| Jana CLI profile | `$HOME/.azure-365-jana` (separate MFA-backed session) |
| azd profile / environment | `$HOME/.azd-365` / `miq-demo` |

Confirm model quota/availability, Fabric capacity entitlement and preview-feature access, and licenses before a new
build: Jana needs E5 (no Teams), Teams Enterprise and M365 Copilot; Lukáš, Martina and Pavel need E5 + Teams.
Work IQ also depends on the tenant's billing/access coverage. See [identities](docs/identities.md) and
[the authentication spike](docs/spike-workiq-passthrough.md).

Configuration comes from azd, then local ignored env files, then supported process overrides. `.azure/`, `.env`,
`.env.users`, `.env.apps` and `.env.seed-tokens` must stay untracked; keep secret files mode **600** and token
profiles private. Never print `azd env get-values`, keys, passwords or token caches into a recording or issue.
Use the approved operational checkout/configuration; do not copy credentials from someone else's checkout.

## Full-pipeline quickstart (new build or deliberate rebuild)

**These steps create resources, grant access, upload data and seed M365.** Run only in the demo tenant with operator
authorization. Stop on any nonzero result and resolve its named gate; do not paste the whole recipe past failures.
No single `azd up` builds the complete demo.

### 1. Authenticate and deploy infrastructure

From the repository root, authenticate the operator interactively in the isolated profile:

```sh
export AZURE_CONFIG_DIR="$HOME/.azure-365" AZD_CONFIG_DIR="$HOME/.azd-365" PYTHONPATH=src
az login --tenant a7b1484c-f66a-496a-b1cf-35631a50396c
az account set --subscription 7bc68c68-f434-49ad-ab3e-b883ec39da86
az account show --query '{tenant:tenantId,subscription:id,user:user.name}'
azd config set auth.useAzCliAuth true
# New environment only; for an existing build use: azd env select miq-demo
azd env new miq-demo --subscription 7bc68c68-f434-49ad-ab3e-b883ec39da86 --location swedencentral
azd env set MIQ_CHAT_MODEL gpt-6.1-sol
export MIQ_CHAT_MODEL=gpt-6.1-sol WEB_PROVIDER=webiq
azd up
```

The preprovision guard rejects other tenants/subscriptions. Bicep deploys Foundry/project/models, Search, storage,
monitoring and Fabric capacity; outputs populate azd. Full infra deployment touches all those resources:
it is not a casual model-switch command. See [model configuration and historical trials](docs/chat-model.md).

### 2. Generate and check the company data, then provision identities

```sh
python3 -m miq_demo.fabric_data --date 2026-11-26
python3 -m miq_demo.documents --date 2026-11-26
python3 -m miq_demo.validate --date 2026-11-26 --documents generated/documents
python3 -m miq_demo.identities
```

`identities` creates/repairs users, licenses, apps, consent and Jana's roles; it polls mailbox/Teams readiness
(M4, default timeout 3,600 seconds). Missing local passwords/secrets can cause reset/rotation, so idempotent does
not mean read-only. Complete the manual gates below when a dependent stage asks.

### 3. Seed M365 and upload SharePoint documents

```sh
python3 -m miq_demo.workiq_seed auth lukas martina
python3 -m miq_demo.workiq_seed seed --date 2026-11-26 --non-interactive
python3 -m miq_demo.workiq_seed verify --date 2026-11-26
python3 -m miq_demo.sharepoint --date 2026-11-26
```

The sender-auth command requires human MFA/device-code sign-in as each named sender. Seed writes received mail,
real sender-owned Teams messages, Martina's automatic reply and the 14:00 meeting with Pavel/Lukáš invited.
Jana's SharePoint ROPC check can fail with MFA even when interactive delegated access works: resolve/verify through
M2, not by disabling MFA or silently skipping the gate. See [seed/reset scope](docs/workiq-seed.md) and
[documents/SharePoint](docs/documents-sharepoint.md).

### 4. Build Fabric and the knowledge base

```sh
python3 -m miq_demo.capacity resume
python3 -m miq_demo.fabric_settings apply --checklist docs/manual/M3-fabric-settings.md
python3 -m miq_demo.fabric_provision --date 2026-11-26
python3 -m miq_demo.fabric_iq --date 2026-11-26
python3 -m miq_demo.knowledge --source sharepoint
```

Resolve any generated M3 leftovers before proceeding. Fabric provision overwrites generated tables; Fabric IQ
upserts/frames model, ontology and published data agent. Existing portal Prep for AI configuration has its own
[M7 preservation/check recipe](docs/manual/M7-prep-for-ai.md); do not assume agent-side fewshots replace it.
KB ingestion must finish with current documents and source-cited retrieval. Details: [Fabric](docs/fabric.md),
[KB and index fallback](docs/knowledge-base.md).

### 5. Connect, deploy the ladder, sign in as Jana and validate

Complete M1 first for Web IQ. Preserve Sol explicitly:

```sh
WEB_PROVIDER=webiq MIQ_CHAT_MODEL=gpt-6.1-sol python3 -m miq_demo.connections
WEB_PROVIDER=webiq MIQ_CHAT_MODEL=gpt-6.1-sol python3 -m miq_demo.agents --versions v0 v1 v2 v3 v4
AZURE_CONFIG_DIR="$HOME/.azure-365-jana" az login --tenant a7b1484c-f66a-496a-b1cf-35631a50396c
AZURE_CONFIG_DIR="$HOME/.azure-365-jana" az account set --subscription 7bc68c68-f434-49ad-ab3e-b883ec39da86
python3 -m miq_demo.warmup --azure-config-dir "$HOME/.azure-365-jana" \
  --as-user jana.kralova@MngEnvMCAP372348.onmicrosoft.com
python3 -m miq_demo.smoke --versions v0 v1 v2 v3 v4 --date 2026-11-26 --background --run-context --json \
  --azure-config-dir "$HOME/.azure-365-jana" --as-user jana.kralova@MngEnvMCAP372348.onmicrosoft.com
```

Complete M2 in the actual browser as well. Capture the smoke output privately with response IDs and returned
sources; JSON can contain mailbox/chat content. Apply hybrid review to **this attempt**, never a historical
PASS. Warm-up checks endpoint response, not story correctness. Smoke uses a 900-second per-version budget;
background mode retries only bounded, same-response connection-failed GET polls, never a model POST.
`--run-context` sends the real runner clock separately from the story date. Do not fabricate a current time in
Playground or treat the 26 November story as the real day of an earlier rehearsal.

## Manual gates M1–M5: when and how

These are the human handoffs after automation; if one blocks a stage, complete it before resuming that stage.

| Gate | When | Human action and completion evidence |
|---|---|---|
| **M1 — Web IQ key** | Before web connection/agent deployment | Obtain approved Web IQ access; enter `WEBIQ_API_KEY` privately into the operational ignored azd env and set `WEB_PROVIDER=webiq`; deploy the web connection and v3/v4 with explicit Sol, then review returned-source evidence. **Done for the accepted baseline (#16)**; no new key/trial needed. Current key disallows `liveCrawl=force`, permits `fallback`/`none`. |
| **M2 — Jana first sign-in/consent** | Before relying on delegated access; never on stage | Dedicated browser profile → `ai.azure.com` → demo tenant/project → sign in as Jana, complete password/MFA prompts personally, inspect/accept any required Fabric/Work IQ consent. Open v1 and v4 in Playground and confirm prompt-free successful access. CLI MFA-backed Jana sign-in and API smoke are separate checks. **Browser proof still pending #17** despite accepted API runs/admin grants. |
| **M3 — Fabric toggles** | After `fabric_settings apply`, before Fabric-dependent stages | Read [generated checklist](docs/manual/M3-fabric-settings.md). If leftovers exist: Fabric admin portal → Settings → Admin portal → Tenant settings, enable only the named demo requirements as authorized, rerun status/apply and retain results. **No leftovers in accepted environment**; unreadable data-agent setting is functionally proven, not reported enabled. |
| **M4 — provisioning delay** | During identities, before seeding | **Automated polling, not a separate manual ticket.** Wait for Exchange/Teams Success and mailbox readiness; if timeout, resolve license/service provisioning and rerun identities deliberately. Never treat missing mailboxes as seeded. |
| **M5 — presenter preparation** | Setup, 23–24 Nov dress rehearsal, 26 Nov T-60/T-10 | Prepare Jana browser profile, rehearse the exact portal flow, record backups per [runbook](docs/demo-runbook.md), run bounded preparation with fresh review, and complete both checklists. **Pending #19**; no recordings or future rehearsal claimed here. |

## Demo-day operation, reset and cleanup

From the configured operational checkout, with deployed agents and all auth gates ready:

```sh
PYTHONPATH=src python3 -m miq_demo.demo_day --date 2026-11-26 --execute --scale F8 --background
# Optional alternate Jana profile: --azure-config-dir DIR
# Optional evidence destination: --output-dir DIR   (must be a NEW directory)
# Rehearsal cleanup on that attempt, including failure: --scale-down F2 --suspend
```

`--execute` authorizes real writes: preflight → sender-auth → resume → optional scale → reset → seed → Fabric+KB
warm-up → one smoke attempt per v0–v4. Reset deletes marker-scoped fixtures and selected demo-recipient drafts,
removes exact seeded chat texts, and may cancel the demo meeting; seed can invite Pavel/Lukáš again.
**Do not casually rerun this at T-10.** It does not redeploy agents, change provider/model, rebuild Fabric/KB, or
rewrite fixed leave dates. Supply the same date across generated data/documents/seeding.

Preflight checks operator/Jana scope, actual consent grants, private credentials and scenario validity. Failed
consent inspection stops rather than assuming consent. MFA/expired sender credentials require interactive
`workiq_seed auth lukas martina` before a new attempt. The wrapper never launches device-code auth.

Each attempt has private stage stdout/stderr and `summary.json` (hashes, timings and verdicts) under
`out/demo-day/`, or the new `--output-dir`. It stops on failure, preserves partial state, skips dependent stages
and never retries a stage. Explicit cleanup runs scale-down then suspend after a resume attempt, even on failure;
no cleanup runs after preflight/sender-auth failure. Cleanup failure prevents GO. Without cleanup flags capacity
is left as-is; do **not** suspend the capacity needed for the imminent talk.

Exit codes: **0 GO / 1 NO-GO / 2 invocation or evidence refusal / 3 NEEDS-REVIEW / 130 interrupted**.
Current hybrid policy holds at **NEEDS-REVIEW even with all machine PASS**, until fresh source-linked v3/v4 web
review. Save adjudication separately against this attempt's raw hashes; the command does not ingest it to rewrite
its summary. An offline command implementation is not proof of stopped-to-GO live acceptance.

Between sessions, authorized operators can run `python3 -m miq_demo.capacity scale F2` and
`python3 -m miq_demo.capacity suspend`. For deliberate reseeding use `workiq_seed reset` then
`workiq_seed seed --date YYYY-MM-DD`, understanding the same write scope. Do not delete the RG or secret config
as routine cleanup.

## Offline development and deeper references

```sh
PYTHONPATH=src python3 -m unittest discover -s tests
PYTHONPATH=src python3 -m miq_demo.validate --date 2026-11-26
```

Offline checks do not prove cloud readiness, browser consent, model/provider support or fresh live acceptance.
The [runbook](docs/demo-runbook.md) is the presenter path; [scenario facts](docs/scenario/README.md),
[web provenance/capture limits](docs/web-grounding.md), [Work IQ safety](docs/work-iq.md) and
[hybrid acceptance](docs/acceptance.md) explain the underlying contracts. Historical diagnostics are evidence,
not instructions to repeat trials.
