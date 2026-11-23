# Contoso Moravia ERP & Asistent Karel (`v0`–`v4`) — Demo Web Application

Samostatná webová aplikace pro živou prezentaci scénáře **Contoso Moravia a.s. (závod Zlín)** nahrazující Microsoft Foundry Playground pohledem koncového byznysového uživatele (např. provozní ředitelka **Jana Králová**).

## Co aplikace obsahuje

1. **Podnikový portál provozu, skladů a nákupu (ukázková ERP data)**:
   - **Přehled provozu**: aktivní mimořádná událost `UD-001` (Northwind Components · +21 dní u `K-200`), 5denní zásoba (3 000 ks při 600 ks/den), čistý výpadek 9 600 ks a 6 ohrožených zakázek v hodnotě 21,62 mil. Kč.
   - **Sklady a zásoby**: lokace Zlín (`ZLN-A1`, `ZLN-B2`, `ZLN-C1`) a kusovníková vazba `CM-100 <- K-200`.
   - **Nákup a dodavatelé**: základní ERP přehled dodavatelů (`Northwind`, `Tailwind`, `Litware`).
   - **Zákaznické zakázky**: otevřené zakázky `Fabrikam Auto` (`#4711` až `#4723`).
   - *Ochrana příběhu na pódiu*: portál záměrně neobsahuje žádná zjištění z Microsoft 365 (`Work IQ`) ani smluvní klauzule z `Foundry IQ` a **nikdy nevkládá data z obrazovky do promptu agenta**.

2. **Interaktivní panel asistenta Karel (`v0`–`v4`) ve stylu Microsoft Teams**:
   - **Výchozí světlý podnikový motiv (modrá / břidlicová paleta)**: aplikace se vždy otevírá ve světlém motivu nezávisle na nastavení OS (`prefers-color-scheme`), přičemž uživatel si může ručně přepnout tmavý režim (volba se ukládá do `localStorage`).
   - Přepínač variant `v0` až `v4` napojený na existující agenty `karel-v0` až `karel-v4` v Microsoft Foundry (`gpt-6.1-sol`), s čistou prázdnou historií při otevření nové konverzace u všech variant.
   - **Striktní izolace konverzací**: přepnutí varianty `v0`–`v4` přepne na samostatné serverové vlákno konverzace (žádné přetékání kontextu mezi verzemi ani mezi uživateli).
   - **Asynchronní běh na pozadí s živým přehledem kroků**: dotazy běží přes Foundry Responses API s `background: true, stream: true` (a automatickým fallbackem na `GET /responses/{id}` při přerušení SSE spojení). UI průběžně zobrazuje sanitizované obchodní kroky a ikony pouze podle skutečně probíhajících událostí nástrojů (`Fabric IQ`, `Foundry IQ`, `Web IQ`, `Work IQ`), bez simulovaného postupu a bez úniku argumentů či tokenů.
   - **Režim pouze pro čtení**: jakýkoliv požadavek `mcp_approval_request` (např. `Work IQ` `do_action`) server automaticky zamítne (`approve: false`).

## Architektura identit (Managed Identity + delegovaný `UserEntraToken`)

Aplikace nepoužívá **žádné uložené API klíče ani client secrety**:

| Spojení | Mechanismus | Účel |
|---|---|---|
| **ACA → ACR** | User-Assigned Managed Identity (`AcrPull`) | Stažení kontejnerového obrazu bez admin účtu ACR |
| **ACA → Microsoft Foundry (metadata)** | User-Assigned Managed Identity (`Azure AI User`) | Čtení registrovaných verzí agentů `karel-v0`..`karel-v4` (`/api/agents`) |
| **Prohlížeč → ACA → Entra ID** | OAuth 2.0 Authorization Code + PKCE + **Managed Identity Federated Credential** (`api://AzureADTokenExchange`) | Přihlášení Jany Králové v demo tenantu a získání delegovaného tokenu `https://ai.azure.com/user_impersonation` bez client secretu |
| **ACA → Foundry Responses (`v0`–`v4`)** | Delegovaný `Bearer` token přihlášeného uživatele | Foundry předá identitu Jany přes `UserEntraToken` do `Work IQ` (schránka/Teams/kalendář Jany) i `Fabric IQ` |

## Nasazené prostředí v Azure (`rg-microsoft-iq-demo`, `swedencentral`)

- **Veřejná HTTPS adresa aplikace**: `https://ca-miq-webapp-wpztnyltbku34.redsea-b127abe6.swedencentral.azurecontainerapps.io`
- **Container App**: `ca-miq-webapp-wpztnyltbku34` (prostředí `cae-miq-wpztnyltbku34`, Consumption `0.5 vCPU / 1 GiB`)
- **Container Registry**: `crmiqwpztnyltbku34.azurecr.io` (`Basic`, stahování obrazu přes `AcrPull` bez admin klíčů)
- **User-Assigned Managed Identity**: `id-miq-webapp-wpztnyltbku34` (`clientId`: `2558b90c-28b0-4815-b14a-fd42e1bea104`)
- **Entra App Registration (single-tenant)**: `miq-demo-webapp` (`appId`: `dcfbb26f-3639-4917-8c84-e81c78ee8065`, Federated Identity Credential `aca-uami-token-exchange` pro `api://AzureADTokenExchange`)

### Provozní předpoklady před živým vystoupením

1. **První interaktivní přihlášení Jany Králové v prohlížeči** (`jana.kralova@MngEnvMCAP372348.onmicrosoft.com`):
   - Delegované oprávnění `https://ai.azure.com/user_impersonation` (`Azure Machine Learning Services`) má typ `User` (nevyžaduje globální admin consent). Při úplně prvním přihlášení v prohlížeči Jana jednorázově potvrdí standardní dialog souhlasu Microsoft Entra ID.
2. **Kapacita Microsoft Fabric (`fabmiqwpztnyltbku34`)**:
   - Varianta `v0` běží čistě nad modelem `gpt-6.1-sol` bez nástrojů a funguje i při pozastavené kapacitě Fabric.
   - Varianty `v1` až `v4` mají připojený MCP nástroj `fabric_iq`; před živou ukázkou variant `v1`–`v4` ověřte, že kapacita `fabmiqwpztnyltbku34` je ve stavu `Active` (viz `docs/demo-runbook.md`).

## Lokální spuštění pro vývoj

Pro lokální spuštění na `http://127.0.0.1:8000` (s lokálním fallbackem Managed Identity přes `az` CLI a OIDC přihlášením proti zaregistrované aplikaci v demo tenantu — skript `deploy.sh` automaticky registruje i `http://localhost:8000/auth/callback`):

```bash
AZURE_AI_PROJECT_ENDPOINT="https://ais-miq-wpztnyltbku34.services.ai.azure.com/api/projects/miq-demo" \
ENTRA_TENANT_ID="a7b1484c-f66a-496a-b1cf-35631a50396c" \
ENTRA_CLIENT_ID="dcfbb26f-3639-4917-8c84-e81c78ee8065" \
AZURE_CONFIG_DIR="$HOME/.azure-365" \
MIQ_LOCAL_DEV_CLI_MI="true" \
MIQ_COOKIE_SECURE="false" \
PYTHONPATH=src python3 -m miq_demo.webapp.server
```

Aplikace následně běží na `http://127.0.0.1:8000` (port lze změnit přes `PORT`).

## Nasazení / aktualizace v Azure Container Apps

Infrastruktura webové aplikace je izolovaná v `infra/webapp/main.bicep` a nemění žádné existující zdroje Foundry, Fabric ani AI Search:

```bash
AZURE_CONFIG_DIR="$HOME/.azure-365" bash infra/webapp/deploy.sh
```

Skript provede:
1. Nasazení základny (`id-miq-webapp-*`, `crmiq*`, `cae-miq-*`, RBAC `AcrPull` + `Azure AI User`).
2. Sestavení obrazu v cloudu přes `az acr build`.
3. Konfiguraci single-tenant Entra App Registration `miq-demo-webapp` s Federated Identity Credential navázanou na Managed Identity.
4. Nasazení kontejnerové aplikace `ca-miq-webapp-*` a výpis HTTPS URL.
