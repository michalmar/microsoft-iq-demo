# #24 - disabled native deployment evidence

Observed 2026-11-25 after the ticket implementer's
[code/preparation snapshot](ticket-24.md). This is the integration owner's
subsequent deployment evidence; it does not replace the earlier TDD record.

**Native hosted version deployed, sending disabled. NOT an approved/hired
Autopilot or live Teams acceptance. #24 and #21 remain open.**

## Observed additions

| Boundary | Actual observation |
| --- | --- |
| Independent image | ACR build `dt4`, `Succeeded`, Linux amd64; repository `karel-hlidac-dodavek`, source revision `12ee13da7db6365db51f2106eab332b5f87739c2` |
| Immutable image | `sha256:db8bc44419ac77ab811cef55196e91ab4db301a4e6401f364439a2d0b7622e3c` |
| Dedicated store | Deployment `hlidac-shared-store` succeeded: new `sthlidac93ed0117`, table service and `hlidacclaims` only. Read-back: shared keys false, public blobs false, HTTPS only, TLS 1.2 |
| Registry repair | Separate user approval; what-if showed exactly two Creates. Deployment/read-back confirmed `hlidac-registry`, ContainerRegistry/ManagedIdentity, and AcrPull for the existing project MI at the selected registry only |
| Isolated toolchain | Session-private azd config with Agents 1.2.0 / Projects 1.1.1; existing operator Azure CLI auth reused, no shared-profile upgrade or credential copy |
| Native deployment | Extension-only `azd deploy karel-hlidac-dodavek --environment hlidac-pilot --no-prompt` succeeded; subsequent `azd ai agent show`: version `1`, status `active`, kind `hosted` |
| Read-back configuration | Exact digest above, Activity `2.0.0`, CPU `0.25`, memory `0.5Gi`, `HLIDAC_ENABLED=false` |
| Public endpoint | `azd ai agent endpoint show`: Activity only, `BotServiceRbac`, latest-version routing at 100 percent. This is endpoint configuration evidence, not an authenticated turn or hired-session routing observation |
| Identity creation | Actual response contains a blueprint client/principal pair and a separate default instance identity. Private IDs retained; neither the project MI nor default instance is evidence of a human-hired Autopilot identity/account |
| Autopilot submission | Subsequent single publish request succeeded and returned title/app IDs. [Submission evidence](autopilot-submission.md); not administrator approval or a hired instance |
| Regression suite | `PYTHONPATH=src:. <isolated-venv>/bin/python -m pytest -q`: **631 passed, 250 subtests passed** |

No root `azd provision/up`, original storage change, model/tool deployment,
human token, tenant policy change, licence purchase, Table data-plane grant,
Teams install or message was performed. Azure Bot infrastructure generated
by the native Activity provider is an addition, not an accepted ordinary-bot
replacement.

## Failures and corrections retained honestly

1. ACR build `dt3` failed before producing an image. The CLI resolved
   `--file Dockerfile` against the repository root despite the extension-only
   context, so its COPY of `pyproject.toml` failed. No original image was
   updated. The runbook now names `extensions/hlidac/Dockerfile` explicitly;
   `dt4` built that independent context successfully.
2. Initial azd deployment failed the existing-project dependency check:
   `FOUNDRY_PROJECT_ENDPOINT is not set`. Read-only agent inventory still
   contained only v0-v4 and no watcher. The isolated environment now sets
   both endpoint aliases to the same approved project; `azd ai project show`
   verified it before the successful deployment. The generic provisioning
   suggestion was not followed.
3. Running pytest without the repository's `src` import path failed collection.
   The complete invocation with `PYTHONPATH=src:.` then passed as recorded above.

## Generated package warning and remaining gates

The provider generated an ordinary Teams `appPackage.zip`: bot scopes include
personal/team/groupChat/copilot, with no RSC declaration or agentic user
template. Its generated personal-sideload guide is **not** the required
Autopilot flow. The package/marker/guide are ignored and were not installed,
published or delivered.

Still required, in order:

- Resolve the observed [policy-template licence validation blocker](approval-blocker.md).
- Administrator's Frontier/terms/eligible-seat and policy verification,
  blueprint approval and hiring restricted to Jana.
- Jana's manual hiring: own agent identity **and account**, named manager;
  human dedicated-chat installation/consent and required chat-only RSC.
- Verified current hired principal's exact-table grant, actual sandbox
  identity/authorization/shared-state evidence, and approved enabling/routing.
- Lukasz's manual no-mention signal, one visible Czech alert, negative/repost
  evidence, and Jana's manual use of unchanged v4.

No Activity invocation, live Table claim, hired session, container-start
observation, real Azure concurrency/restart test or Teams transport evidence
exists here. `active` is service registration/activation evidence, not proof
of those outcomes. Present the functional demonstration as an
**offline rehearsal** until the live gates and human evidence are recorded.

Deployment, approval, activation and independent teardown instructions:
[hosted-pilot.md](../hosted-pilot.md).
Final independent two-axis source review: [integration-review.md](integration-review.md).
