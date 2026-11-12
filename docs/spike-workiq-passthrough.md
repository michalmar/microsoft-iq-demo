# Spike #5: UserEntraToken MCP passthrough for prompt agents (Work IQ)

**Update (2026-11-11, Jana run): Work IQ works as Jana.** Jana completed her interactive MFA sign-in, then a device-code `az login` into a dedicated profile (`$HOME/.azure-365-jana`; a browser sign-in alone does not populate CLI caches). `python3 -m miq_demo.spike_workiq --azure-config-dir $HOME/.azure-365-jana --as-user jana.kralova@…` returned outcome **`data`** (exit code 0). The caller was `jana.kralova@mngenvmcap372348.onmicrosoft.com`. Work IQ `fetch` returned Graph `/me` with status 200, `displayName: Jana Králová` and `userPrincipalName: jana.kralova@…`, and her calendarView (`users('e1106a9a-…')`, status 200, empty at run time). Jana's billing coverage is confirmed, because Work IQ answered instead of returning `billing_policy_missing`. No consent prompt appeared: the tenant `WorkIQAgent.Ask` grant covers her. Throwaway resources were removed. **Not yet verified:** Playground as Jana, the Fabric/data-agent path (#8/#13), and the Entra sign-in log row for Jana (the admin Graph token hit a CAE re-auth challenge, so the log query was not run). M2 is therefore satisfied for the Work IQ Responses path only.

**Update (2026-11-11, admin re-run): billing gate cleared (admin only at that point).** After the user configured metered Work IQ billing in the portal, `python3 -m miq_demo.spike_workiq --as-user admin@…` returned outcome **`data`** (exit code 0). Work IQ `fetch` returned Graph `/me` with status 200 and `userPrincipalName: admin@MngEnvMCAP372348.onmicrosoft.com`, plus the admin's calendarView (status 200, empty). The tool therefore ran as the caller: admin. Jana was verified later (see the update above). Throwaway resources were cleaned up again.

**Original result (2026-11-10): clearly diagnosed failure. Two separate human gates block a Work IQ answer as Jana.
The passthrough mechanism itself works.** No Work IQ data was returned for any caller, so this spike does not claim
end-to-end success.

The following table records the original 2026-11-10 observations; its billing failure, Jana token failure and Playground prediction predate the successful admin and Jana Responses runs above. They are historical evidence, not current gates. Canonical Jana evidence: [#5 verification](https://github.com/michalmar/microsoft-iq-demo/issues/5#issuecomment-6789781148).

| Question | Answer | Evidence |
|---|---|---|
| Does a prompt agent forward the *caller's* identity to Work IQ? | **Yes.** Foundry performs an on-behalf-of (OBO) token exchange for the user who calls the Responses API. | Entra sign-in log, 2026-11-10T22:33:54Z: non-interactive user sign-in, user `admin@…`, client **Azure Machine Learning Services** (`18a66f5f-…`, the Foundry first-party app), resource **Work IQ** (`fdcc1f02-…`), errorCode 0 |
| Is the tenant-wide consent from #4 enough for the OBO hop? | **Yes, for admin.** There was no consent prompt. Foundry listed all 12 Work IQ MCP tools and invoked `fetch`. | `mcp_list_tools`, then `mcp_call fetch(/me, /me/calendarView)` in the Responses payload |
| Does Work IQ return data? | **No, for any user.** Every call returns `The caller tenant does not have a billing policy configured for WorkIQ.` This happens even for admin, who has a Microsoft 365 Copilot license. | `python3 -m miq_demo.spike_workiq` → outcome `billing_policy_missing` (also reproduced in an earlier ad-hoc run) |
| Can Jana obtain a delegated token? | **No.** Tenant Conditional Access policy *"Multifactor authentication for Microsoft partners and vendors"* (All users, All apps) blocks password-only sign-in with `AADSTS50079` (user must enroll in MFA). This applies to `ai.azure.com`, Graph and ARM. #9 hit the same error independently. | ROPC attempts for `https://ai.azure.com`, `https://cognitiveservices.azure.com`, Graph and `az login` |
| Playground evidence | **Not captured.** Signing in to the Foundry portal is an interactive human step. The Playground uses the same Responses endpoint and connection, so it would hit the same billing error. | — |
| Is Jana's data reachable independently of seeding? | **Yes (app-only Graph).** The profile is OK (`usageLocation` CZ, enabled). The mailbox answers. The calendar is empty. The inbox has 1 system mail. Mailbox language and time zone are unset, which means Jana has never signed in. Seeded content belongs to #12 and was not touched. | seeder app, read-only |

## What we built and cleaned up

- Throwaway connection `spike5-workiq` (ARM, api-version 2025-06-01):
  - `authType: UserEntraToken`
  - `audience: fdcc1f02-fc51-4226-8753-f668596af7f7`
  - `category: RemoteTool`
  - `group: GenericProtocol`
  - `target: https://workiq.svc.cloud.microsoft/mcp`
  - `metadata.type: custom_MCP`
- Throwaway prompt agent `spike5-workiq` (an earlier ad-hoc run used `spike5-workiq-jana`), model `gpt-5.5`, with the tool `{"type":"mcp","server_label":"workiq","server_url":…,"project_connection_id":"spike5-workiq","require_approval":"never"}`.
- Creating an agent also creates an Entra **agent identity and blueprint**. Deleting the agent removed both. We verified via Graph that the IDs no longer exist.
- Everything is removed. The project now holds only the `appinsights` connection and `karel-v0`.

Re-run (always cleans up, refuses names that don't start with `spike5-`):

```sh
export AZURE_CONFIG_DIR=$HOME/.azure-365 AZD_CONFIG_DIR=$HOME/.azd-365 PYTHONPATH=src
python3 -m miq_demo.spike_workiq --as-user admin@MngEnvMCAP372348.onmicrosoft.com
# as Jana, using her dedicated MFA-backed profile:
AZURE_CONFIG_DIR=$HOME/.azure-365-jana az login --tenant a7b1484c-f66a-496a-b1cf-35631a50396c   # interactive, as Jana
python3 -m miq_demo.spike_workiq --azure-config-dir $HOME/.azure-365-jana \
  --as-user jana.kralova@MngEnvMCAP372348.onmicrosoft.com
```

The command exits with 0 only when Work IQ returned data. In that case it prints the UPN that Work IQ reported, which is the proof of who the tool ran as.

## Human gates and current verification scope

1. **Work IQ billing: verified for admin and Jana (2026-11-11).** The user configured metered billing in the portal, and both Responses runs returned `data`. This establishes coverage for these callers, not every tenant user. The original billing-policy failure remains recorded above; no further billing setup is a gate for the verified Jana path.
2. **M2: satisfied for the Work IQ Responses path only.** Jana completed MFA sign-in and device-code login into her dedicated CLI profile. The Responses run returned her profile and calendar without a consent prompt. This does not bypass Conditional Access or make password-only ROPC usable.
3. **Still unverified:** Playground as Jana, Fabric/data-agent execution as Jana, and Jana's Entra sign-in-log row. These are not implied by the Work IQ Responses result. The log query was not run after an admin CAE re-auth challenge.

   The tenant `WorkIQAgent.Ask` grant was sufficient for the observed admin and Jana Work IQ runs without a new consent prompt. Fabric consent/permissions and Playground first use still require their own verification.

## Consequences for #8 (Fabric) and #13 (connections/agents)

**#8 outcome (2026-11-11):** the Fabric data-agent connection uses `UserEntraToken` with the Power BI audience, and
`karel-v1` answered the canonical question through Responses as Jana with only the Fabric tool in the trace (see
[docs/fabric.md](fabric.md#karel-v1-fabric-data-agent-as-a-foundry-tool-issue-8)). Jana's sign-in-log row and the Playground remain unverified.

- **The Work IQ UserEntraToken pattern is proven for admin and Jana through Responses.** The original admin sign-in log records the OBO exchange (client `18a66f5f-…`); Jana's returned `/me` establishes her tool identity, not a separately captured Jana sign-in-log row. We expect, but have not verified, that the Fabric data-agent connection (#13) can use `UserEntraToken` with the Power BI audience. It would need the same kind of `AllPrincipals` grant on Foundry's client, which #4 already granted: `DataAgent.Execute.All` and `DataAgent.Read.All`.
- **#8: Fabric is expected to run as the caller (unverified; this spike tested only Work IQ).** Jana (not the admin) needs workspace access and Build/Read on the semantic model and data agent. With Fabric RLS or permissions, answers differ per user.
- **Every passthrough call needs an MFA-backed user token.** This rules out ROPC for smoke tests, Teams seeding as Lukáš/Martina (#12) and SharePoint checks as Jana (#9). Plan device-code or interactive sign-in into dedicated `AZURE_CONFIG_DIR` profiles.
- **#13 outcome (2026-11-11):** the planned stored-draft path was not available in this tenant.
  - `allowed_tools` is `do_action`, `get_schema`, `fetch`.
  - `do_action` always requires approval, and the smoke test denies every request.
  - The Work IQ write-path policy denied a `createReply` draft ("Path is not in the policy allowlist").
  - The user selected unsent, unstored proposals in the answer for all three outputs.
  - No tenant policy or consent was changed.

  The bullets below are the original pre-implementation plan, kept for history. See [docs/work-iq.md](work-iq.md).
- **#13 Work IQ connection.**
  - Use the exact body above.
  - The MCP server exposes 12 tools, including write tools: `create_entity`, `update_entity`, `delete_entity`, `do_action` and `call_function`.
  - The spec requires a draft-only outcome. Any `allowed_tools` restriction must **keep a working draft path**. `create_entity` is the likely draft tool, and drafts may also need `update_entity`. Exclude only tools that send or destroy, such as `delete_entity` and send-type `do_action`. Choose the final allowlist only after a real draft test, which remains unverified; never remove drafts silently. Keep the instructions' "never send" rule.
  - Keep `require_approval: never` only for read and draft tools that are verified safe.
- **#13 integrated smoke and draft-only behavior remain unverified.** The isolated Work IQ read spike clears the billing and MFA gates for Jana's Responses path, not the combined agents, Fabric path or draft-tool allowlist.
  - `miq_demo.spike_workiq.diagnose_workiq_response` names the failure (`billing_policy_missing`, `consent_required`, `tool_auth_failed`, `no_tool_call`), so the smoke test and warm-up can print the exact fix instead of a generic fail.
  - Keep backup videos until the integrated path is verified.
- **The billing policy is a demo-day dependency.** Work IQ usage is metered in Copilot Credits. Put it on the T-60 checklist.
