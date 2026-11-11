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

- **Endpoint.** Settled offline. The documented Python and C# samples use the same agent endpoint the smoke test
  calls (see "Background transport: contract and the #10 GET 404" below). Whether a background response can be
  read back there is still unverified live.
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

## Background transport: contract and the #10 GET 404 (offline feasibility, implemented opt-in)

### Endpoint contract from primary sources

- [Connect agents to MCP server endpoints, "Run background mode with code"](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/model-context-protocol#long-running-operations-preview)
  (ms.date 2026-10-28):
  - **Python:** `project.get_openai_client(agent_name=AGENT_NAME)`, then `responses.create(input=…, background=True)`,
    then `responses.retrieve(response.id)` while the status is `queued` or `in_progress`.
  - **C#:** `GetProjectResponsesClientForAgent(agentName)` with the same create, `Background = true` and
    retrieve loop.
  - **REST, JavaScript and Java** instead post to the project route `{project}/openai/v1/responses` with an agent
    reference. The samples disagree on the body key: REST uses `"agent"`, JavaScript uses `"agent_reference"`.
- `azure-ai-projects` 2.10.0 (PyPI wheel, `azure/ai/projects/_patch.py`, `_resolve_openai_base_url` and
  `_resolve_openai_query_params`):
  - with `agent_name`, `base_url` is `{endpoint}/agents/{agent_name}/endpoint/protocols/openai`;
  - the default query is `api-version` = the client default `v1`.
- So the documented Python sample sends `POST /agents/{name}/endpoint/protocols/openai/responses?api-version=v1`,
  then `GET …/responses/{id}?api-version=v1`. That is the smoke test's existing target, so the transport target
  does not change. The project route is not used: its samples disagree on the body key, and using it would move
  the target.
- **Header difference.** With `agent_name`, the SDK also sends a `Foundry-Features` header that opts into preview
  agent kinds: workflow, external, draft, voice, digital worker, GitHub Copilot and skills. `karel-v4` is a prompt
  agent, and the existing non-background calls on this endpoint work without the header. The smoke client does
  not send it. Whether background mode needs it is unverified, and it is not added without evidence.

### The #10 GET 404, reconciled from the saved #10 probe output

The #10 session's tool output is saved in its own session state; nothing was re-run. It read two responses that
had been created synchronously, with no `background` and no `stream`, on the agent endpoint as Jana. In both
cases the client had timed out while the server finished:

| Request (Jana, `https://ai.azure.com` token) | Result |
|---|---|
| `GET /agents/karel-v1/endpoint/protocols/openai/responses/resp_08e6c37e…?api-version=v1` | 404 "Response with id … not found." (request id `fbb57f14…`) |
| `GET /openai/responses/resp_08e6c37e…?api-version=v1` | 400 "api-version=v1 is not allowed. Use /v1 path instead." |
| `GET /openai/v1/responses/resp_08e6c37e…?api-version=v1` | 400 "api-version query parameter is not allowed when using /v1 path" |
| `GET /openai/v1/responses/resp_08e6c37e…` and `…/resp_0e090c14…` | 404 "not found" (request ids `1b7432eb…`, `a1ba48d8…`) |

- **Same as the background poll:** the path, the `api-version`, the user and the token audience.
- **Different from the background poll:**
  - those responses were not background responses;
  - their returned objects carry `background: false` and `store: null` (run 3's response looks the same);
  - their client connection had dropped before they completed.
- Run 3's response record also shows `previous_response_id: null`. Its approval continuation, `respond_to_approvals`, sends `previous_response_id` and works on the same endpoint (probes 2 and 3 in `docs/evidence/issue-13-probes/probes.json`). So the service keeps continuation state even for responses that a GET does not return.
- **Counter-evidence from #13:** the saved #13 response records were read back after their runs with this exact GET
  on the agent route (`…/protocols/openai/responses/{id}?api-version=v1`, as Jana). Those records are
  `resp_08311ab7…` (run 1, `docs/evidence/issue-13-run1/v4-failed-response.json`), `resp_051bf057…` (run 2, `docs/evidence/issue-13-run2/v4-failed-response.json`)
  and `resp_03798222…` (run 3, `docs/evidence/issue-13-run3/v4-response.json`). They are also synchronous
  responses with `background: false` and `store: null`.
- **Conclusion:** the #10 404 holds only for the two probed ids (`resp_08e6c37e…`, `resp_0e090c14…`, `karel-v1`)
  under their conditions. It is not a general rule that synchronous responses cannot be read back. Its cause is
  not determined from the saved evidence. It neither confirms nor refutes reading back a background response,
  which the documentation says can be read back.
- **If it recurs:** the poll fails at once as `responses-api: get response … failed: HTTP 404`. The response id is
  kept, and there is no retry and no new POST.
- `store` is not sent, because the documented samples do not set it.

### What is implemented (opt-in; streaming stays the default)

- **`FoundryClient`:**
  - `create_response(..., background=True)` and `respond_to_approvals(..., background=True)` add
    `"background": true` to the existing body on the same agent endpoint.
  - `get_response(agent, id)` sends a GET to `…/responses/{id}?api-version=v1`.
- **`wait_for_response`:**
  - It polls only while the status is `queued` or `in_progress`.
  - It sends only GETs: it never re-posts and never cancels (a cancel endpoint is not documented here).
  - Any other known status (`completed`, `failed`, `incomplete`, `cancelled`) goes to the existing evaluation.
  - Every returned or polled response must have a non-empty string id and a known status. A poll must return
    the polled id. A response that is not `failed` must not carry an `error` (a contradictory envelope).
    Otherwise it fails closed as `PollError`: a missing or unknown status, a non-string or unrelated id, or a
    `completed` or pending response with an error. This applies to the created response, every poll and every
    continuation.
  - The deadline is total:
    - no GET starts at or after it, including after the sleep that reaches it;
    - a GET that returns after it is not accepted (`PollTimeout`);
    - each GET's request timeout is the remaining budget, capped at 120 s.
  - A GET error such as a 404 raises at once.
  - The poll interval is 5 s, as in the documented sample.
- **`run_smoke(..., background=True)`:**
  - The same agent, tools, `include`, evaluation, trace safety, approval denial and continuation checks apply.
  - One total `RESPONSE_TIMEOUT` (900 s) covers the whole version, including the first response and every
    denial continuation.
  - No POST or GET starts after the deadline, so there is no late denial continuation.
  - Each request's timeout is the remaining budget, capped at 120 s.
  - A create or continuation result returned after the deadline is not accepted.
  - A response still pending at the deadline fails the version as `responses-api: no response (PollTimeout …)`.
  - Each response id is kept as soon as it is known, without needing the optional timeline. This covers the
    created response and every continuation, so the ids survive a 404, a timeout or an uncorrelated poll.
  - With approval continuations, a first response that did not end `completed` is a `background-status` failure,
    so the continuation's status does not hide it.
  - The timeline records each response's status changes, with seconds and response id. It does not record
    per-item timing: the stored output items, call ids and errors are kept, but their start and end times are not.
- **CLI:**
  - `python3 -m miq_demo.smoke --versions v4 --background …` uses plain requests. Each is bounded by the
    smaller of 120 s and the version's remaining budget.
  - JSON output records `"transport": "background"` or `"stream"`.
- **Tests:** `tests/test_foundry_background.py` (29 tests, written to fail first). 11 were added after the
  review of `95b5e3c`, 4 after `374a5e5` and 1 after `86f3d42`. They cover:
  - the endpoint, body and GET path;
  - a 404 with no retry;
  - the polling states and terminal statuses;
  - the deadline and the missing id;
  - a create or GET that returns after the deadline;
  - no denial continuation posted after the deadline;
  - request timeouts bounded by the remaining budget;
  - missing or unknown status and an uncorrelated poll id;
  - non-string or empty ids, and error envelopes on a non-`failed` response (on create, poll and continuation);
  - malformed ids never reaching `response_id`, `response_ids` or the timeline, with and without a timeline;
  - ids kept on a 404 without a timeline, including a continuation id;
  - a failed first response not hidden by its continuation;
  - a v4 background run whose `do_action` is denied and continued with background;
  - a timeout or failed response that is not re-posted;
  - the CLI being opt-in.
- The full suite passes, and all frozen #10, #11 and #13 replays produce byte-identical output.

### Still unverified (only an authorized live run can settle these)

1. Whether a background response can be read back with a GET on the agent endpoint. The docs say yes. #13's
   synchronous responses were read back on that route, while #10's two probed ids returned 404 for an
   undetermined reason.
2. Whether a denial continuation (`previous_response_id` plus `background: true`) is accepted. The docs show no
   continuation example.
3. Whether the Fabric call really takes the MCP-task path (`io.modelcontextprotocol/related-task`) and avoids
   the result-return failure. Evidence would come from the stored output items and the #7 telemetry.
4. Whether the `Foundry-Features` header is needed.

Nothing was deployed or sent, and no live request was made. A trial needs integration review and then a user
decision.

**Update after the single authorized trial ([run 4](../issue-13-run4/README.md)):**

1. Background create and GET polling on the agent endpoint both worked live: queued, then in_progress, then
   completed, and the response was read back afterwards.
2. The denial continuation was not exercised, because there was no approval.
3. The Fabric call completed with its output, but no related-task marker is visible, so neither the path nor
   background causality is proven.
4. The `Foundry-Features` header was omitted, and this single trial completed without it. That is not a general
   claim about whether the header is needed.

The run still FAILED acceptance as scored.
