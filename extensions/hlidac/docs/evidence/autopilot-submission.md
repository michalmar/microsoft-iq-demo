# #24 - Autopilot submission, not approval

Observed 2026-11-25 after the
[disabled native deployment](deployment-pilot.md).

Exactly one request was made to the documented project endpoint:

```text
POST /agents/karel-hlidac-dodavek/microsoft365/publish
api-version=2025-11-15-preview
```

The Azure CLI command succeeded and returned both `titleId` and `teamsAppId`.
Actual values and the complete response are retained privately. This confirms
the submission response, **not** the administrator's request status, approval,
registry availability, hiring, identity/account creation or live delivery.
No blind retry, version republish or ordinary-bot package installation occurred.

## Request boundaries

- `publishAsAutopilot=true`, `publishScope=Tenant`,
  `useAgenticUserTemplate=true`, `canRespondWithoutMention=true`.
- `digitalWorkerTemplate`, `activityProtocol`, schema `0.1.0-preview`;
  the blueprint **client ID** was checked against the actual creation response.
- Agent `karel-hlidac-dodavek`, application version `1.0.0`.
- Publisher `MMA`. After being told that the Microsoft home page is not
  relevant MMA/app policy documentation, the owner explicitly requested
  `https://microsoft.com` for website/privacy/terms as demo placeholders in
  a tenant containing only synthetic demo users.
- Those URLs are **not verified MMA privacy policies or terms**, and do not
  establish any publisher affiliation with Microsoft. Successful submission
  is not a legal/compliance validation or production publication readiness.
  Replace them with applicable approved documents before any real-user use.

The payload is an ignored operator-local file; no personal identifiers or
credentials were committed. No model, tool, broad chat permission, admin
consent, licence purchase, hiring, installation or Teams message was added.
The hosted version remains `HLIDAC_ENABLED=false`.

## Next human gate

The owner subsequently found the request but could not finish approval:
the custom-template licence step rejects an already selected Agent 365
licence with available capacity. See the
[observed blocker and bounded checks](approval-blocker.md).

An authorized administrator must inspect the new request in Microsoft 365
Admin Center, verify Frontier/terms/eligible licence and permissions/policy,
and restrict activation/hiring to **Jana only**. Reject any unexpected
tenant-wide chat-read permission rather than granting it.

Then Jana manually hires a named instance with her as manager, followed by
verified own identity/account, dedicated-chat consent/RSC, current hired
identity's exact-table grant and approved activation. Only the prescribed
human Teams/v4 observations can satisfy live acceptance.

**#24 and #21 remain open. Functional presentation is still offline rehearsal.**
