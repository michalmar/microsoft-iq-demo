# microsoft-iq-demo

## Infrastructure, Karel v0 and smoke test (ticket #3)

All Azure commands use the demo tenant only:

```sh
export AZURE_CONFIG_DIR=$HOME/.azure-365 AZD_CONFIG_DIR=$HOME/.azd-365 PYTHONPATH=src
azd config set auth.useAzCliAuth true
azd env new miq-demo --subscription 7bc68c68-f434-49ad-ab3e-b883ec39da86 --location swedencentral
azd up                                   # preflight guard, then idempotent Bicep deployment to rg-microsoft-iq-demo
```

Config lives in the azd env (`.azure/`, gitignored) or a gitignored `.env`. `MIQ_CHAT_MODEL` (`gpt-5.5` default, `gpt-5.4-mini` fallback) selects the chat model.

```sh
python3 -m miq_demo.capacity status|suspend|resume|scale F2|F4|F8   # Fabric capacity
python3 -m miq_demo.agents                                          # create/update karel-v0 (idempotent)
python3 -m miq_demo.smoke --versions v0 [--azure-config-dir DIR --as-user UPN]
python3 -m unittest discover -s tests
```

## Demo identities and consent (ticket #4)

Run as Global Admin from the repo root holding the azd env (idempotent; safe to re-run):

```sh
python3 -m miq_demo.identities [--skip-wait] [--timeout 3600]
```

It creates/repairs the four personas and their licenses, the `miq-demo-seeder` and `miq-demo-kb-reader`
app registrations with admin consent, attempts tenant-wide consent for Work IQ and Fabric, assigns Jana's
roles, then polls until every mailbox and Teams account is provisioned. Details: [docs/identities.md](docs/identities.md).

## UserEntraToken passthrough spike (ticket #5)

```sh
python3 -m miq_demo.spike_workiq [--azure-config-dir DIR --as-user UPN] [--save FILE]
```

Creates throwaway `spike5-*` resources, calls Work IQ as the given user, diagnoses the outcome, and always cleans up.
Findings and human gates: [docs/spike-workiq-passthrough.md](docs/spike-workiq-passthrough.md).
