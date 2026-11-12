# Run 5 diagnosis: why karel-v4:5 on gpt-6.1-sol failed with `tool_user_error`

This diagnosis was read-only. It used only the saved artifacts in this directory, the run 4 artifacts, App Insights /
Log Analytics (`log-miq-wpztnyltbku34`), Azure Monitor metrics on `ais-miq-wpztnyltbku34`, and the
`rg-microsoft-iq-demo` activity log. It made no model call, POST, deployment, sign-in, probe or permission change. All
times are UTC.

## Conclusion

The evidence points strongly to the **Fabric precondition** (a strong correlation, not a proven exclusive cause). The F8 capacity
`fabmiqwpztnyltbku34` was suspended at 2026-11-11 23:37:05. That is after run 4 (22:15–22:35, which passed tool
execution) and before run 5 (06:57–06:59). The activity log shows no resume after the suspend, and the capacity is
still `Paused`. In run 5 the Fabric MCP server's `mcp_list_tools` returned **zero tools**; in run 4 it returned
`DataAgent_da_contoso_moravia`. A later karel-v4:6 call on **gpt-5.5** at 07:12:21, which this session did not make,
failed with the same `tool_user_error`. The same error therefore occurs without gpt-6.1-sol.

Run 6 (`../issue-13-run6`) later showed gpt-6.1-sol executing the same tools with Fabric Active. That is consistent with this diagnosis but does not prove the pause was the only cause. The run does **not** show that gpt-6.1-sol is unsupported, and it does not show that gpt-6.1-sol works with v4's tools.
The model question is still open.

## Proven facts

| Fact | Run 5 (gpt-6.1-sol, karel-v4:5) | Run 4 (gpt-5.5, karel-v4:4) |
|---|---|---|
| Response | `resp_0891286f53272472006af56365ee048193b6625137c4d2286a`, `failed` at 86.3 s | `completed`, 244 s |
| `invoke_agent` span | Id `df304fc4967eb13f`, trace/operation `a90ff8d7ea400acb12c508f57f1dd7ac`, parent `d76fde1fc09ef086` (no row in our workspace), ResultCode 500, `error.type=tool_user_error` | Operation `e0336eebac3b2ea3407634c77a9ffb61`, ResultCode 0 |
| Model on span | `gpt-6-astra-minor-2026-09-29` (service name behind deployment `gpt-6.1-sol`) | `gpt-5.5-2026-04-24` |
| Tool definitions | `web_search, mcp, mcp, mcp` | identical |
| Input messages | 10008 chars, sha256 prefix `a66f2bc4c4a6` | identical (10008, `a66f2bc4c4a6`) |
| Fabric `mcp_list_tools` | **`[]`** (`mcpl_0891…0fed19`) | `['DataAgent_da_contoso_moravia']` |
| Foundry IQ listing | `['knowledge_base_retrieve']` | identical |
| Work IQ listing | `['do_action','get_schema','fetch']` | identical |
| Fabric F8 state | suspended at 23:37:05 on 2026-11-11, no resume found | Active (before the suspend) |
| `chat` / `execute_tool` spans | none | 1 chat span; execute_tool for fabric ×1, foundry_iq ×1, work_iq.fetch ×7, web.run ×6 |
| Model-request metric | gpt-6.1-sol `create_response` StatusCode 200 ×1 at 06:58 | gpt-5.5 `create_response` 200 ×1 at 22:26 |
| Output items / usage | discovery only; no message, no usage | full answer |

The same prompt and tool definitions produced different Fabric discovery: one server returned an empty tool list
while its capacity was suspended. The only definition change was the model, but the environment also changed.

## Corroborating call (not made by this session)

- `invoke_agent karel-v4:6` (the rolled-back gpt-5.5 definition) at 07:12:21.
- Operation `ee855d9b9f5542d8af6e5ce6559e5f01`.
- Response `resp_019b09cca33142c3006af56688e9908190a95b52696c08f17b`.
- Model `gpt-5.5-2026-04-24`, `error.type=tool_user_error`.
- Input was 10221 chars (sha256 prefix `689b2be22df0`). That differs from the smoke prompt, so this was a different
  caller and request.

Metrics also show requests this session did not make:
- gpt-6.1-sol `create_response` 408 at 07:07 and 400 at 07:08 and 07:11;
- gpt-5.5 400 at 07:12.

The origin of these calls is unknown. They had no Karel span except the 07:12 one. They are a smoke-isolation
concern, reported to the coordinator, and no attribution is claimed.

## Hypothesis (not proven)

1. With the F8 capacity paused, the Fabric MCP endpoint returned an empty tool list.
2. The instructions still require Fabric data, so the model probably issued a call that the Agent Service could not
   execute against the `fabric` server. That would be a tool absent from the listing, or a call rejected by the paused
   backend, classified as `tool_user_error`.

## Proof limits and missing observability

- No item and no span names the failing tool. There is no `execute_tool` span and no `chat` span, and the
  AppGenAIContent `ToolCallArguments` / `ToolCallResult` fields are empty. There are no AppExceptions or AppTraces,
  and the parent span `d76fde1fc09ef086` is not in our workspace (it is service-side).
- Token metrics (`InputTokens` / `OutputTokens`) returned no data for either deployment filter. Run 5 usage and cost
  remain unknown.
- The capacity state is proven only from the activity log (suspend at 23:37:05, no later write found) and the
  current `Paused` state. No Fabric-side log ties the empty listing to the pause.
- The run does not test gpt-6.1-sol tool calling at all: the model's request was answered (200), but nothing it did
  was executed or recorded.

## Smallest supported next correction

1. **Precondition, not code:** the Fabric F8 capacity must be `Active` before any v1–v4 live run. Session #7
   (dd938d12) is the sole Fabric/capacity writer, so the resume belongs to it and needs coordinator scheduling.
2. **Code proposal (not implemented; needs approval):** add a fail-fast preflight to the smoke runner. If any required
   MCP server's `mcp_list_tools` is empty, mark the run as `precondition_failed`, not as a model or answer failure. The
   capacity-state check could be a read-only ARM GET before the run. This would have classified run 5 correctly
   without spending a model run.
3. **Re-evaluating gpt-6.1-sol:** only with the capacity Active, and only with a new explicit user authorization for
   one bounded v4 run. This diagnosis does not authorize it.

No code, prompt, checker, agent or deployment was changed by this diagnosis. Rollback defaults (gpt-5.5) and both
deployments (500 each) are unchanged.
