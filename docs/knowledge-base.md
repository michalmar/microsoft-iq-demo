# Foundry IQ knowledge base and Karel v2 (issue #10)

**Current evidence note:** the later [run 12](evidence/issue-13-run12/README.md) and
[run 11](evidence/issue-13-run11/README.md) used trusted `--run-context` live on Sol.
The "not yet used live" clock/deployment notes below describe their earlier stages, not current acceptance.
Playground does not automatically inherit the API runner context. See the [presenter runbook](demo-runbook.md).

`python3 -m miq_demo.knowledge` builds one Foundry IQ knowledge base (KB). It has two
interchangeable knowledge sources (KS) over the same #9 documents, each in DOCX and PDF. The four
contract/policy documents were later joined by a purchase requisition for #11 (see
[Purchase requisition](#purchase-requisition-for-11)).
Only one source is active at a time. The KB name and its MCP endpoint never change, so
switching the source does not touch the agents or the Foundry connection.

```mermaid
flowchart LR
  SP[SharePoint library<br/>Contoso Moravia documents] -->|miq-demo-kb-reader<br/>app-only| KSSP[ks-contoso-sharepoint<br/>indexed SharePoint KS]
  SP -->|Graph download + local text extraction<br/>pushed with Search admin key| IDX[idx-contoso-dokumenty<br/>pushed Search index]
  IDX --> KSIDX[ks-contoso-index<br/>searchIndex KS]
  KSSP -. active .-> KB[kb-contoso-moravia<br/>gpt-4.1 answer synthesis]
  KSIDX -. fallback .-> KB
  KB -->|knowledge_base_retrieve MCP| CONN[foundry-iq-kb<br/>project connection]
  CONN --> V2[karel-v2 = v1 + KB tool]
```

## Commands

Run these from the operational env checkout, with `AZURE_CONFIG_DIR=$HOME/.azure-365` and the `azd env get-values` exports.

```sh
python3 -m miq_demo.knowledge [--source sharepoint|index]   # idempotent; also runs a direct retrieval check
python3 -m miq_demo.knowledge --source sharepoint --check   # read-only state + retrieval check
python3 -m miq_demo.connections                             # fabric-data-agent + foundry-iq-kb
python3 -m miq_demo.agents --versions v0 v1 v2
python3 -m miq_demo.warmup [--only fabric|foundry_iq] [--azure-config-dir DIR --as-user UPN]
python3 -m miq_demo.smoke --versions v0 v1 v2 --azure-config-dir ~/.azure-365-jana --as-user jana.kralova@… --json
```

`--source` selects which knowledge source the KB references. The default is `sharepoint`. Every
rerun reports each resource as `created`, `updated` or `unchanged`. Unchanged reruns of both
sources were proven live.

## Deployed resources

| Resource | Id / value |
|---|---|
| Search service | `srch-miq-wpztnyltbku34` (Basic, swedencentral) |
| Knowledge base | `kb-contoso-moravia`; models `gpt-4.1`; reasoning effort `medium` |
| Primary KS | `ks-contoso-sharepoint` (indexed SharePoint, app `miq-demo-kb-reader`) |
| Fallback KS | `ks-contoso-index` → index `idx-contoso-dokumenty` (semantic config `dokumenty`, `cs.microsoft` analyzer) |
| KB MCP endpoint | `https://srch-miq-wpztnyltbku34.search.windows.net/knowledgebases/kb-contoso-moravia/mcp?api-version=2026-08-01-preview` |
| Project connection | `foundry-iq-kb`: `ProjectManagedIdentity`, audience `https://search.azure.com/`, id `/subscriptions/7bc68c68-f434-49ad-ab3e-b883ec39da86/resourceGroups/rg-microsoft-iq-demo/providers/Microsoft.CognitiveServices/accounts/ais-miq-wpztnyltbku34/projects/miq-demo/connections/foundry-iq-kb` |
| Agent | `karel-v2` = v1 tools (Fabric data agent) + MCP tool `foundry_iq`, `allowed_tools={"tool_names":["knowledge_base_retrieve"]}` |

The KB does not change the Karel chat model (`MIQ_CHAT_MODEL`, see [chat-model.md](chat-model.md)). gpt-4.1 is used only for the KB's answer synthesis.

## Fallback: pushed Search index (user-authorized scope change)

The spec (#1, story 68) and #10 originally specified a **blob → Search index** fallback. During #10,
the user explicitly authorized a change to a **pushed Search-index fallback** of the same actual
documents. The reason: the demo storage account is forced to `publicNetworkAccess=Disabled` by
management-group policy. A Basic Search service cannot reach it privately. The investigated
alternatives were:

- A Network Security Perimeter. This was blocked: the Defender for Storage malware scanner is not
  NSP-onboarded, and the user required scanning to be preserved.
- An upgrade to S2 (≈ $1.344/h, about $907/month more than Basic's ≈ $0.101/h), plus a VNet,
  private endpoints, a shared private link and private DNS.

Each alternative needed a network or tier change that was not approved. The pushed index needs
no network, storage, policy, Defender, tier or role change.

How the fallback is built (`sync_index`):

1. List the SharePoint library through Graph using `miq-demo-kb-reader` (client credentials,
   read-only). Download every `.docx`/`.pdf` file.
2. Extract the text locally: DOCX with `docx_writer.extract_text`, PDF with `pdftotext -layout`.
   Split it into chunks of at most 4 000 characters. The text is not rewritten or summarised.
3. Each index document stores `title` = the original file name and `url` = its SharePoint
   `webUrl`. Citations therefore name the real document, for example
   `[01-ramcova-smlouva-fabrikam.pdf, čl. II]`.
4. Push only changed documents (`mergeOrUpload`) and delete stale ones. The Search admin key is
   read through ARM `listAdminKeys` only when a write is needed. It is kept in memory and never
   printed or stored.

## Live evidence (rehearsal 11 Nov 2026)

- **Direct retrieval.** Both sources returned the contract clauses with citations: 8 references,
  with all four document stems cited (Fabrikam framework contract, Northwind contract, emergency
  purchasing directive, qualified-supplier register). This was re-verified with the corrected
  validator (see *Checker corrections*). The sequence was sharepoint `--check` → index →
  sharepoint, with `ok=True` and no failures in each mode, and agents stayed `karel-v0:4`/`v1:4`/`v2:3`.
  The KB cites in three forms, all of which resolve:
  - `[ref_id:n]` resolves to the reference with that id.
  - `[01-ramcova-smlouva-fabrikam.docx, čl. II]` resolves when that file is among the returned references.
  - `[Rámcová kupní smlouva č. RS-FAB-2024/017, Čl. II]` resolves when the number is in a returned
    reference's source snippet. `retrieve` now requests `includeReferenceSourceData` for the active
    source so that snippets are returned.
- **Idempotence.** The second `--source index` run left the index, documents, KS and KB all
  `unchanged`. `agents` and `connections` reruns are also unchanged, after fixing the
  `allowed_tools` normalisation that previously re-versioned v2 on every run.
- **Fallback switch.** The round trip was sharepoint → index → sharepoint. Agent versions stayed
  `karel-v0:4`, `karel-v1:4`, `karel-v2:3` throughout, and both connections stayed `unchanged`.
  `--check` after the switch back shows `activeSources=['ks-contoso-sharepoint']` and retrieval ok.
- **Equivalence on 6 targeted questions:**
  - Index: 5 of 6 correct and cited.
  - SharePoint: 4 of 6 correct and cited, plus one uncited hallucination.
  - The failures are planner skips; see the caveats.
- **Smoke as Jana, first attempts, no retries.** Every run is recorded:

  | Run | Source | v0 | v1 | v2 |
  |---|---|---|---|---|
  | 1 | SharePoint | pass | **HTTP 500** service error (request `4d3e55e3-c133-4475-9286-448b23bb35fd`) | fail |
  | 2 | SharePoint | pass | pass | fail (`22:14` missing; Fabric returned the date only) |
  | 3 | SharePoint | – | – | harness crash: client 300 s timeout, no per-version result |
  | 4 | SharePoint | pass (32 s) | **fail: 900 s client timeout** | **pass** (294 s; tools fabric ×5, foundry_iq ×2) |
  | fallback | index | – | – | **fail: 900 s client timeout** |
  | 5 (streamed, 39de3d3) | SharePoint | pass (40 s) | pass (414 s; fabric ×8) | pass (285 s; fabric ×3, foundry_iq ×2)† |

  † Run 5 started before tool outputs were saved in smoke JSON. Its v2 citations were re-scored
  with the final checker (1212cfb) against the tool results that App Insights recorded for
  `resp_06ed073e14e74963006af490e6f05081939c74d8aa011f5780`, which are server telemetry of the
  returned outputs and not model arguments. The result is pass with no failures: every 📚 identifier
  (the four #9 documents and SM-NAK-07) occurs in the `foundry_iq` output. A text-only re-score
  without those outputs fails, as expected. The frozen, response-id-linked export and the offline replay
  are in [`evidence/issue-10-run5`](evidence/issue-10-run5/README.md).

  Run 4's v2 answer states the facts: notify Fabrikam by 26 Nov 22:14, which is derived from the
  Fabric event time plus the 24 h clause; 890 000 Kč on order #4711 at per-order grain; Tailwind as
  the approved second source; the CFO limit of 2 000 000 Kč; and the 48 h force-majeure proof. Its
  citations, however, are **not accepted** under the corrected checker (next section).

### Checker corrections and re-scoring

Integration review found five false-pass defects in the 4ab0eb7 checkers. Each now has adversarial
and positive regression tests:

1. An unrelated negation exempted a fabricated file citation. A disowning cue now only exempts a
   file within its own clause.
2. Model-authored tool `arguments` counted as returned provenance. Only the tool's returned
   `output`/`results` count now.
3. `Tailwind není schválený` passed the approved-second-source fact. Negated status sentences now fail.
4. An uncited v2 answer passed. For agents with `foundry_iq`, every 📚 document identifier (a
   `.docx`/`.pdf` file name or a document number) must appear in the `foundry_iq` tool output, and
   at least one must be supported.
5. `check_retrieval` accepted a fabricated `[document, article]` citation beside an unrelated real
   reference. Every inline citation must now resolve to a returned reference of a #9 document.

Second review of 39de3d3 found three variants. These are also fixed, with tests:

- **Supplier-to-approval attribution.** Approval is judged per clause, with clauses split at
  commas, semicolons and dashes:
  - **Supplier before status:** there must be no negation, and no negated status such as
    `neschválený`, from the clause start through the status.
  - **Status before supplier:** there must be no negation anywhere in the clause.
  - **Another supplier between them:** this is accepted only as a coordinated list
    (`Tailwind a Litware jsou schválené`).
  - **Statements in other clauses** are never attributed to the supplier.
  
  A test matrix covers both supplier orders, affirmative and negated inversions, status before and
  after the name, and multiple suppliers, for example `Schválený zdroj je Litware, Tailwind není
  schválený` (fails) and `Northwind není schválený, Tailwind je schválený druhý zdroj` (passes).
- **Disowning cue about something else.** `Neexistuje riziko při použití invented.csv jako zdroje`
  now flags the file. A disowning cue must govern the file: either right after it
  (`x.csv neexistuje`), or right before it with only filler words in between (`nepoužívám soubor x.csv`).
  It never applies after a citing preposition (`Podle x.csv …`).
- **Fabricated document outside a 📚 segment.** `Zdroj: 09-vymysleny-dodatek.pdf` beside a valid 📚
  citation now fails for every version. Any `.docx`/`.pdf` name, and any document number introduced
  as a document (`smlouva`/`směrnice`/`č.`/`Zdroj`/`viz` …), must have been returned by some tool.
  Bare Fabric data codes such as `CM-100` and `UD-001` are not treated as documents.

Smoke JSON now also records each tool's returned output (never its model-authored arguments), so a
saved result can be re-scored against its real provenance.

Saved evidence re-scored with the corrected validators (unchanged by the second fixes):

- v0 runs 1, 2 and 4: still pass.
- v1 run 2: still passes.
- v2 runs 1 and 2: still fail, now with additional knowledge-citation failures.
- **v2 run 4 changes from pass to fail (not verifiable).** The saved result kept only tool names,
  not tool outputs, so its 📚 citations (RS-FAB-2024/017, SM-NAK-07, RS-NWC-2023/044) cannot be shown
  to come from `foundry_iq`.
- The saved KB equivalence answers also stored no reference ids or snippets, so their
  `[ref_id:n]` citations cannot be resolved now. They are superseded by the live re-check above.

Smoke JSON now records `response_id` and the streamed event `timeline`. The v2 check uses the tool
outputs in the response itself.

### Latency diagnosis

App Insights (`AppDependencies`) shows that the server completed every response the client timed out on:

| Response | Server time | Breakdown |
|---|---|---|
| v1:4 run 4 | 268.9 s | Fabric 15 + 143 + 35 + 47 + 15 s |
| v2:3 run 4 (pass) | 287.2 s | Fabric 82 + 50 + 45 + 38 s; KB 10.4 s; final chat 25 s |
| v2:3 on the index | 263.9 s | 7 Fabric calls ≈ 233 s; KB 9.3 s and 7.3 s |
| v1:4 run 3 | 274 s | client deadline 300 s |
| v1:4 run 5 (streamed) | 414 s client | 8 Fabric calls ≈ 290 s; reasoning between calls |
| v2:3 run 5 (streamed) | 285 s client | Fabric 107 + 49 + 47 s; KB 10.8 s and 7.4 s; final message 32 s |

The 900 s failures were therefore completed responses that never reached the client over one long,
silent synchronous read. They were not 900 s of agent work. Fabric data-agent calls dominate the
time (about 200–250 s per run), and the KB is cheap.

Background-and-poll was judged not viable here because a GET for the two probed stored responses returned 404
on both the agent and `/openai/v1` routes. Those were synchronous, non-background responses. The 404 is not
general: #13's synchronous responses were later read back on the agent route. The #13 run-3 analysis reconciles
this with the documented background mode (`docs/evidence/issue-13-run3/fabric-failure-analysis.md`). Smoke therefore streams (`stream: true`, SSE), and the response arrives in the
`response.completed` event. A 300 s idle timeout bounds silence between events, and the 900 s total
deadline is unchanged. An unfinished stream is still reported as that version's failure, with no
retry. In run 5 streaming delivered all three versions within the deadline. Repeated Fabric calls
remain the latency driver (v1 made 8 calls), and Karel's tool orchestration was not changed.

## Purchase requisition (for #11)

Live 11 Nov 2026 (admin). The new `05-nakupni-pozadavek-k200` DOCX and PDF were uploaded to the existing
library. The 8 existing files were overwritten in place with the same item ids. The admin delegated Graph token
hit a CAE `InteractionRequired` challenge in the group/team checks, so only the stage's own seeder-app upload and
library check ran, against the recorded `MIQ_TEAM_DRIVE_ID`. The group, team and site were not touched.

- **First targeted retrieval found nothing.** The SharePoint source then held all 10 files, but the KB planner
  issued no search (activity showed only `modelAnswerSynthesis`). The source description listed only contracts,
  directives and the register. It now also names purchase requisitions, as a document type only. The KS and KB
  names, the MCP endpoint and the connection are unchanged.
- **Query:** "Jaké množství komponenty K-200 je potřeba nakoupit jako náhradu za zpožděné dodávky od Northwind
  Connectors?"
- **SharePoint:** "…je potřeba nakoupit 10 000 ks komponenty K-200 … nákupní požadavek č. NP-2026/118 … zpoždění
  o 21 dní u dodavatele Northwind Connectors [Nákupní požadavek č. NP-2026/118]". Both requisition files came
  back as references, with the snippet "Komponenta K-200 / Požadované množství 10 000 ks / Důvod Náhrada dodávek od
  Northwind Connectors zpožděných o 21 dní".
- **Index fallback:** same answer, citing `[05-nakupni-pozadavek-k200.docx, …][05-nakupni-pozadavek-k200.pdf, …]`.
  The sync pushed only the 2 new files (the 8 existing ones were unchanged).
- **Restored:** SharePoint is active again with 10/10 files indexed, and the general retrieval check passes. The
  agent versions (created by #11 before this change) and the `foundry-iq-kb` connection did not change.

## Caveats

- **Planner skip.** At `medium` effort, the KB planner sometimes skips retrieval. The activity then
  shows only `modelAnswerSynthesis`, and gpt-4.1 may answer without references, possibly
  hallucinating. `alwaysQuerySource` exists only as a retrieve-request parameter: the KB and KS
  definitions reject it with HTTP 400, and the MCP tool schema exposes only `query_variants`.
  `minimal` effort conflicts with gpt-4.1 synthesis. The mitigation is generic: Karel rule 4
  treats Foundry IQ output without a document reference as unsupported, and asks again once or
  says the information is not in the documents. This applies to both sources.
- **The `22:14` time depends on Fabric returning the event time.** Rule 5 asks the tool for the
  exact time when only a date comes back. The scenario date (26 Nov 2026) is never replaced with
  the wall-clock date.
- **Current time.** No trusted clock is given to the agent: neither the instructions nor the question carry the
  current time. In #13 run 8 the answer stated a precise current time and attributed it to Web IQ, but no tool
  had returned it. Rule 5 now ends with a generic sentence covering this:
  - the current time and a countdown from now are stated only when a tool or the question actually returned
    them, together with that source;
  - otherwise deadlines are absolute, source-derived dates and times, and any remaining time is counted from a
    documented moment (e.g. the meeting start);
  - the story date is kept separate from today's date on public web sources.

  The sentence names no fact, time or source. It is deployed as karel-v4:11 (#13 run 9). In run 9 the answer
  still stated a precise current time and credited a "time tool" that does not exist (manual FAIL; the value was
  plausible for the execution window, its source is not provable from the trace).
- **Runner context (opt-in, offline, not yet used live).** `smoke --run-context` sends one extra input message
  before the unchanged question. It carries only the runner's real UTC send time, the same instant in the
  scenario time zone (`meta.timezone`) and `DEMO_DATE`, labelled as runner context rather than tool output, with
  the story date marked as not today's real date. It names no story fact. It is read from the runner clock just
  before each version's first POST, is not re-sent on approval continuations, and is recorded as `run_context`.
  Rule 5 already allows a current time "uvedený v zadání" with that source; the instructions are unchanged and no
  clock tool is added. Without the flag, requests are byte-identical to before.
- **Latency.** v1/v2 responses take about 4.5–5 minutes on the server, mostly in repeated Fabric
  calls. Smoke streams with a 900 s total deadline and records an unfinished response as that
  version's failure, with no retry.
- **SharePoint KS ingestion is asynchronous and incremental, on a daily schedule.** The stage runs the
  source's own generated indexer, waits for a synchronization newer than the one before the trigger, and then
  requires every library file in the generated index. `itemsUpdatesProcessed` counts only changed items, so
  it is reported but not used for completeness. If a synchronization is already running (HTTP 409) the stage
  refuses: that run may predate the upload, so overwritten content with unchanged names could be stale. The
  index fallback likewise requires exactly the expected file names in the library (no missing, extra or
  duplicate files), not just the expected count.
- The Graph sign-in-log evidence for #4 is still not captured (admin CAE challenge).
