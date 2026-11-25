# #24 — code and deployment preparation evidence

Observed **2026-11-25**. Starting integration revision:
`f79ccc36adc7abdc13960223c2d59552a7a6a93b`.

**NOT DEPLOYED. NOT LIVE ACCEPTED. #24 and #21 remain open.**
No tracker/PR writes, pushes, app sessions, cloud resource/Teams mutations,
admin approvals, hiring, installation, signal sending or v4 invocation were
performed. Actual private pilot inputs were not read or copied.

## Delivered seams and TDD

The canonical spec already agrees the event→observable-transport seam.
This implementation additionally uses the explicitly requested shared
Table/service boundary and actual pinned SDK connector/HTTP boundary.
Tests preceded each implementation slice; subsequent cases strengthen the
same behavior rather than claiming new live acceptance.

| Slice | Observed red | Green implementation / retained evidence |
| --- | --- | --- |
| Independent Table claims through the existing handler | `SharedTableTest`: missing `extensions.hlidac.table_state` | `create_entity` INSERT + hashed stable keys, shared-client collision; eight independent handlers, fresh client/store restart, one send |
| SDK Activity → same handler → `context.send_activity` | `ActivityBoundaryTest`: missing `extensions.hlidac.hosted` | Native typed Activity normalization and synchronous-handler/async-context bridge |
| Trusted actor/tenant/scope filtering | Negative Activity matrix initially produced sends/errors | Reject role-only, bot/agent/unknown/malformed actor, missing/mismatched tenant, wrong chat/channel/type and buffered delivery; SDK-invalid model construction was separated from adapter inputs |
| Actual SDK connector POST boundary | `ConnectorBoundaryTest`: missing `extensions.hlidac.transport` | Retry-capable actual aiohttp/SDK control: two POSTs; guarded 503/307: one; accept-then-timeout fake: one attempt and persistent `unknown`, no send by fresh handler |
| Disabled/missing live configuration | `Settings.__init__` rejected the new `enabled` test field | Explicit required configuration; default disabled, no shared-store/local fallback |
| Independent native host, SDK state/privacy | Package test subprocess: missing `extensions.hlidac.main` | Real native host constructed with fake Table client and synthetic platform configuration, no network; non-hosted startup denied; SDK state discarded |
| **Full SDK error pipeline** | Actual `run_pipeline` invoked SDK's default callback: traceback and attempted error message, then untrusted fake HTTP timeout | Override **public** `adapter.on_turn_error`; fixed operational failure propagates, zero error/trace POSTs, no details. This was not fixed merely at the business handler |
| Malformed actor IDs inside an otherwise valid SDK Activity | **Two failures**: whitespace/newline IDs incorrectly sent alerts | Explicit whitespace/control rejection; [actual red](ticket-24-red-actor.txt), [green](ticket-24-green-actor.txt). Only the workspace prefix in the red transcript is normalized to `<worktree>`; all IDs/text are synthetic |

Primary red/green commands used the individual public test classes/methods:

```sh
.venv/bin/python -m unittest tests.test_hlidac_hosted.SharedTableTest -v
.venv/bin/python -m unittest tests.test_hlidac_hosted.ActivityBoundaryTest -v
.venv/bin/python -m unittest tests.test_hlidac_transport -q
.venv/bin/python -m unittest tests.test_hlidac_package -q
.venv/bin/python -m unittest tests.test_hlidac_hosted.ActivityBoundaryTest.test_untrusted_or_malformed_actors_and_tenant_scope_never_send_or_claim -q
```

Final validation:

- [Offline + new SDK/store/packaging tests](ticket-24-tests.txt):
  **29 tests, OK**. Includes original 18 offline cases and 11 hosted-boundary
  cases; matrices exercise additional negative inputs.
- [Unchanged demo regressions](ticket-24-regression.txt):
  **77 passed, 117 subtests passed**, using the parent's existing pytest venv:
  `test_agent_definition.py`, `test_webapp.py`, `test_run_context.py`,
  `test_workiq_seed.py`, `test_hlidac.py`.
- Simulation: `mode=SIMULATION`, `live_teams_verified=false`, message counts
  `[1, 0]`. No new simulation fixture, original seed/reset or source data.
- `pip check`: no broken requirements in the isolated SDK environment.
- Dockerfile COPY allowlist copied into an isolated repository-local package
  and imported with `python -I`, without the original application on its path.
  **Not a Docker build/start**: the Docker daemon is unavailable.
- Both extension-only Bicep files compiled with installed **Bicep 0.43.8**.
  Store ARM contains only Storage account/table service/table; grant ARM only
  the role assignment scoped to the existing dedicated table.
  **No Azure what-if, deployment validation or provisioning was executed.**
- Unified `azure.yaml` passed the fetched official **generic azd JSON schema**.
  Provider-specific properties are open in that schema; **not proof** that the
  installed older Foundry provider accepts/deploys the unified configuration.

SDK/source and configuration check details: [ticket-24-sdk-checks.txt](ticket-24-sdk-checks.txt).
The original full-suite baseline was supplied by the coordinator; it was not
rerun or misreported as a clean full-suite result here.

## Persistence, retries and identity findings

`TableIncidentStore` has no session-local state. All clients use the same
chat + UD-001 + configured incident-instance key. Only an atomic service
INSERT returns success; every collision blocks sending. Explicit ETag
`IfNotModified` finalization never releases a claim. Fake service tests cover
independent concurrent handlers/clients, restart, `unknown`, retained
`in_flight`, outcome ETag conflict, unavailable store and INSERT accepted but
acknowledgement lost. They show **offline service-contract behavior**, not a
measured Azure concurrency/RBAC/network outcome.

The installed **M365 SDK 1.9.0** connector is aiohttp-based, not an msrest/Azure
Core retry client. **aiohttp 3.14.5** retries persistent connections only for
idempotent methods; POST is excluded. Its supported **per-request
`middlewares=()` and `allow_redirects=False`** are explicitly set on every
connector POST through public client/session setters. Tests show an otherwise
retrying HTTP session really does retry, then show suppression, including
accept-then-timeout. No unsupported `retry_count` knob, global monkeypatch or
handler-only retry assumption. Versions affecting this boundary are pinned.

The native host's digital-worker outbound identity is derived by the SDK;
outbound `ClaimsIdentity` is intentionally anonymous in this SDK mode. **It
is not human authentication evidence.** Public access must be protected by
Foundry **BotServiceRbac**, with no direct public container route. Within that
trusted Teams path the adapter requires actual Teams user ID/AAD object ID and
tenant/scope fields, not just `from.role`. Missing fields mean silence, not a
Graph user/history lookup.

The [official token-service reference](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/hosted-agent-token-service)
confirms explicit `ManagedIdentityCredential()` selects the **current
instance's agent identity**. In an Autopilot this differs from the default
hosted-agent identity. Grant only the verified hired identity's principal ID
Storage Table Data Contributor **at the table scope**, after human hiring and
before enabling the pilot. No token, key/listKeys, connection string, person,
project MI or blanket blueprint grant in runtime.

## Ready versus blocked

- [x] Additive native Activity code, same deterministic handler, no model/IQ/v4
  calls, no welcome/error/business replies for invalid input.
- [x] Dedicated container build context and digest-based separate deployment
  config; original root Dockerfile/azure.yaml/infra/pipeline untouched.
- [x] Cross-sandbox Table contract, atomic claim, minimal hashed metadata,
  failure closed, no sandbox-local live fallback, no automatic resend.
- [x] New dedicated StorageV2/Table and exact-table role assignment templates;
  original private storage is not changed.
- [x] Autopilot publication template, chat-only RSC fragment, manager/hiring
  governance, independent disable/retire/delete instructions.
- [x] User target/cost/shared-store/submission approval and human-created chat/
  participant consent are reported in the coordinator's research. These are
  **not** admin consent, hiring or live evidence.
- [ ] **Local provider update required:** installed `azure.ai.agents`
  **1.0.0-beta.7**, `azure.ai.projects` **1.0.0-beta.9** are below documented
  unified-schema minima beta.20/beta.14. Available catalog versions observed:
  1.2.0 / 1.1.1. No extension was updated here.
- [ ] Parent review/merge, approved remote ACR build and image/runtime check.
- [ ] Dedicated account/table provision, runtime RBAC and actual multi-session
  Azure shared-store/identity/network verification.
- [ ] Existing project ACR connection/pull access verification with its
  LegacyRegistryPermissions mode; no registry mode/admin change.
- [ ] Frontier terms/eligibility, free applicable seat and native hosting/
  Autopilot/RSC capability confirmed by accountable admin.
- [ ] Actual Foundry registration, blueprint ID and protected Activity endpoint;
  approved Autopilot submission and admin consent/policy, Jana-only hiring.
- [ ] Human hire: named instance's own identity **and account**, Jana manager;
  correct current-instance Table grant, dedicated-chat installation/RSC.
- [ ] Verified activation/version routing and human Teams acceptance: Lukáš's
  manual no-mention signal, exactly one named-instance Czech alert and negative
  cases; Jana's manual unchanged v4 run; independent disable verified.

**Parent deployment handoff:** [hosted-pilot.md §2](../hosted-pilot.md#2-approved-deployment-and-blueprint-submission--owner-only)
contains exact commands and ordering: new dedicated store → remote image build →
disabled extension-only deploy → blueprint submission → human admin/hiring/RSC →
verified current hired identity's **table-only** grant → explicitly enabled
extension-only version → human acceptance. No ordinary-bot fallback if blocked.
