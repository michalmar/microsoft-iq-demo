# #13 context-reduction investigation (offline, after run 2)

No live calls, deployments, or model/quota/auth changes were made for this analysis. Every number below is an
**estimate in characters** taken from the stored `v4-failed-response.json` (`context-estimate.py`). None of it is
server token or admission accounting. The run returned no `usage`. The TPM window is unobserved. Web-search result
bodies, Fabric internals and reasoning tokens are invisible in the stored response, so they are excluded.

## Where the visible re-read context comes from

There are 12 model turns. In total they re-read about 1.0 M chars of prior output (an estimated 250–330 k tokens at
3–4 chars per token). The two largest contributors:

| Item | Output chars | Observation |
|---|---:|---|
| Work IQ mail `$search` (`Northwind` and `K-200` in one fetch) | 29 483 | Both queries returned the same 10 items. 9 of them are `#microsoft.graph.eventMessage*` invitation or cancellation notices ("Porada vedení"); 1 is the real notice. The model's own `$select` added `toRecipients` and `ccRecipients`, which the instructions don't ask for. |
| Foundry IQ retrieve #1 / #2 | 21 9xx / 26 8xx | A synthesized answer plus 8–10 reference chunks. 8 chunks returned by call #2 are identical to call #1 (about 15.9 k chars duplicated). |

There was no `get_schema` call in run 2: the earlier correction removed that pressure.

## Supported controls examined

| Control | Status | Usable here? |
|---|---|---|
| Foundry IQ MCP `knowledge_base_retrieve` request arguments | The stored `list_tools` shows only `query_variants`. | **No** per-request output limit is exposed. |
| KB `retrieveDefaults` (`maxOutputDocuments`, `maxOutputSizeInTokens`, `maxRuntimeInSeconds`) | Documented for `2026-08-01-preview` ([Learn: create a knowledge base](https://learn.microsoft.com/azure/search/agentic-retrieval-how-to-create-knowledge-base), "Configure default retrieve limits"). | It is a property of the **shared** `kb-contoso-moravia`, so it would change the accepted v2/v3 runs and #10 citation behaviour. It is also unverified whether the MCP endpoint honours it. Applying it needs separate user approval: either change the shared KB or create a v4-only KB copy (an infrastructure change). |
| Graph KQL `kind:email` in `$search` | Documented Graph syntax ([Learn: search query parameter](https://learn.microsoft.com/graph/search-query-parameter)). | It is **unverified** whether Work IQ `fetch` passes KQL through. Proving it would take one read-only Jana probe, which is not authorized. |
| Mail `$select` fields | `fetch` passes `$select` through (observed). | **Yes**, via instructions only. `id`, `receivedDateTime`, `from`, `subject` and `bodyPreview` are kept for provenance. |
| Responses `truncation: "auto"` | The stored response shows `truncation: "disabled"`. | **No.** It is a context-window fallback that drops earlier items, which would lose evidence. It does not control TPM. |
| Prompt-agent history or context-management settings | No primary-source documentation was found. | Not used: no invented parameters. |
| `web_search` `search_context_size` | Already `low`. | No further room. |

## Estimated savings (visible re-read chars; `python3 context-estimate.py`)

| Scenario | Chars | Change | Requires |
|---|---:|---:|---|
| Baseline (run 2) | 1 001 563 | – | – |
| A1: mail `$select` without recipients | 899 115 | −10 % | instructions |
| A1 + B: no repeated Foundry IQ retrieval when the first result already covers the documents | 580 635 | −42 % | instructions |
| A1 + A2 (`kind:email` excludes invitations) + B | 457 035 | −54 % | instructions + 1 read-only probe |
| A1 + A2 + C (KB `maxOutputDocuments=4`) | 488 956 | −51 % | KB change (approval) |

Caveats:

- B's saving depends on the model following the rule; it is not guaranteed.
- Run 2 stopped before the Teams chat reads it still needed (that is where the Lukáš and Martina facts are). A
  complete run therefore adds context that this estimate cannot measure.
- Even the best estimate is not proof that a run will stay within 200 k TPM, because the per-minute distribution and
  the hidden web/Fabric content are unknown.

## Proposed bounded implementation (test-first, generic, no story facts or seed IDs)

1. **Rule 11** (`karel_instructions.cs.md`):
   - for mail `$select`, list only the fields needed for provenance and leave out recipients unless the question is
     about recipients;
   - don't repeat a query that has already returned results;
   - don't repeat the knowledge-base retrieval when the earlier result already contains the needed documents;
     instead ask one combined natural-language question for related contractual topics.

   Add tests that assert these generic rules are present and that no story facts or seed IDs are injected. The
   instructions file is shared with v0–v3. The CLI `--versions v4` keeps the stored v0–v3 versions unchanged
   (already proven in run 2).
2. Leave `kind:email` out of the instructions until one read-only Work IQ probe shows that KQL passthrough works.
   That probe needs separate authorization.
3. Leave the KB unchanged (shared with the accepted versions) unless the user approves `retrieveDefaults` or a
   v4-only KB.
4. Validation:
   - offline: unit tests, frozen replays (#10 run 5, #11 run 2, #13 run 1/2 partial safety), and this estimate
     script;
   - live: only if newly authorized, one isolated v4-only first-attempt Jana run, with no retries.

## Basis for a separately approved quota change

The visible re-read context of the failed run is an estimated 250–330 k tokens over 176 s, with
`rate_limit_exceeded` returned at the 4th `web_search`. Even with every instruction-only reduction (A1 + B), the
estimate is 145–195 k tokens of visible context before the unmeasured web, Fabric and chat content is added, which
is close to the 200 k TPM deployment. If the user wants a margin rather than relying on model compliance, an
approved TPM increase for `gpt-5.5` is the only control here that doesn't depend on the agent's behaviour. This is
an estimate, not measured usage.
