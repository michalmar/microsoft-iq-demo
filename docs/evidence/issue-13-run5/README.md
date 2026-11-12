# Issue #13 run 5: karel-v4 on gpt-6.1-sol (staged model trial), FAIL with rollback

This run was user-directed. The user approved a staged switch of Karel's chat model from gpt-5.5 to GPT 6.1 Sol,
accepting that Foundry Agent Service tool support for gpt-6.x is undocumented (see [chat-model.md](../../chat-model.md)).
The approved stages were: create the deployment, move v4 only, make ONE background v4 run, and make a v0–v3 run only
if v4 passed. **v4 failed, so v0–v3 were not deployed or run.**

The code is `ee0d866` (integration tip after review of `d467f24`; see `code-pin.txt`). The checker, instructions and
tools are unchanged from run 4. All times below are UTC on 2026-11-12.

## Stages

| Stage | Time | Result | Evidence |
|---|---|---|---|
| Snapshot | before 06:56:35 | gpt-5.5 at 500 units (500k TPM, 500 RPM); karel-v0…v4 latest versions 7/7/6/4/4, all on gpt-5.5, v4 sha256 `cbf133fd94f9…` (the same as run 4) | `snapshot-before.json` |
| Create deployment | `deployment-create-started.txt` | `gpt-6.1-sol` 2026-09-29, GlobalStandard, capacity **500**, Succeeded. Rate limits **500,000 tokens/min, 500 requests/min**. No other deployment or agent changed. | `deployment-create.json`, `snapshot-after-deployment.json` |
| Deploy v4 | `deploy-v4-started.txt` | karel-v4:4 → **karel-v4:5**. The only definition change is `model` (gpt-5.5 → gpt-6.1-sol); v0–v3 are unchanged. | `deploy-v4.jsonl`, `snapshot-after-v4-deploy.json` |
| ONE v4 run (Jana, `--background`) | 06:57:35 → 06:59:02 | **FAIL** (see below) | `started.txt`, `smoke.jsonl`, `stderr.txt` (empty), `exit.txt` |
| Read the failed response | after the run | One read-only GET of the same response id as Jana, to record the error envelope. No repost, retry or cancel. | `v4-response.json` |
| Roll back v4 | `rollback-v4-started.txt` | `MIQ_CHAT_MODEL=gpt-5.5 agents --versions v4`: karel-v4:5 → **karel-v4:6**, a definition identical to v4:4 (sha256 `cbf133fd94f9…`) | `rollback-v4.jsonl`, `snapshot-after-rollback.json` |

## The v4 failure

- Response `resp_0891286f53272472006af56365ee048193b6625137c4d2286a`, model `gpt-6.1-sol`.
- Status timeline (seconds from the start of the run): `queued` 5.7, `in_progress` 11.9, `failed` 86.3. This is far
  below the 900 s deadline.
- The service's error envelope:
  `{"code": "tool_user_error", "type": "invalid_request_error", "message": "A user error occurred while executing a tool call."}`
- The response output has only three `mcp_list_tools` items (fabric, foundry_iq, work_iq). There is no tool call item,
  no message and no usage.
- There were no approval requests, so nothing was approved, sent or stored.
- Smoke failures: `status: response status is 'failed'` and `answer: empty answer`.

**What this shows.** On this tenant's Foundry Agent Service, with v4's unchanged tool set, the gpt-6.1-sol response
ended `failed` with the service error `tool_user_error`. The returned output is tool discovery only (`mcp_list_tools`).
It contains no tool call item, so no executed call and no failing tool is identified. The error message names neither
a tool nor a cause, and `web_search` (Bing) does not appear in the output at all. This is one run. It is not proof of which tool or which model capability is unsupported, and it does not show
whether v0–v3 (which have fewer tools) would work. Per the approved plan, no diagnosis probes, retries, prompt changes
or tool-architecture changes were made.

**Later read-only diagnosis.** See [diagnosis.md](diagnosis.md). In this run the Fabric MCP listing returned zero
tools; in run 4 it returned one. The F8 capacity had been suspended at 2026-11-11 23:37:05, between run 4 and run 5. A
later gpt-5.5 call at 07:12, not made by this session, failed with the same `tool_user_error`. The evidence
points strongly to the Fabric precondition (a correlation, not a proven exclusive cause); the model is not shown at fault.

## State left behind

- All five Karel agents serve gpt-5.5 with exactly the definitions they had before this run (v4 as version 6).
- The `gpt-6.1-sol` deployment (500 units) still exists. It was not deleted, because deletion was not authorized. It
  holds the remaining regional GlobalStandard quota for gpt-6.1-sol (now 1000 of 1000). Pricing is per token, so an
  unused deployment has no token cost.
- At this run's code pin (`ee0d866`) the default `MIQ_CHAT_MODEL` was still `gpt-6.1-sol`. The follow-up source
  rollback restores `gpt-5.5` as the default and keeps `gpt-6.1-sol` as an explicit opt-in (see
  [chat-model.md](../../chat-model.md)).
- Cost basis: **unknown.** The failed response reports no `usage`, so its billable tokens and spend are not established
  by this evidence. No billing data was read, and no estimate is made from wall-clock time or assumed reasoning. The
  only price evidence is the gpt-6.1-sol GlobalStandard per-token rates in chat-model.md.
