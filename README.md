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
