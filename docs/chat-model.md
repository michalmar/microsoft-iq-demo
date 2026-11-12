# Karel chat model: gpt-6.1-sol (user-directed switch from gpt-5.5)

All five Karel versions share one chat model (`MIQ_CHAT_MODEL`, `src/miq_demo/config.py`). The user asked to move
Karel from gpt-5.5 to **GPT 6.1 Sol** to improve output quality. The checker, instructions and tools are unchanged,
so that only the model differs. The KB synthesis (gpt-4.1) and embedding (text-embedding-3-large) deployments are unchanged.

| `MIQ_CHAT_MODEL` | Version | Role |
|---|---|---|
| `gpt-6.1-sol` | 2026-09-29 | primary (default) |
| `gpt-5.5` | 2026-04-24 | previous primary; stays deployed (`rollbackChatModelCapacity`, 500) for rollback |
| `gpt-5.4-mini` | 2026-03-17 | fallback |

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

## Cutover (only after review; staged)

1. **Snapshot.** Record the account deployments and the latest `karel-v0`…`karel-v4` definitions (version and model).
2. **Add the deployment.** Create only the `gpt-6.1-sol` GlobalStandard deployment (≤ 500), matching
   `chatDeployment` in `infra/resources.bicep`. Change no other resource; gpt-5.5 stays as it is.
3. **v4 only.** Run `python -m miq_demo.agents --versions v4` (new agent version on gpt-6.1-sol), then make ONE
   background v4 smoke run.
4. **Only if v4 passes.** Run `python -m miq_demo.agents --versions v0 v1 v2 v3`, then make ONE v0–v3 run.
5. **Rollback.** Set `MIQ_CHAT_MODEL=gpt-5.5` and run the agents stage. The gpt-5.5 deployment is never deleted.
