# #13: gpt-5.5 chat capacity 200 → 500 (user-approved)

The user approved raising the existing `gpt-5.5` deployment on `ais-miq-wpztnyltbku34` (rg-microsoft-iq-demo,
swedencentral) from capacity 200 to 500 (500k TPM). Nothing else was changed.

- **Changed at:** 2026-11-11T20:56:37Z, via ARM GET then PUT with the same `sku.name`, `model`,
  `raiPolicyName` and `versionUpgradeOption`, and only `sku.capacity` changed.
- **Before:** [gpt-5.5-before.json](gpt-5.5-before.json), capacity 200.
- **After:** [deployments-after.json](deployments-after.json):
  - gpt-5.5 is GlobalStandard 500, version 2026-04-24, Microsoft.DefaultV2, OnceNewDefaultVersionAvailable,
    Succeeded;
  - `rateLimits` are 500 000 tokens and 500 requests per 60 s;
  - gpt-5.4-mini, gpt-4.1 and text-embedding-3-large are unchanged at 50.
- **Quota after the change:** saved in [quota-after.json](quota-after.json), a read-only ARM \`usages\` GET
  captured after the change: \`OpenAI.GlobalStandard.gpt-5.5\` is 500 / 1000 in swedencentral.
- **Quota before the change (200 / 1000):** read on screen only; no snapshot was saved, so it is not
  independently verifiable.
- **IaC:** `infra/main.bicep` sets `chatModelCapacity` to 500 for the chat deployment only; `modelCapacity`
  stays at 50.
- **Unchanged:** Fabric F8, the shared knowledge base, network, permissions and agents.

The earlier context estimates remain hypotheses. This change does not show what the failed run actually used.
