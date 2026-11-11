# Demo identities, apps and consent (#4)

`python3 -m miq_demo.identities` (stage "M365 users") is idempotent: every object is looked up first and only
missing pieces are created; a re-run performs no writes. Before any write it verifies the az account (demo
tenant + subscription, demo-domain user) and that the Graph token belongs to the demo tenant.

## Users

| UPN (`@MngEnvMCAP372348.onmicrosoft.com`) | Name | Licenses |
|---|---|---|
| `jana.kralova` | Jana Králová | E5 (no Teams), Teams Enterprise, Microsoft 365 Copilot |
| `lukas.novak` | Lukáš Novák | E5 (no Teams), Teams Enterprise |
| `martina.horakova` | Martina Horáková | E5 (no Teams), Teams Enterprise |
| `pavel.dvorak` | Pavel Dvořák | E5 (no Teams), Teams Enterprise |

Member users, `usageLocation` CZ, no forced password change. Passwords go only to the gitignored
`.env.users` (mode 600; the script refuses to write a file git would track). If a password is missing locally
for an existing user, the user's password is reset and stored. Provisioning is complete when the Exchange
and `TEAMS1` service plans report `Success` and the mailbox answers Graph `mailboxSettings` with the seeder
app token.

## App registrations (admin consent granted by the script)

| App | Microsoft Graph permissions |
|---|---|
| `miq-demo-seeder` | Application: User.ReadWrite.All, Mail.ReadWrite, Calendars.ReadWrite, MailboxSettings.ReadWrite, Sites.ReadWrite.All, Group.ReadWrite.All. Delegated (public client, tenant-wide grant): Chat.ReadWrite, ChatMessage.Send |
| `miq-demo-kb-reader` | Application: Sites.Read.All, Files.Read.All |

One client secret (display name `miq-demo`) per app, stored only in the gitignored `.env.apps`
(`MIQ_SEEDER_CLIENT_SECRET`, `MIQ_KB_READER_CLIENT_SECRET` plus their key IDs). A lost local secret is
rotated and the old credential removed, so credentials never accumulate.

## Tenant-wide consent for Jana's Foundry tools

The Foundry audience `https://ai.azure.com` belongs to the first-party app *Azure Machine Learning Services*
(`18a66f5f-dbdf-4c17-9dd7-1634712a9cbe`). The script provisions the resource service principals and grants
that client an `AllPrincipals` delegated grant:

| Audience | Resource app | Scopes |
|---|---|---|
| Work IQ | `fdcc1f02-fc51-4226-8753-f668596af7f7` | WorkIQAgent.Ask |
| Fabric / Power BI | `00000009-0000-0000-c000-000000000000` | DataAgent.Execute.All, DataAgent.Read.All |

The outcome is printed and recorded in the azd env (`MIQ_TENANT_CONSENT_WORKIQ`, `MIQ_TENANT_CONSENT_FABRIC`:
`granted`/`failed`). If an attempt fails, the script says **M2 is needed**: sign in as Jana and accept the
consent prompt on first use. Even when granted, M2 (Jana's first sign-in) remains a manual step, and the
UserEntraToken spike confirms whether any prompt still appears. Updated spike results (#5, 2026-11-11):
Jana completed MFA and an isolated device-code sign-in; Work IQ Responses returned her profile and calendar
without a consent prompt, confirming her billing coverage. M2 is satisfied for that path only; Playground
and Fabric remain unverified. The tenant CA policy still blocks password-only sign-in (AADSTS50079).
See [spike-workiq-passthrough.md](spike-workiq-passthrough.md).

## Jana's roles

- Azure AI User (shown as "Foundry User") on the Foundry project (`…/accounts/<account>/projects/<project>`)
- Reader on `rg-microsoft-iq-demo`
- Fabric capacity admin (added live; `infra/main.parameters.json` also passes `MIQ_JANA_UPN` so `azd up` keeps it)

## Shared, non-secret outputs (azd env)

`MIQ_JANA_UPN`, `MIQ_LUKAS_UPN`, `MIQ_MARTINA_UPN`, `MIQ_PAVEL_UPN`, `MIQ_JANA_OBJECT_ID`,
`MIQ_SEEDER_APP_ID`, `MIQ_KB_READER_APP_ID`, `MIQ_TENANT_CONSENT_WORKIQ`, `MIQ_TENANT_CONSENT_FABRIC`.
