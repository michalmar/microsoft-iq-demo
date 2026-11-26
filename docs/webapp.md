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
   - **Potvrzení konceptu v Teams pouze ve v4**: dokončená strukturovaná odpověď má tři koncepty s ikonami kanálů. E-mail a pozvánka jsou zakázané makety bez obsluhy kliknutí. Teams otevře neměnný náhled ověřeného odesílatele, příjemce a úplného textu. Samostatné potvrzení uživatele může odeslat právě tuto zprávu; agent, historie a návrat z přihlášení nikdy nic neodesílají.

## Architektura identit (Managed Identity + delegovaný `UserEntraToken`)

Aplikace nepoužívá **žádné uložené API klíče ani client secrety**:

| Spojení | Mechanismus | Účel |
|---|---|---|
| **ACA → ACR** | User-Assigned Managed Identity (`AcrPull`) | Stažení kontejnerového obrazu bez admin účtu ACR |
| **ACA → Microsoft Foundry (metadata)** | User-Assigned Managed Identity (`Azure AI User`) | Čtení registrovaných verzí agentů `karel-v0`..`karel-v4` (`/api/agents`) |
| **Prohlížeč → ACA → Entra ID** | OAuth 2.0 Authorization Code + PKCE + **Managed Identity Federated Credential** (`api://AzureADTokenExchange`) | Přihlášení Jany Králové v demo tenantu a získání delegovaného tokenu `https://ai.azure.com/user_impersonation` bez client secretu |
| **ACA → Foundry Responses (`v0`–`v4`)** | Delegovaný `Bearer` token přihlášeného uživatele | Foundry předá identitu Jany přes `UserEntraToken` do `Work IQ` (schránka/Teams/kalendář Jany) i `Fabric IQ` |
| **ACA → Graph, pouze potvrzený koncept v4** | **Samostatný** delegovaný token `ChatMessage.Send`, Authorization Code + PKCE + stejná Managed Identity Federated Credential | Jediný zápis `POST /v1.0/chats/{pevné-chat-id}/messages`; token zůstává v paměti serveru a nikdy se nepředává Foundry ani Work IQ |

## Příprava potvrzovaného odesílání Teams (#29)

**Výchozí stav je vypnuto.** Následující kroky jsou provozní postup pro správce,
nikoli automatická součást implementace či nasazení. Vyžadují samostatné svolení
pro práci v živém tenantu. Lokální HTTP testy používají simulovaný Graph a žádné
skutečné zprávy neodesílají.

1. V demo tenantu ověřte skutečné object ID, UPN a zobrazované jméno Jany Králové
   a Pavla. Předem ověřte **existující osobní chat 1:1**, jeho tenant, přesná dvě
   členství a oprávnění Jany do něj psát. ID zaznamenejte z důvěryhodného
   administrátorského podkladu; aplikace nemá právo chaty vyhledávat ani zakládat.
   **Skupinový chat předchozího Teams watcheru #21/#24 není tento cíl.**
   Ověření členství je odpovědnost správce: s pouhým `ChatMessage.Send` je
   aplikace za běhu znovu nezjišťuje.
2. V existující registraci **webové aplikace**, ne seederu ani Foundry,
   přidejte Microsoft Graph → **Delegated permissions → `ChatMessage.Send`**.
   Souhlas udělte podle zásad demo tenantu. Nepřidávejte application permission,
   oprávnění k seznamu či tvorbě chatů, poště nebo kalendáři. Zachovejte stávající
   Foundry scope a secretless Federated Identity Credential; nevytvářejte client
   secret. Souhlas udělený seederu, watcheru nebo jiné aplikaci tento krok nenahrazuje.
3. V prostředí serveru nastavte všechny následující hodnoty z ověřeného podkladu.
   Nejsou to volby modelu či prohlížeče. Chybějící hodnota, neověřený chat,
   neshoda účtu nebo tenantu znamená nedostupnou akci, nikoli náhradní cíl.

| Proměnná | Ověřená hodnota |
|---|---|
| `ENTRA_TENANT_ID` | Stejný single-tenant identifikátor jako pro přihlášení aplikace |
| `MIQ_TEAMS_JANA_OID` | Object ID Jany v tomto tenantu |
| `MIQ_TEAMS_JANA_UPN` | Přesný UPN Jany |
| `MIQ_TEAMS_JANA_NAME` | Ověřené zobrazované jméno Jany |
| `MIQ_TEAMS_PAVEL_OID` | Object ID Pavla, jiné než Jana |
| `MIQ_TEAMS_PAVEL_UPN` | Přesný UPN Pavla |
| `MIQ_TEAMS_PAVEL_NAME` | Ověřené zobrazované jméno Pavla |
| `MIQ_TEAMS_CHAT_ID` | Předem ověřené ID existujícího chatu 1:1 Jana–Pavel |
| `MIQ_TEAMS_CHAT_VERIFIED` | `true`, až po ověření uvedeném v kroku 1 |

Při změně účtů nebo cíle nejdříve odesílání vypněte a po novém ověření restartujte
server. Staré koncepty ani přihlašovací relace se nesmí převést na nový cíl.
Existující nasazovací skript tyto hodnoty ani souhlas neprovisionuje; nastavte je
samostatně až po schválení a po každém nasazení zkontrolujte jejich zachování.
Neukládejte delegované access/refresh tokeny do konfigurace.

### Přihlášení a vlastní potvrzení

Běžné přihlášení dál získává jen delegovaný Foundry token. V náhledu Teams může
Jana zvolit **Připojit Teams** (`GET /auth/teams/login`): samostatný OAuth tok
žádá `openid profile email offline_access https://graph.microsoft.com/ChatMessage.Send`.
Nepoužívá společný více-resource scope ani Foundry refresh token. Callback
ověřuje původní relaci, tenant, OIDC nonce/audience/issuer a stejný účet Jany.
Graph token i jeho samostatný refresh token zůstávají pouze na serveru.
Případné obnovení Graph tokenu probíhá až při novém explicitním potvrzení.
**Souhlas, přihlášení ani návrat z callbacku neodesílají koncept.** Po návratu
je třeba znovu otevřít náhled a ručně potvrdit; koncept se nepřenáší přes URL
ani browser storage.

V4 webový běh přidává lokální výstupní kontrakt
`src/miq_demo/webapp/v4_output.cs.md`: zachovává stručnou čtyřdílnou strukturu
#25 a generuje těla pouze jednou, ve strukturovaných `drafts`. Kontrakt je
samostatný vstup `role: user`, stejně jako dosavadní časový kontext; nepřepisuje
instrukce registrovaného agenta zprávou `developer`/`system` ani parametrem
`instructions`. Nemění registrované
agenty, model, Fabric ani v0–v3. Teams příjemce musí výslovně odpovídat
konfiguraci a musí mít přesný doložený úryvek se jménem a UPN ve skutečném
úspěšném výstupu Work IQ daného běhu. Vymyšlená citace, chybějící či neúplná
struktura nebo jiný příjemce neposkytují akci. Odpověď a dostupné koncepty
zůstávají čitelné, včetně citací a označení neodeslaných a neuložených návrhů.
To označení znamená, že **agent nic neuložil v Microsoft 365**; pro potvrzení
aplikace drží kanonický koncept dočasně v paměti serveru.

Úplná strukturovaná těla všech tří konceptů zůstávají kartičkami s kanálovými
tlačítky i tehdy, když je některý údaj `recipient.name/upn/evidence` výslovně
`null`. Neznámé jméno či účet nedostane ID k odeslání. Pro povolenou Janinu
v4 relaci aplikace poskytne už předem ověřené jméno a UPN pevného příjemce;
model nedostává ID chatu, token ani právo vybírat cíl. Koncept musí výslovně
a přesně odpovídat tomuto jménu/UPN a mít úplný text. Toto ověření pochází
z připravené serverové konfigurace, nikoli z vymyšlené citace Work IQ.
`evidence: null` nevyžaduje nové hledání již ověřené adresy; případný
nenulový důkaz Work IQ se nadále kontroluje proti úspěšnému výstupu této odpovědi.
Ostatní kontroly identity, relace, CSRF, konverzace a jednorázového potvrzení
se nemění.
E-mail a pozvánka jsou stále neaktivní makety. Neúplná těla, neplatná
struktura či běžný Markdown se nepřevádějí na odesílatelný koncept odhadem.

Pokud přijatý SSE stream v4 vydá chybovou událost a aplikace již zná ID
vytvořené odpovědi, pokračuje existujícím GET pollingem této odpovědi.
Nevytváří nový modelový běh ani neopakuje POST. Bez ID nebo při skutečném
HTTP odmítnutí se tento recovery nepoužije; skutečně selhaná či neúplná
uložená odpověď zůstává chybou bez odesílací akce. Platí původní celkový
časový limit. Chování v0–v3 se nemění.

Pokud toto GET načtení selže (například HTTP 404), nepřepisuje původní chybovou
událost streamu. UI v4 uvádí původní známý kód chyby, nikoli vymyšlený HTTP 500
nebo sekundární HTTP 404. Běh má pouze sanitizované `diagnostics`: fázi,
známé typy/kódy z uzavřeného slovníku, skutečný HTTP stav případného selhání
načtení a obchodní kroky/stavy zachycené před označením běhu za selhaný.
Stejná metadata se zaznamenají jako `v4_response_diagnostic` s interním ID běhu
a případným validním ID odpovědi pro korelaci. Neznámé identifikátory ani
volný text chyby, prompty, odpovědi, argumenty nástrojů a tokeny se do této
diagnostiky nepředávají. Úspěšně načtená dokončená odpověď se dál použije;
samotná diagnostika nic neopakuje, neobnovuje koncept a nic neodesílá.

### Veřejné HTTP rozhraní a životnost konceptu

Dokončený `GET /api/chat/runs/{run-id}` a historie
`GET /api/chat/conversations?version=v4` obsahují `drafts` s `type`, `title`,
`body` a `label`. Teams může obsahovat `draft_id` a stav; e-mail a pozvánka
nikdy nedostávají ID pro odeslání. `GET /api/teams/drafts/{draft-id}` vrací
ověřeného odesílatele, příjemce, úplné kanonické tělo a aktuální stav, bez zápisu.
Jediné potvrzení je `POST /api/teams/send` s JSON `{"draft_id":"neprůhledné-id"}`
a platným `X-CSRF-Token`. Další pole, včetně textu, cílového chatu, odesílatele,
příjemce či typu kanálu, server odmítá.

Server kontroluje aktuální přihlášení a allowlist Jany, tenant, konkrétní
přihlašovací relaci, aktivní konverzaci a její dokončenou odpověď v4. ID vzniká
jen při dokončení běhu, nikoli z historie či klientského požadavku. Reset,
odhlášení, zánik relace a restart staré ID zneplatní. Přihlášení téhož uživatele
v jiné relaci neopravňuje použít původní ID.

| Stav | Význam a postup |
|---|---|
| `ready` | Náhled lze zrušit bez zápisu nebo jednou explicitně potvrdit |
| `sending` | Potvrzení bylo atomicky přijato; další potvrzení nevytvoří zápis |
| `sent` | Graph vrátil **HTTP 201 a ID vytvořené zprávy**; opakování je odmítnuto |
| `rejected` | Token/oprávnění nebo Graph požadavek jednoznačně odmítly; viditelná chyba, stejné ID už neposílat |
| `unknown` | Timeout, výpadek, serverová chyba nebo nepotvrzené vytvoření; ověřit chat ručně, stejné ID nikdy neopakovat |

Předběžné odmítnutí CSRF/cizího ID nevytvoří zprávu. Jakmile je platné potvrzení
přijato, je jeho ID jednorázové i při následné chybě tokenu. Oprava souhlasu ani
opětovné přihlášení tento koncept automaticky neoživí. Po nejistém výsledku
nejprve ručně ověřte chat; nevytvářejte nový koncept jen jako automatický retry.
Zavření náhledu či reset **neodvolají již zahájený zápis**. Graph volání nepoužívá
retry ani přesměrování a tokeny, argumenty či text zprávy se nelogují.

Paměťový stav vyžaduje jeden proces a jednu aktivní instanci serveru pro demo
(při nasazení nastavte nejvýše jednu repliku). Nepředstavuje durable outbox ani
clusterovou idempotenci. Nová instance nedokáže obnovit koncept z požadavku;
odmítne starou relaci/ID namísto dalšího odeslání.

### Ověření a ruční akceptace

Nové automatizované případy jsou pouze v `tests/test_webapp.py`, přes skutečný
lokální HTTP server a fake Foundry/Entra/Graph: přesný náhled a tělo, žádné zápisy
při generování/historii/přihlášení, CSRF/identita/konfigurace, neúplné a cizí
koncepty, v0–v3, reset/zánik relace, deterministická souběžná potvrzení, odmítnutí
a nejistý výsledek bez opakování. Žádné nové browser/E2E testy, placené modelové
běhy ani živé tenant testy.

Lokální ověření (Azure Identity je stejný SDK jako v produkčním kontejneru,
v testu nahrazený na externí tokenové hranici):

```bash
uv run --with pytest --with azure-identity python -m pytest tests/test_webapp.py -q
uv run --with mypy --with azure-identity python -m mypy --follow-imports=silent --ignore-missing-imports src/miq_demo/webapp tests/test_webapp.py
node --check src/miq_demo/webapp/static/app.js
uv run --with pytest --with azure-identity python -m pytest -q
```

Ruční kontrolu UI provádí zadavatel: tři tlačítka přímo u konceptů, zakázané
makety e-mailu/pozvánky, neměnný kompletní náhled Jany a Pavla, zrušení bez zápisu,
správné stavy, čitelné citace a chování v0–v3. Živá akceptace navíc vyžaduje
výslovné schválení ověřeného chatu, souhlasu a konkrétního skutečného odeslání;
lokální implementace sama tuto akceptaci nepotvrzuje.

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
