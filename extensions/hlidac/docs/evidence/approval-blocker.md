# #24 - observed Microsoft 365 approval blocker

Observed 2026-11-25, after successful
[Autopilot submission](autopilot-submission.md).

**Blocked, not live accepted.** The owner found the request in Microsoft 365
Admin Center and reported it was not approved. No completed policy template,
administrator approval, hiring or Teams installation is evidenced.

## Evidence, not an inferred internal cause

1. Owner screenshot of **Apply template**: the selected default template
   reports "Create a custom template and select an Agent 365 License" and
   "0 of 0 licenses available".
2. Owner then started a new custom template. Its **Licenses** step displays
   **Agent 365 checked, 23 of 25 licenses available**, yet also:
   "Policy templates require at least one Agent 365 License".
   **Next is disabled.** Location is United States; other offered SKUs were
   also checked in the screenshot. None of these selections proves a saved
   template or an assigned licence.
3. Read-only Graph inventory in the approved target confirms `AGENT_365`,
   capability `Enabled`, 25 enabled units and 2 consumed units. All its service
   plans, including `AGENT_365`, report `provisioningStatus=Success`.
   Identifiers and original screenshots remain private.
4. One normal UI diagnostic was suggested: toggle Agent 365 off/on, test
   selection of that licence alone without saving additional assignments.
   Owner reported **the same error and Next still disabled**.
5. During the subsequently authorized template-creation attempt, the coding
   agent inspected the owner's selected Edge admin window at
   `https://admin.cloud.microsoft/#/agents/settings/templates`.
   The **Licenses** step had only Agent 365 selected, with the same error.
   The **Details** step confirmed **Agents with their own identity** selected.
   The agent prepared the unsaved name `Karel-hlidac-pilot` and a description
   restricting intended use to the isolated pilot; it did not save a template.
6. At the owner's request, the internal Browser was opened at the same admin
   Templates URL. The owner confirmed manual administrator login. Computer
   Use inspection of that application was rejected by its built-in safety
   policy, so the coding agent did not inspect or automate that internal page.
   The owner then manually prepared a new own-identity template with only
   Agent 365 selected, without saving or changing location/protections, and
   reported **the same licence error and Next still disabled**. This last
   result is owner-reported, not an independently captured browser observation.

These observations establish a contradiction between the displayed/licensed
capacity and the approval-template validation. They do **not** establish
whether the internal cause is in browser state, SKU recognition, entitlement
validation or another service component. No verified official workaround for
this exact symptom was found. Do not label it as a confirmed Microsoft defect
or a shortage of purchasable licences.

## Supported-route check

The official Agent 365 policy-template documentation describes creation in
the Microsoft 365 admin center. A bounded official-documentation search did
not locate a documented Graph/REST equivalent for creating this
licence-and-protection template. The
[Entra Agent ID API overview](https://learn.microsoft.com/en-us/graph/api/resources/agentid-platform-overview?view=graph-rest-1.0)
documents identities, Conditional Access and entitlement management; those
APIs are not evidence of an API for this Microsoft 365 template.

No guessed private endpoint, browser-safety workaround, Conditional Access
policy replacement, custom-attribute role grant or additional purchase was
attempted. Administrator login and role possession do not by themselves
resolve the observed licence validation.

## Boundaries retained

- Native hosted version 1 remains active with `HLIDAC_ENABLED=false`;
  the post-submission read-back confirmed that setting.
- No new purchase, broader role, random usage-location change, forced enabled
  Next button, direct backend validation bypass or ordinary-bot fallback.
- No extra-SKU assignment, administrator consent or saved policy/template
  mutation was performed by the coding agent.
- No hired identity/account/manager, runtime Table grant, live shared-store
  claim, Teams delivery or human v4 acceptance is claimed.
- Original Karel v0-v4, deployment, identities, tools, model and reset remain
  independent and unchanged. The implemented offline rehearsal remains usable.

## Resume condition and support evidence

An authorized tenant administrator must resolve the template/licence gate
through the supported Microsoft 365 flow, with Microsoft support if needed.
The relevant case evidence is the two UI states above, the SKU/plan status,
the separate-browser owner report, time and the submitted title/app identifiers
retained privately. Do not attach tokens, cookies, authorization headers,
full HAR files or message history. No support case or external data upload
has been initiated here.

Resume only after a supported template recognizes the applicable licence and
actual blueprint approval restricts hiring to Jana. Then complete the
remaining [human/runtime gates](../hosted-pilot.md). **#24 and #21 stay open;
the functional demonstration is still labelled offline rehearsal.**

References:
[Agent 365 policy templates](https://learn.microsoft.com/en-us/microsoft-agent-365/admin/policy-template)
and [Foundry Autopilot prerequisites](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/agent-365).
