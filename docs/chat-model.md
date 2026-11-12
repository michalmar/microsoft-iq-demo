# Karel chat model: gpt-5.5, with gpt-6.1-sol as an explicit opt-in

**Current accepted runtime (12 November 2026):** all five agents run `gpt-6.1-sol`:
v0:8, v1:8, v2:7, v3:5, v4:12. See [run 12](evidence/issue-13-run12/README.md) and
[run 11](evidence/issue-13-run11/README.md) for qualified hybrid acceptance. The trial/rollback narrative below
is historical, not the current runtime. The code default remains `gpt-5.5`; preserve explicit
`MIQ_CHAT_MODEL=gpt-6.1-sol` on deployment. No new model trials are implied.

All five Karel versions share one chat model (`MIQ_CHAT_MODEL`, `src/miq_demo/config.py`). The user asked to try moving
Karel from gpt-5.5 to **GPT 6.1 Sol** to improve output quality. The staged trial failed on karel-v4 (see
[the trial result](#trial-result-and-current-state)), so gpt-5.5 is the default again. The checker, instructions and tools are unchanged,
so that only the model differs. The KB synthesis (gpt-4.1) and embedding (text-embedding-3-large) deployments are unchanged.

| `MIQ_CHAT_MODEL` | Version | Role |
|---|---|---|
| `gpt-5.5` | 2026-04-24 | primary (default) |
| `gpt-6.1-sol` | 2026-09-29 | explicit opt-in only (`MIQ_CHAT_MODEL=gpt-6.1-sol`) |
| `gpt-5.4-mini` | 2026-03-17 | fallback |

gpt-5.5 and gpt-6.1-sol both exist live at 500 units. Whichever one `chatModelName` selects is `chatDeployment`
(at `chatModelCapacity`, 500), and the other is kept by a conditional deployment at `retainedChatModelCapacity` (500).
So an infra stage never drops or resizes either of them.

Full-infra caveats:
- azd deploys the Bicep in ARM's default **incremental** mode: deployments missing from the template are left alone,
  not deleted.
- `MIQ_CHAT_MODEL=gpt-5.4-mini` would make the fallback the `chatDeployment` and resize it to `chatModelCapacity`.
  That is unchanged earlier behavior and is not used.
- A full `azd up` still redeploys every other resource in the template (Fabric, Search, network and so on). The model
  work never used it; deployments were changed one at a time instead.

## Availability evidence (read-only, before cutover)

- **Identifier.** The swedencentral model catalog (`az cognitiveservices model list -l swedencentral`) lists
  `gpt-6.1-sol` version `2026-09-29`.
  - Format OpenAI, lifecycle GenerallyAvailable, inference deprecation 2028-03-11.
  - SKUs: GlobalStandard, DataZoneStandard, GlobalProvisionedManaged, DataZoneProvisionedManaged.
  - The account's model list reports the capabilities `responses`, `agentsV2`, `chatCompletion` and `assistants`.
- **Quota.** Swedencentral `OpenAI.GlobalStandard.gpt-6.1-sol` has a limit of 1000 units, of which 500 are already
  used by a deployment outside this demo's resource group. That leaves **at most 500** for Karel; the template's
  `chatModelCapacity` default is 500. The units actually granted are recorded at cutover, not assumed.
- **Price.** Azure Retail Prices API, swedencentral, GlobalStandard, short context, per 1M tokens:

  | Model | Input | Cached input | Output |
  |---|---|---|---|
  | gpt-6.1-sol | $2 | $0.10 | $10 |
  | gpt-5.5 | $5 | $0.50 | $30 |

  The new model is cheaper, and no new SKU or permission is needed.
- **Documented support.**
  - Learn, "models sold directly by Azure": Responses API, tools and parallel tool calling (Responses API only), and reasoning.
  - Learn, Responses how-to: gpt-6.1-sol is a supported model.
- **Not documented (open risk).**
  - The Foundry Agent Service tool-support-by-model table (`agents/concepts/limits-quotas-regions`, updated 2026-11-06)
    has no gpt-6.x row. It lists gpt-5.5 as supported for Bing, Fabric data agent, MCP and Work IQ. So support for
    `web_search`, `fabric_dataagent`, the KB MCP tool, Work IQ MCP with UserEntraToken passthrough, and MCP background
    mode is **undocumented** for gpt-6.1-sol, not proven unsupported.
  - The MCP long-running page names only "gpt-5.4 or gpt-5.5" as examples of background-capable models.
  - The single authorized v4 run is the first live evidence. A tool or background rejection fails that run;
    there is no retry, and the fix is rollback.

## Staged trial (run 5)

The approved stages were:
1. Snapshot the deployments and agent definitions.
2. Create only the gpt-6.1-sol deployment (≤ 500).
3. Move v4 only, then make ONE background v4 run.
4. Only if v4 passes, move v0–v3 and make ONE v0–v3 run.

## Trial result and current state

See [issue-13-run5](evidence/issue-13-run5/README.md).
- gpt-6.1-sol was deployed at 500 units (500k TPM, 500 RPM).
- karel-v4:5 on gpt-6.1-sol ended `failed` with `tool_user_error`. Its output was tool discovery only, so no failing
  tool was identified.
- Read-only [diagnosis](evidence/issue-13-run5/diagnosis.md): F8 Fabric was paused and its MCP listing was empty
  (strong correlation, not a proven exclusive cause), and a gpt-5.5 call failed the same way. The trial is inconclusive about gpt-6.1-sol, not a proof that it is
  unsupported.
- v4 was rolled back to gpt-5.5 as karel-v4:6, a definition identical to v4:4.
- [Run 6](evidence/issue-13-run6/README.md), with Fabric Active: karel-v4:7 on gpt-6.1-sol completed and executed
  all tools, but failed the checks. v4 is back on gpt-5.5 as karel-v4:8 (identical definition). Per the user, there
  are no further model A/B trials; gpt-5.5 stays.
- v0–v3 were never moved.
- Both chat deployments are kept. The gpt-6.1-sol deployment was not deleted, because deletion was not authorized.

Rollback or opt-in is only `MIQ_CHAT_MODEL=<model> python -m miq_demo.agents --versions <versions>`. This is not
permission to move every version; each live switch needs its own approval.
