# Foundry IQ knowledge base and Karel v2 (issue #10)

`python3 -m miq_demo.knowledge` builds one Foundry IQ knowledge base (KB). It has two
interchangeable knowledge sources (KS) over the same four #9 documents, each in DOCX and PDF.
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

The Karel model is unchanged (`CHAT_MODEL`, gpt-5.5). gpt-4.1 is used only for the KB's answer synthesis.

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
  purchasing directive, qualified-supplier register).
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

  Run 4's v2 answer states the facts with real document citations: notify Fabrikam by
  26 Nov 22:14, which is derived from the Fabric event time plus the 24 h clause; 890 000 Kč on
  order #4711 at per-order grain; Tailwind as the approved second source; the CFO limit of
  2 000 000 Kč; and the 48 h force-majeure proof.

  After the fallback timeout, a KB warm-up on the index answered in 8.2 s, and one Jana Fabric
  data-agent call took 116.9 s. The long tail is therefore most likely Fabric data-agent latency
  across Karel's repeated Fabric calls. This is an inference: the client cannot see which tool
  call stalled.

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
- **Latency.** v1/v2 responses can exceed 15 minutes. The smoke test uses a 900 s per-response
  timeout and records a timeout as that version's failure, with no retry.
- **SharePoint KS ingestion is asynchronous.** The stage waits for the indexer run and reports
  `itemsProcessed`/`itemsFailed`.
- The Graph sign-in-log evidence for #4 is still not captured (admin CAE challenge).
