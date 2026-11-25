# Hlídač: isolated hosted pilot runbook (#24)

**Native hosted version 1 deployed with sending disabled; NOT an accepted Autopilot.**
Current observations and remaining gates: [deployment-pilot.md](evidence/deployment-pilot.md).
Keep #24 and #21 open until the human evidence below exists. Publication,
HTTP 202, `sent` in storage, and simulation are not live delivery evidence.
This is an additive coworker, not v5. The original v0–v4 deployment, identities,
model/tools, UI, data, seed/reset and pipeline are independent and unchanged.

## 1. Offline rehearsal and SDK checks

The [offline runbook](README.md) remains account-free, standard-library-only.
`simulate` and the hosted adapter invoke the **same `handle_activity`**.
For SDK/service-boundary tests, use a separate environment from the original demo:

```sh
# Repository root
python3 -m venv .venv
.venv/bin/python -m pip install -r extensions/hlidac/requirements-test.txt
.venv/bin/python -m unittest tests.test_hlidac tests.test_hlidac_hosted tests.test_hlidac_transport tests.test_hlidac_package -v
python3 -m extensions.hlidac.simulate
```

Tests use fake Table clients and a loopback/fake HTTP service, never Azure or Teams.
Their cross-client concurrency/restart results are **not live Azure concurrency
acceptance**. Actual validation and red–green evidence: [ticket-24.md](evidence/ticket-24.md).

### Runtime boundaries

- `ActivityAgentServerHost(digital_worker=True)` exposes the native Activity
  contract, port 8088/readiness, and the M365 SDK pipeline. There is only a
  `message` handler: no welcome, error, typing, card, business or proactive replies.
- **Authentication is the Foundry public Activity endpoint's `BotServiceRbac`
  boundary**, not a JSON role or an invented local JWT validator. The container
  route is internal plain HTTP behind Foundry, not a public webhook. This pinned
  Python host synthesizes outbound claims (anonymous outbound claims are
  intentional for digital workers); `context.identity` is not proof of a human.
  Leave SDK/platform authentication and agentic reply routing intact.
  Startup rejects a non-hosted process or missing/mismatched platform identity.
  Never expose `/activity/messages` directly, add anonymous public authorization,
  or put a custom webhook in front of this adapter.
- After that trusted channel boundary, filtering requires exact `msteams`,
  `message`, `groupChat`, configured chat and tenant (`channelData.tenant.id`;
  a present conversation tenant must also match). Sender requires a nonempty
  Teams `29:` user ID **and** a nonzero Entra `aadObjectId` GUID, no agentic
  sender IDs, and role absent/`user`. Role alone never qualifies. Unknown,
  bot, agent, malformed and cross-tenant inputs fail closed without a claim.
  No directory lookup, membership/history fetch, Graph connector or tenant-wide
  read is used. If the real authenticated channel lacks these actor fields,
  stop and record the blocker rather than relaxing the check or borrowing a token.
- The reply uses **that SDK TurnContext's `send_activity`**, bound to the exact
  source chat, not a text-supplied destination or a separately constructed HTTP
  client. Treat `serviceUrl` as valid only inside the authenticated native
  channel path; never replay arbitrary external payloads into the container.
- `NoConversationStorage` discards SDK state instead of `FoundryStorage`.
  SDK message/error/body logs are process-wide disabled, observability setup is
  disabled, and the container disables OpenTelemetry. SDK's default adapter
  error callback (which prints a traceback and sends an error/trace) is replaced
  via its **public `on_turn_error` hook**. Only fixed operational codes go to
  stderr; no exception details, messages, tokens or Activity dumps.
- The Table adapter writes only SHA-256 partition/row keys, status and UTC
  timestamps (plus Azure-generated metadata). Key scope is the same configured
  chat + `UD-001` + incident instance across every sandbox. Atomic
  `create_entity` INSERT wins once; 409 collision blocks every later attempt.
  Outcome changes use a fetched **explicit ETag + IfNotModified + REPLACE**,
  never wildcard/upsert. Store errors block sending with concise failure.
  Runtime never creates a table, lists keys, uses a connection string, or falls
  back to local SQLite.
- `in_flight`, `unknown` and `sent` all permanently block another automatic
  attempt. A crash/ambiguous claim or send can intentionally lose an alert.
  There is no lease expiry, reset, recovery resend or exactly-once claim.
  **Never delete/release a row to retry.** A new approved rehearsal needs a new
  configured incident instance; never derive it from a message/session ID.

### Connector retry finding

Pinned Activity **1.0.0**, core **2.3.0**, M365 SDK **1.9.0**, aiohttp **3.14.5**.
The installed connector uses `ClientSession.post`, not an Azure Core/msrest
retry policy. aiohttp's built-in persistent-connection retry excludes POST.
`single_attempt_connector` uses the SDK's public session/setter surfaces to
force **`middlewares=()` and `allow_redirects=False` at each connector POST**,
with a bounded timeout. Thus retry middleware and 307/308 POST replay are
explicitly disabled, without global SDK monkeypatching or imaginary retry knobs.
Tests first demonstrate an SDK session that retries a 503 twice, then one
network POST with the wrapper, and a retry-capable accept-then-timeout HTTP fake
that produces one attempt and durable `unknown` across fresh handlers.
Table request retries are also disabled; a lost INSERT acknowledgement fails
closed rather than guessing whether it acquired the claim.

## 2. Approved deployment and blueprint submission — owner only

**Commands below are a handoff, NOT actions executed by this ticket.**
The integration owner runs them only after merge/review and current approvals.
No root `azd up`, `azd provision`, root Dockerfile/infra or demo pipeline.
No new model/evaluation/tool logic. Do not initialize the inaccessible
Foundry sample repository: use the committed independent context.

Approved target: project **miq-demo**, Foundry **ais-miq-wpztnyltbku34**,
resource group **rg-microsoft-iq-demo**, ACR **crmiqwpztnyltbku34**.
Only image repository/agent **karel-hlidac-dodavek** is in scope.
Keep real chat/person identifiers in operator-private configuration; do not
copy them into tracked templates, fixtures, logs or acceptance documents.

### Prerequisites and stop conditions

1. The human created the dedicated chat and confirmed participant consent.
   The proposed named manager and sole hiring user is **Jana**. Do not create
   another chat, add an operator, read history or use Jana's token.
2. Admin must still verify Frontier enrollment/terms, available eligible
   license, regional native hosting, Autopilot and Teams/RSC availability.
   Earlier read-only seat inventory is not proof of those approvals.
3. **Local toolchain gate discovered during preparation:** azd 1.39.1 is
   present, but installed `azure.ai.agents` is **1.0.0-beta.7** and
   `azure.ai.projects` **1.0.0-beta.9**, below the official unified-config
   minima in `azure.yaml`. Use an **isolated azd config directory** for this
   extension; do not update the prepared demo's shared toolchain/profile.
   Keep the existing operator Azure CLI profile, without copying credentials:

   ```sh
   export AZD_CONFIG_DIR='<private-hlidac-azd-config-directory>'
   export AZURE_CONFIG_DIR="$HOME/.azure-365"
   cd extensions/hlidac
   AZURE_DEV_USER_AGENT=microsoft_foundry_skill azd config set auth.useAzCliAuth true
   AZURE_DEV_USER_AGENT=microsoft_foundry_skill azd extension install azure.ai.agents --version 1.2.0
   AZURE_DEV_USER_AGENT=microsoft_foundry_skill azd extension install azure.ai.projects --version 1.1.1
   AZURE_DEV_USER_AGENT=microsoft_foundry_skill azd extension list --installed --output json
   ```

   Those available catalog versions were observed read-only; recheck current
   availability, minimum versions and deployment help after updating. Do not
   remove the minimum-version guard to make an older provider proceed.
4. Verify the **existing** project ARM ID and ACR ARM ID via read-only lookup;
   verify their existing ACR connection and image-pull grant. The ACR is Basic,
   admin disabled, `LegacyRegistryPermissions`: applicable project pull and
   operator push roles are **AcrPull/AcrPush**, not ABAC repository roles.
   Reuse existing grants where sufficient; never change registry mode or enable
   admin credentials. Legacy mode cannot scope AcrPull/AcrPush to one repository:
   commands here constrain the image name, not registry-wide RBAC. If necessary
   connection/pull access is absent, stop for a narrowly reviewed repair;
   do not run the original provisioning or create models to repair it.
5. Docker daemon is unavailable locally. An approved **remote ACR build** is
   the intended parent path. Container build/start, real Table authorization,
   Foundry registration and delivery are still unverified.

### Missing registry pull: separately approved repair only

Read-only inspection found no ACR connection or project-MI pull grant in the
selected project. The user separately approved **only** `hlidac-registry` and
registry-scoped AcrPull for that existing project MI. The optional template
creates those two additions, not models, project settings, registry settings,
user grants or tool connections. Its managed-identity credential fields follow
the [official connection template](https://raw.githubusercontent.com/microsoft/Foundry-Agent-Solution-Templates/main/private-network-hosted-agent/infra-terraform/modules/container-registry-connection/main.tf).
`isSharedToAll` is project infrastructure discovery, not chat access or all-user
hiring. Keep the connection and role IDs for independently reviewed retirement.

```sh
# Repository root; run only with specific approval for this repair.
az deployment group what-if --subscription "$SUBSCRIPTION_ID" \
  --resource-group rg-microsoft-iq-demo --name hlidac-registry-pull \
  --template-file extensions/hlidac/deployment/registry-pull.bicep \
  --parameters foundryAccountName=ais-miq-wpztnyltbku34 \
    foundryProjectName=miq-demo registryName=crmiqwpztnyltbku34
# Review: one new infrastructure connection and one registry AcrPull assignment.
az deployment group create --subscription "$SUBSCRIPTION_ID" \
  --resource-group rg-microsoft-iq-demo --name hlidac-registry-pull --mode Incremental \
  --template-file extensions/hlidac/deployment/registry-pull.bicep \
  --parameters foundryAccountName=ais-miq-wpztnyltbku34 \
    foundryProjectName=miq-demo registryName=crmiqwpztnyltbku34
```

### New dedicated shared Table account — before activation

**Do not modify `stmiqwpztnyltbku34`**: its public network is disabled and
shared-key auth is false. Use a **NEW StorageV2 account** for this extension.
The template's generated name starts `sthlidac`; verify it does not already
belong to any unrelated workload before applying.

```sh
# Repository root; use the approved subscription, not whatever is active.
# Set SUBSCRIPTION_ID and a fresh globally unique DEDICATED_STORE privately.
az deployment group what-if --subscription "$SUBSCRIPTION_ID" \
  --resource-group rg-microsoft-iq-demo --name hlidac-shared-store \
  --template-file extensions/hlidac/deployment/store.bicep \
  --parameters storageAccountName="$DEDICATED_STORE" location=swedencentral
# Review: NEW account, table service and hlidacclaims table ONLY.
az deployment group create --subscription "$SUBSCRIPTION_ID" \
  --resource-group rg-microsoft-iq-demo --name hlidac-shared-store --mode Incremental \
  --template-file extensions/hlidac/deployment/store.bicep \
  --parameters storageAccountName="$DEDICATED_STORE" location=swedencentral
```

This new account uses TLS/Entra only, `allowSharedKeyAccess=false`, no anonymous
blob access, no account keys. Its public **authenticated** Table endpoint
permits cross-sandbox reachability; this is a dedicated-account network choice,
not opening the old storage or making data anonymous. If policy requires private
egress, stop for separately approved networking; never weaken the existing
account. The template creates **no data-plane grants**.

### Build and deploy disabled

```sh
# Repository root, TAG is the merged reviewed commit SHA.
az acr build --subscription "$SUBSCRIPTION_ID" --registry crmiqwpztnyltbku34 \
  --image "karel-hlidac-dodavek:$TAG" \
  --file extensions/hlidac/Dockerfile extensions/hlidac
IMAGE_DIGEST=$(az acr repository show --subscription "$SUBSCRIPTION_ID" \
  --name crmiqwpztnyltbku34 --image "karel-hlidac-dodavek:$TAG" \
  --query digest --output tsv)

cd extensions/hlidac
AZURE_DEV_USER_AGENT=microsoft_foundry_skill azd env new hlidac-pilot \
  --subscription "$SUBSCRIPTION_ID" --location swedencentral --no-prompt
AZURE_DEV_USER_AGENT=microsoft_foundry_skill azd env set AZURE_RESOURCE_GROUP rg-microsoft-iq-demo
AZURE_DEV_USER_AGENT=microsoft_foundry_skill azd env set AZURE_AI_PROJECT_ENDPOINT \
  https://ais-miq-wpztnyltbku34.services.ai.azure.com/api/projects/miq-demo
AZURE_DEV_USER_AGENT=microsoft_foundry_skill azd env set FOUNDRY_PROJECT_ENDPOINT \
  https://ais-miq-wpztnyltbku34.services.ai.azure.com/api/projects/miq-demo
AZURE_DEV_USER_AGENT=microsoft_foundry_skill azd env set AZURE_AI_PROJECT_ID "$PROJECT_ARM_ID"
AZURE_DEV_USER_AGENT=microsoft_foundry_skill azd env set AZURE_CONTAINER_REGISTRY_NAME crmiqwpztnyltbku34
AZURE_DEV_USER_AGENT=microsoft_foundry_skill azd env set AZURE_CONTAINER_REGISTRY_ENDPOINT crmiqwpztnyltbku34.azurecr.io
AZURE_DEV_USER_AGENT=microsoft_foundry_skill azd env set AZURE_CONTAINER_REGISTRY_RESOURCE_ID "$ACR_ARM_ID"
AZURE_DEV_USER_AGENT=microsoft_foundry_skill azd env set HLIDAC_IMAGE \
  "crmiqwpztnyltbku34.azurecr.io/karel-hlidac-dodavek@$IMAGE_DIGEST"
AZURE_DEV_USER_AGENT=microsoft_foundry_skill azd env set HLIDAC_ALLOWED_CHAT_ID "$PRIVATE_ALLOWED_CHAT_ID"
AZURE_DEV_USER_AGENT=microsoft_foundry_skill azd env set HLIDAC_TENANT_ID "$APPROVED_TENANT_ID"
AZURE_DEV_USER_AGENT=microsoft_foundry_skill azd env set HLIDAC_INCIDENT_INSTANCE "$STABLE_INCIDENT_INSTANCE"
AZURE_DEV_USER_AGENT=microsoft_foundry_skill azd env set HLIDAC_TABLE_ENDPOINT \
  "https://$DEDICATED_STORE.table.core.windows.net"
AZURE_DEV_USER_AGENT=microsoft_foundry_skill azd env set HLIDAC_TABLE_NAME hlidacclaims
AZURE_DEV_USER_AGENT=microsoft_foundry_skill azd env set HLIDAC_ENABLED false
AZURE_DEV_USER_AGENT=microsoft_foundry_skill azd deploy karel-hlidac-dodavek \
  --environment hlidac-pilot --no-prompt
AZURE_DEV_USER_AGENT=microsoft_foundry_skill azd ai agent show --environment hlidac-pilot --output json
```

Supply all shell values from approved private operator input; never `set -x`,
print tokens or commit `.azure`. On a resumed environment use `azd env select`,
not `env new`. `image:` selects the digest, so azd does not rebuild with a local
daemon. There are exactly two services: existing project endpoint + this agent;
no deployments array, connections, tools, root infra or provisioning hooks.
The build command runs from the repository root and names the extension
Dockerfile explicitly: the CLI resolves `--file` before changing build context.
Projects provider 1.1.1 also requires `FOUNDRY_PROJECT_ENDPOINT` to validate the
existing-project dependency. Set both endpoint variables to the same approved
endpoint; verify with `azd ai project show`. Never follow its generic
`azd provision` suggestion against the original demo.
After deployment inspect actual endpoint authorization (`activity`,
`BotServiceRbac`) and the native image/protocol. SDK startup alone does not
authenticate an internet-exposed local route.

### Generated ordinary Teams package is NOT the Autopilot path

Agents provider 1.2.0 also generated an Azure Bot, `TEAMS_APP_SETUP.md` and
`appPackage.zip`. The package has ordinary bot scopes including personal,
team and groupChat, no chat RSC declaration and no agentic user template.
The generated guide's personal-sideload instructions do **not** satisfy this
pilot's approval, hiring, identity or dedicated-chat requirements.
These generated files are ignored; do not publish/install the package or use
it as a fallback. Continue only through the Autopilot blueprint API below.

### Submit the Autopilot blueprint, then wait for humans

Review the actual create response/Entra inventory for this agent's **blueprint
client ID** (not blueprint object ID, default-instance identity or project MI).
Fill `deployment/publish.template.json` into ignored
`deployment/publish.local.json`, including approved publisher/privacy/terms URLs
and that actual blueprint-client-id slot.

```sh
# Still extensions/hlidac; PROJECT_ENDPOINT is the verified miq-demo endpoint.
# Parent-only approved submission; no manual token extraction/echo.
az rest --method post --resource https://ai.azure.com \
  --url "$PROJECT_ENDPOINT/agents/karel-hlidac-dodavek/microsoft365/publish?api-version=2025-11-15-preview" \
  --headers Content-Type=application/json --body @deployment/publish.local.json
```

Retain `publishAsAutopilot=true`, `publishScope=Tenant`,
`useAgenticUserTemplate=true`, `canRespondWithoutMention=true`,
`digitalWorkerTemplate`/`activityProtocol` and the proper blueprint ID.
Submission only requests review; it grants no admin consent. A repeated publish
version is not idempotent: check its actual status before retrying an uncertain
submission. Do not publish an ordinary bot or use `publishAsAutopilot=false`.

**Admin gates — NOT DONE:** admin approval, policy review, consent, registry
availability, and activation restricted to **Specific users: Jana only**.
`publishScope=Tenant` is the blueprint publication scope, **not all-user hiring**.
No purchase, terms acceptance, tenant policy expansion or admin grant is scripted.

Jana then **manually hires** one named instance with **Jana as accountable
manager**. Verify its distinct Entra agent identity AND agent user account,
instance display name and manager in profile/registry. A default hosted-agent
identity is not proof of a hired Autopilot.

The chat owner installs/consents **only in the human-created dedicated group
chat**. Review the generated Autopilot app/template, adding the
`deployment/teams-rsc.fragment.json` **fragment** only where supported/required.
It is not a standalone bot app manifest. `ChatMessage.Read.Chat` is a
chat-scoped RSC **Application** permission, not a tenant Graph application
read grant. No `Chat.Read.All`, `ChatMessage.Read.All`, channel permission,
Graph connector or delegated human credential. No install in another chat to
test scope. `canRespondWithoutMention` does not replace RSC/policy consent.
If the approved Autopilot path cannot support this scope, **stop: offline only**.

### Runtime grant sequence — hired identity, exact table only

The platform token service + explicit `ManagedIdentityCredential()` select
the **current instance's agent identity** without a client ID. For an Autopilot
this is **not the default hosted identity**. After hiring, obtain and verify
the current hired identity's **principal/object ID**, not a client/blueprint ID.
Keep the pilot disabled until the correct subject and role are confirmed.

```sh
# From repository root, after human hiring/identity verification.
az deployment group what-if --subscription "$SUBSCRIPTION_ID" \
  --resource-group rg-microsoft-iq-demo --name hlidac-runtime-grant \
  --template-file extensions/hlidac/deployment/runtime-grant.bicep \
  --parameters storageAccountName="$DEDICATED_STORE" runtimePrincipalId="$HIRED_RUNTIME_PRINCIPAL_ID"
# Review: ONE Storage Table Data Contributor assignment at .../tables/hlidacclaims.
az deployment group create --subscription "$SUBSCRIPTION_ID" \
  --resource-group rg-microsoft-iq-demo --name hlidac-runtime-grant --mode Incremental \
  --template-file extensions/hlidac/deployment/runtime-grant.bicep \
  --parameters storageAccountName="$DEDICATED_STORE" runtimePrincipalId="$HIRED_RUNTIME_PRINCIPAL_ID"
```

Use the output `tableScope` to read back that exact assignment and subject.
For example, privately set `TABLE_SCOPE` to that output and inspect:

```sh
az role assignment list --subscription "$SUBSCRIPTION_ID" --scope "$TABLE_SCOPE" \
  --include-inherited \
  --query "[?principalId=='$HIRED_RUNTIME_PRINCIPAL_ID'].{role:roleDefinitionName,scope:scope,principal:principalId}" \
  --output json
```

No grant to Jana, project MI, blueprint, whole account/RG/subscription or all
hired instances. No keys/listKeys. Wait for RBAC propagation; 403 means
**blocked**, never fall back to another identity or local state. Keep the
role-assignment ID privately for revocation.

Only after all admin, identity, manager, installation and consent gates pass:
set `HLIDAC_ENABLED true` in this extension environment and deploy **this service
only** again. Verify the hired instance actually routes to the new active
version/configuration. Version registration is not proof that existing hired
sessions adopted it. If that cannot be verified, keep it disabled.

## 3. Human live acceptance — NOT DONE

No scripted signal, message, install, hiring, call or automatic v4 handoff.
The integration owner records the following evidence with UTC time, reviewed
commit/image digest/agent version and redacted private references:

1. Admin approval/Frontier/seat gate; restricted hiring scope and policy;
   actual instance identity **and account**, named manager verified in registry
   or profile. Keep real IDs/UPNs/chat URL in private evidence, not this repo.
2. Verified dedicated chat consent/RSC and exact configured chat/tenant;
   successful runtime identity Table authorization at that table only.
3. **Lukáš manually sends**, without `@mention`:

   ```json
   {"incident_id":"UD-001","supplier":"Northwind","part":"K-200","delay_days":21}
   ```

   Human screenshot/observation must show **one Czech alert in the same chat**,
   authored by the **named hired instance**, not the operator/bot/user.
   Check its manager. Record transport observation separately from Table `sent`.
4. Human sends ordinary text, incomplete signal and a repost; no new visible
   alert/error/welcome/typing action. Redelivery across sessions/restart retains
   the same shared key. Do not clear the claim. Separately record real shared
   Azure claim/restart evidence before calling it live concurrency acceptance.
5. Out-of-scope negatives use the offline exact-chat/tenant tests and approved
   installation/permission inventory. **Do not grant/install elsewhere or read
   another chat** just to collect a screenshot.
6. **Jana manually opens unchanged Karel v4 under her own identity** and uses
   the existing question. No message/context transfer, model/IQ tool call or
   action by the watcher. Verify the original scenario works with the watcher
   disabled too, through its original path and data.

If anything is missing (including actor fields, authenticated native routing,
RSC, hiring, correct runtime identity, shared state or Teams delivery), record
the concrete blocker and present **offline rehearsal only**. Never fabricate
success or close #24/#21 on these code tests.

## Independent disable, retirement and removal

1. To prevent fresh claims immediately, revoke **only** the recorded extension
   table role assignment (`az role assignment delete --ids "$HLIDAC_ROLE_ASSIGNMENT_ID"`).
   A handler that already claimed may still send once; this is not recall.
2. Set `HLIDAC_ENABLED false` in `hlidac-pilot` and deploy only
   `karel-hlidac-dodavek`; verify the version/sessions. Do not depend on a new
   config version reaching old sessions as an emergency stop.
3. Human/admin disables/retires the hired instance in Agent 365, removes its
   dedicated-chat installation/RSC and disables its agent account/identity
   per tenant governance. Verify the retired identity no longer has the table
   grant. Azure deletion alone does **not** retire Microsoft 365 hired identities.
4. After stopping/retiring, parent can delete only this hosted agent and its
   active sessions (explicit name, reviewed selected project/environment):

   ```sh
   cd extensions/hlidac
   AZURE_DEV_USER_AGENT=microsoft_foundry_skill azd ai agent delete karel-hlidac-dodavek \
     --environment hlidac-pilot --force --no-prompt
   ```

   Confirm updated CLI help before removal. Preserve the shared Foundry
   account/project, ACR, RG, old storage, connections and v0–v4 identities.
   **Never `azd down` or delete the shared resource group.**
5. After approved metadata retention/retirement verification, parent may remove
   **only the new dedicated storage account** and the ACR **repository**
   `karel-hlidac-dodavek` (not the registry). Keep claims until then; deleting
   them while any instance can run reopens the duplicate risk. Remove this
   extension's private local environment only after needed rollback/evidence is
   retained. No original seed/reset or standard deployment is involved.

   ```sh
   # Destructive: only after retirement and approved evidence retention.
   az storage account delete --subscription "$SUBSCRIPTION_ID" \
     --resource-group rg-microsoft-iq-demo --name "$DEDICATED_STORE" --yes
   az acr repository delete --subscription "$SUBSCRIPTION_ID" \
     --name crmiqwpztnyltbku34 --repository karel-hlidac-dodavek --yes
   ```

## Verified references

- [Pinned actual SDK echo source](https://raw.githubusercontent.com/Azure/azure-sdk-for-python/azure-ai-agentserver-activity_1.0.0/sdk/agentserver/azure-ai-agentserver-activity/samples/01-echo/main.py)
  — handler/host contract only, not its welcome/error behavior.
- [Native Activity](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/native-activity-adapter)
  · [runtime contract](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/hosted-agent-contract)
  · [unified azure.yaml](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/azure-yaml-reference)
- [Autopilot publication/governance](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/agent-365)
  · [Frontier](https://learn.microsoft.com/en-us/microsoft-agent-365/frontier)
  · [chat-only RSC](https://learn.microsoft.com/en-us/microsoftteams/platform/agents-in-teams/enable-receive-all-chat-messages)
- [Current-instance token selection](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/hosted-agent-token-service)
  · [identity](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/agent-identity)
  · [permissions/ACR modes](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/hosted-agent-permissions)

The Foundry sample URLs referenced by quickstarts were 404 at research time.
No successful sample init is claimed. Release Check is an offline precedent,
not deployed/hired Teams evidence. Frontier offer wording differs between
enrollment and quickstart pages; the admin must establish actual eligibility.
