# #13 run 3: Fabric tool failure, localization and a supported workaround (offline)

Offline analysis. There were no live calls, probes, deployments, support tickets or configuration changes. It
combines:

- the run-3 artifacts in this folder;
- read-only retained telemetry from the #7 session (Application Insights `appi-miq-wpztnyltbku34`, summarized in
  that session's `issue-13-fabric-failure-diagnosis.md`);
- public Microsoft Learn documentation, fetched on 2026-11-11.

## Identifiers

| Item | Value |
|---|---|
| Foundry response | `resp_03798222318b5478006af4d9b97db88195829f6fe2d5909eaf` (karel-v4:3, Jana, streamed) |
| Call 1 | `mcp_03798222318b5478006af4d9c1f520819588fecd1c6260260f` |
| Call 2 | `mcp_03798222318b5478006af4da749ec88195a7aa97080f93c250`; telemetry tool call id `call_1971a554c87041fa8e2fecb9b6796353` |
| Fabric response ids (telemetry) | `resp_fab2h3b67CO8upEQYkwtHnW6ixJC` (call 1) and `resp_fabRfAdeqvTWp3kOIpecbXqMHWJJ` (call 2) |
| Payload in the response | `{"type": "mcp_tool_execution_error", "content": "MCP tool call failed"}`, status `failed`, no output. The response itself has `error: null`. |
| Telemetry tool result | `RuntimeError\nEncountered exception: <class 'RuntimeError'>.` (no message or stack retained) |

## Timeline (UTC, telemetry)

| Time | Side | Span | Duration | Result |
|---|---|---|---|---|
| 21:10:25.956 | Foundry | execute_tool fabric (call 1) | 177.0 s | "MCP tool call failed" |
| 21:10:39 | Fabric | invoke_agent (`resp_fab2h3…`) | 161.9 s | ok |
| 21:13:22.956 | Foundry | tool.call.result | 0.7 s | RuntimeError |
| 21:13:24.619 | Foundry | execute_tool fabric (call 2) | 101.4 s | "MCP tool call failed" |
| 21:13:33 | Fabric | invoke_agent (`resp_fabRf…`) | 85.5 s | ok. Inside it, 3 of 4 `analyze_semantic_model` steps hit `AskPBIRetryable` and were retried internally. |
| 21:15:06.059 | Foundry | tool.call.result | 0.6 s | RuntimeError |

## What is supported, and what is not

- **Supported localization:** both Fabric data-agent runs completed successfully on the Fabric side. The
  Foundry MCP layer recorded the error while handling the result: a `RuntimeError` about 0.6–0.7 s after Fabric
  finished, which it then surfaced as "MCP tool call failed". In both cases the failure sits between Fabric
  completing and Foundry handing the tool result to the model.
- **Unknown:** the exact transport or result-handling cause. Telemetry has no inner exception, `exceptions` and
  `traces` are empty, there is no Fabric audit (no admin role), and no successful Foundry→Fabric span is retained
  for comparison.
- **Not ruled out in general:** auth, capacity or the size and shape of the result. The Fabric agent ran as the
  caller in these two runs, so on-behalf-of auth worked here. Fabric listing its tools successfully proves only
  that discovery worked.
- **Not a plain 100 s cut-off:**
  - the documented 100 s limit is for **non-streaming** calls, and this run was streamed;
  - streamed Fabric calls in earlier runs succeeded at up to 128.0 s (25 successful calls, 20–128 s);
  - the errors appeared when Fabric's result came back (0.6–0.7 s after completion), not at a fixed 100 s.

  Both failed Foundry spans did last longer than 100 s (177.0 s and 101.4 s), so a duration-related
  result-return path cannot be excluded.

## Documentation reviewed

1. [Connect agents to MCP server endpoints](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/model-context-protocol)
   (updated 2026-10-29):
   - Known limitations: "Non-streaming MCP tool calls have a timeout of 100 seconds … If your use case requires
     longer processing times, run the agent in background mode with a supported model, optimize the server-side
     logic, or break the operation into smaller steps."
   - Long-running operations (preview): background mode "lets MCP tool calls exceed the 100-second non-streaming
     timeout". The MCP server must implement MCP tasks and return `io.modelcontextprotocol/related-task`. It
     "works with any model that supports background mode, such as gpt-5.4 or gpt-5.5". The request sets
     `background: true`, then polls the response id until it is `completed`.
   - The page lists no known issue matching a `RuntimeError` after a successful tool completion.
2. [Connect agents to Microsoft Fabric with Fabric IQ](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/fabric-iq)
   (preview):
   - The data-agent endpoint pattern `…/v1/mcp/workspaces/{workspaceId}/dataagents/{dataAgentId}/agent`, which is
     what karel uses through the generic `mcp` tool with `UserEntraToken`.
   - "Among the Fabric IQ item types, only the data agent MCP endpoint supports long-running operations through
     background mode … set background to true and poll the response until it completes."
3. [Use the Microsoft Fabric data agent (preview)](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/fabric):
   - the deprecated `fabric_dataagent` tool (deprecated 6 Nov 2026), which karel does **not** use;
   - its troubleshooting table, which lists only connection timeout, unauthorized, not-found and empty-result
     cases.
4. A community thread, [Agent with Fabric data agent tool times out at 100s even in background mode](https://techcommunity.microsoft.com/discussions/azure-ai-foundry-discussions/agent-with-fabric-data-agent-tool-times-out-at-100s-even-in-background-mode/4552775)
   (2026-09). This is **not** Microsoft documentation:
   - the Fabric data-agent MCP server advertises MCP tasks (`execution.taskSupport: optional`);
   - a background-mode timeout was reported, and later "resolved … after we opened a support ticket", with no
     cause given.

   It shows that this result-return path has had preview defects. It is not evidence for this run's cause.

## Proposed supported workaround (not implemented, needs authorization)

**Use background mode for the smoke request.** Send the existing request with `background: true` and poll the
response id until it reaches a terminal status. There would be no change to the agent's tools, connections,
model or Fabric configuration.

Why it targets the localized failure: with background mode, a task-capable server can return a task reference,
and the runtime collects the result once the task finishes. That replaces the blocking result-return path, which
is where both failures occurred. Using gpt-5.5 for this is documented.

Unverified for this repository, to be settled offline first and then by one authorized run:

- **Endpoint.** The docs examples use `{project}/openai/v1/responses` with an `agent_reference`. The smoke test
  calls `/agents/{name}/endpoint/protocols/openai/responses`, and background support there is not documented.
- **Streaming.** Background mode plus SSE is not documented for Foundry. Polling would lose the per-item SSE
  timeline. The stored response still has every output item, call id and error, but not the timing.
- **Approvals.** The v4 do_action approval gate in background mode needs a test: the response stops with an
  approval request, and the run must deny it and continue.
- **Not guaranteed.** Background mode does not guarantee success. The community report saw a background-mode
  failure before a service-side fix.

A bounded implementation would be:

1. Test-first: an opt-in smoke flag such as `--background` that posts `background: true` and polls GET
   `responses/{id}` with a bounded deadline. It must reuse the same evaluation, approval-denial and trace-safety
   checks, record that the mode was background, and never retry a failed response.
2. Offline tests with recorded or fake responses: `queued` → `in_progress` → `completed`/`failed`, the approval
   gate, and the deadline.
3. One authorized v4-only first-attempt run. There would be no redeployment, unless rule 13 is approved
   separately.

**Secondary, documented option (not proposed now):** "break the operation into smaller steps". Narrower Fabric
questions might shorten Fabric's runtime (call 1 took 161.9 s). This would change the instructions, and the
earlier broad questions succeeded at 97–128 s, so it is not clearly targeted at this failure.

**Escalation path (owner decision, not submitted):** a Foundry support case giving the response id, the call ids,
both Fabric response ids, the timestamps and the RuntimeError result.
