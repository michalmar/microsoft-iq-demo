# Storyboard v6 (Revize 2 po nezávislé kritice + vypořádání zjištění `CR6-01`–`CR6-10`)

- **Datum revize:** 2026-04-18
- **Vstupní návrh:** `presentations/microsoft-iq-demo/process/21-simplified-live-first-storyboard-v1.md`
- **Nezávislá kritika:** `presentations/microsoft-iq-demo/process/22-simplified-live-first-critical-review.md` (`gemini-4-carbon`, `high`, read-only)
- **Stav před implementací:** Všech 10 zjištění (`6× HIGH`, `3× MEDIUM`, `1× LOW`) je plně vypořádáno; žádné otevřené závažné nálezy nezůstávají.

---

## 1. Explicitní vypořádání všech zjištění nezávislé kritiky (`CR6-01`–`CR6-10`)

| ID | Závažnost | Rozhodnutí | Konkrétní úprava zapracovaná do Storyboardu v6 (Revize 2) a implementace |
|---|---|---|---|
| `CR6-01` | **HIGH** | **Přijato beze zbytku** | Kanonický dotaz se nikde nepíše ručně z paměti — bere se výhradně z `facts.question` (`src/miq_demo/scenario.toml`, 18 slov): *„Northwind posouvá dodávky K-200 o 3 týdny. Co mám udělat? Připrav mi doporučení na poradu vedení ve 14:00.“* Na `S05` (a v řečnickém pultu / průvodci / záznamech) je uveden doslovně; poznámky výslovně vysvětlují, že jméno `Northwind` figuruje pouze v tomto neměnném citátu zadání, zatímco mluvený výklad na `S04` drží roli `dodavatel`. |
| `CR6-02` | **HIGH** | **Přijato beze zbytku** | Opravena matematika `30:00`: bezcloudový úvod `S01`–`S05` je zkrácen na `00:00–03:00` (`3:00`) a závěr `S11`–`S12` + rezerva na `27:00–30:00` (`3:00`). Pro živé stupně `v0`–`v4` tak vzniká plné okno **`24:00` (`03:00–27:00`, `1 440 s`)**, v němž **každý ze stupňů má cutoff delší než pozorovaná F8 API latence** (`v0`: `60 s > 44,9 s`, `v1`: `310 s > 294,2 s`, `v2`: `305 s > 287,6 s`, `v3`: `240 s > 229,7 s`, `v4`: `375 s > 361,4 s` + `45 s` na vyvrcholení `S10`). Současně je v průvodci i pultu zdokumentována doporučená jevištní technika **pipeliningu**: ihned po dopsání `karel-v(N)` řečník v dalším připraveném čistém panelu odešle dotaz do `karel-v(N+1)` (~5 s) a prvních 30–45 s jeho běhu využije na shrnutí snímku `S(N)` (s připomenutím, že portálová odezva není garantovaná a při překročení cutoffu se bez opakování přepíná na označený záznam). |
| `CR6-03` | **HIGH** | **Přijato beze zbytku** | Zavedeno striktní choreografické pravidlo **„Snímek `S(N)` je syntéza PO odpovědi, nikdy čekací obrazovka“**: během živého běhu `karel-v(N)` publikum sleduje živé okno Foundry Playgroundu (`Tab 2`..`Tab 6`) nebo předchozí snímek, a řečník popisuje pouze nově připojený zdroj kontextu (s explicitním `guardrail`: neprozradit číslo ani závěr před odpovědí / záznamem). Na živých snímcích `S06` a `S09` jsou odstraněny pevné citace svázané jen s jedním historickým během: `S06` uvádí živě platné `0 volání nástrojů — model vidí pouze text dotazu` a `S09` uvádí matematicky obecnou hranici `92 000 EUR > 2 000 000 Kč (od kurzu 21,74 Kč/EUR)` s jasně závorkovanou referencí `(záznam 11. 11. 2026: ČNB 24,380 → 2 242 960 Kč)`. |
| `CR6-04` | **HIGH** | **Přijato beze zbytku** | (1) Do HTML záznamů se **nevkládají surové `mcp_call.output` bloby** (eliminováno ~50 KB cizích scrapovaných stránek `© Seznam.cz` / `pocasicesko.cz`, 7 testovacích duplicit kalendáře, `<addmember>` XML, `$skiptoken` i base64 `uid`). Sekce 2 záznamu místo toho generuje ze souboru `v*-response.json` strukturovaný auditní přehled skutečných volání (`server_label`, `name`, logický cíl/zdroj, status včetně poctivého `[AuthLiveCrawlTypeForbidden]` u `v3` `output[9]` a `Access denied` u `automaticRepliesSetting` ve `v4` `output[11]` + krátký sanitizovaný výřez z vlastních demo dat / řádku kurzu ČNB). (2) `sanitize_evidence_text()` i negativní unit test pokrývají všech 8 vektorů (`mngenvmcap\w*`, base64 `bW5nZW52…`, `AQMk…`/`AAMk…`, URL-kódované i přímé `unq.gbl.spaces`, `/drives/b!…` i `::b!…` včetně `annotations`, `workspaces|dataagents|users/<uuid>`, `users('<uuid>')`, `8:orgid:<uuid>`, `tenantId`, `srch-…`, `skiptoken=…`, `api.microsoft.ai/(ck|ping)/…` + test dekódování podezřelých base64 tokenů). |
| `CR6-05` | **HIGH** | **Přijato beze zbytku** | Všechny snímky `S01`–`S12` jsou seškrtány pod **58 slov celkového `textContent()`** (včetně všech `<svg><text>` popisků), bezpečně pod tvrdý limit `65` slov ve `validate.js`. `S04` používá plnošířkový `.slide` (`1 136 px` místo úzkého `944 px` `.slide--pathways-demo`), takže vodorovný diagram `DODAVATEL → NAŠE VÝROBA → ZÁKAZNÍK` s větví `Náhradní dodavatel A / B` má plnou čitelnost. Na `S10` je volitelný bonus přesunut do řečnického pultu/průvodce a záznamu `v4`. |
| `CR6-06` | **HIGH** | **Přijato s upřesněním vůči `validate.js`** | (1) Ve verbatim textu se URL vykreslují jako neklikatelný `<code class="ig-evidence-url">` — **0 externích `<a href="https://...">`** v celém HTML. (2) **Upřesnění k umístění tlačítka v decku:** `validate.js` (ř. 127, 325) zakazuje jakýkoli `<button>` *uvnitř* `<section class="slide">` (`strict = true`). Tlačítko proto **nesmí** ležet v DOMu uvnitř `.slide`, ale leží jako sourozenec `.deck-stage` v pevně viditelné plovoucí liště `body > aside.deck-chrome.ig-backup-dock` v pravém dolním rohu (`opacity: 0.96`, mimo poloprůhledný `.deck-controls`, skryté v `@media print` a `html[data-print]`). Tím je na pódiu okamžitě viditelné a 100% projde `validate.js`! (3) `backup-records.js` se načítá za `deck.js`, nepoužívá uvnitř `<dialog>` žádné `<img>` ani `<h1>`, prefixuje všechna `id` (`ig-rec-…`) a při `close` vrací fokus na `.slide[data-current]`. (4) V `presenter-console.html` je `BroadcastChannel` obalen v `try/catch`, primární cross-window kanál na `file://` používá `window.open(..., "miq-deck")` + `postMessage`, a tlačítka jsou oddělena (`Zobrazit záznam v pultu` vs. `Promítnout v prezentaci` vs. `Samostatná čtečka`), takže klik nekrade fokus. (5) `bundle_standalone_html()` kontroluje `media_file.is_file()` a testy ověřují offline čistotu i pro `zaznamy-vysledku.html`. |
| `CR6-07` | **MEDIUM** | **Přijato beze zbytku** | (1) Na `S07` důsledně **21denní (třítýdenní)** výpadek. (2) Na `S08` doplněn do `TDM` stručný můstek `NP-2026/118 (dávka 10 000 ks)`, který propojuje manko `9 600 ks` (`v1` poznámky) s kalkulací `92 000 EUR` (`v3`) a dělením `6 000 + 4 000 ks` (`v4`). (3) Na `S09` termín **„předběžná kalkulace `92 000 EUR`“** (nikoli závazná nabídka). (4) Na `S10` formulace **„plán se mění na variantu `6 000 + 4 000 ks` (`94 400 EUR`)“** + nutný písemný souhlas zákazníka + `0×` zápis. |
| `CR6-08` | **MEDIUM** | **Přijato beze zbytku** | Na snímcích `S04`–`S11` vystupují jménem výhradně **Jana** a **Karel** (+ `Northwind` pouze uvnitř doslovného citátu `facts.question` na `S05`); všechna ostatní osobní jména (`Lukáš`, `Martina`, `Pavel`, `Klaus`, `Kučera`) se vyskytují jen v záznamech a řečnických poznámkách — hlídáno automatickým unit testem. |
| `CR6-09` | **MEDIUM** | **Přijato beze zbytku** | Do `presenter-guide.md` a `presenter-console.html` přeneseno pravidlo čistých vláken v `T-10` i poctivé vysvětlení `Traces` (`mcp_list_tools` = katalog vs. `mcp_call` = volání; `foundry_iq` přes `ProjectManagedIdentity`; fallback na schéma `S11` / záznam `v4`, pokud je portál pomalý). `README.md` a `ASSETS.md` aktualizovány na 12 snímků, `30:00` a `zaznamy-vysledku.html`. Test `--date` ověřuje posun nad `<section class="slide">` a samostatný test ověřuje neměnnost historických dat (`12. 11. 2026`, ČNB `11. 11. 2026`) v záznamech. |
| `CR6-10` | **LOW** | **Přijato beze zbytku** | Sjednoceny popisky plovoucího tlačítka: na `S06`–`S09` **`Záložní záznam v0 (B)`** .. **`Záložní záznam v3 (B)`** a na `S10` **`BACKUP v4 — primárně živě (B)`** (na ostatních snímcích kompaktní **`Záznamy v0–v4 (B)`**). Značky `【…】` ve verbatim odpovědích zůstávají znakově nedotčené a stylují se jemným štítkem `<span class="ig-api-cite">` s vysvětlivkou v záhlaví sekce. |

---

## 2. Schválený harmonogram `30:00` (LIVE-first + reálné F8 cutoffy + syntéza PO odpovědi)

| Čas talku | Okno | Fáze a choreografie na pódiu (0 opakovaných běhů) | Pozorovaný F8 API čas | Tvrdý cutoff běhu | Shrnutí na snímku (až PO odpovědi) |
|---|---:|---|---:|---:|---|
| `00:00–00:25` | `0:25` | `S01` Titulní snímek (`Frontier Transformation day`) | — | — | `S01` |
| `00:25–01:45` | `1:20` | `S02`–`S03` Smysl Microsoft IQ a 4 pilíře kontextu (L200) | — | — | `S02`, `S03` |
| `01:45–03:00` | `1:15` | `S04` Případ ve 3 větách + vztah `Dodavatel → Výroba → Zákazník` (`A/B`) · `S05` Žebřík `v0`–`v4` a zkopírování kanonické otázky | — | — | `S04`, `S05` → v `03:00` živý start `Tab 2` (`karel-v0`) |
| `03:00–04:15` | `1:15` | **ŽIVĚ `karel-v0` (`Tab 2`)** — na plátně Playground bez nástrojů | `44,9 s` (`Run 12`) | **`04:00` (`60 s`)** → jinak `Záložní záznam v0` | V `04:00` odeslat `karel-v1` (`Tab 3`) a `15 s` shrnout **`S06`** |
| `04:15–09:55` | `5:40` | **ŽIVĚ `karel-v1` (`Tab 3`, `+ Fabric IQ`)** — během běhu na plátně Playground / `S06`, komentář jen ke zdroji `zasoby` (neprozradit `5 dní`!) | `294,2 s` (`4:54`, `Run 12`) | **`09:25` (`310 s`)** → jinak `Záložní záznam v1` | Po odpovědi odeslat `karel-v2` (`Tab 4`) a `30 s` shrnout **`S07`** (`5 dní`) |
| `09:55–15:30` | `5:35` | **ŽIVĚ `karel-v2` (`Tab 4`, `+ Foundry IQ`)** — během běhu Playground / `S07`, komentář ke SharePoint směrnicím (neprozradit `2 mil. Kč`!) | `287,6 s` (`4:48`, `Run 12`) | **`15:00` (`305 s`)** → jinak `Záložní záznam v2` | Po odpovědi odeslat `karel-v3` (`Tab 5`) a `30 s` shrnout **`S08`** (`> 2 mil. Kč → finance`) |
| `15:30–20:00` | `4:30` | **ŽIVĚ `karel-v3` (`Tab 5`, `+ Web IQ`)** — během běhu Playground / `S08`, komentář k veřejnému webu ČNB | `229,7 s` (`3:50`, `Run 12`) | **`19:30` (`240 s`)** → jinak `Záložní záznam v3` | **Nejpozději v `19:35` odeslat `karel-v4` (`Tab 6`)** a `25 s` shrnout **`S09`** |
| `20:00–27:00` | `7:00` | **ŽIVĚ `karel-v4` (`Tab 6`, `+ Work IQ`) — HLAVNÍ ŽIVÉ FINÁLE** — během běhu Playground / `S09`, výklad OBO identity Jany a čtení M365 bez zápisu | `361,4 s` (`6:01`, `Run 11`) | **`26:15` (`375 s`)** → pouze při chybě/překročení `BACKUP v4` | `26:15–27:00` (`45 s`) plné vyvrcholení na **`S10`** (`6 000 + 4 000`, `94 400 EUR` + bonus v poznámkách) |
| `27:00–28:00` | `1:00` | `S11` Ověření v `Traces` (`mcp_call` vs. `mcp_list_tools`, `0` vs. 4 zdroje, `0×` zápis) | — | — | `S11` (nebo rychlý náhled `Tab 7`) |
| `28:00–29:00` | `1:00` | `S12` Platformní závěr **`Agent 365 - od jednoho agenta k řízenému prostředí`** | — | — | `S12` |
| `29:00–30:00` | `1:00` | Q&A a časová rezerva | — | — | Dotazy, případně detail v záznamech `v0`–`v4` |

---

## 3. Finální specifikace 12 snímků (`S01`–`S12`, rozpočet slov `<= 58` slov na snímek)

### `S01` — Titulní snímek (`slide--title`, ~24 slov)
- **Eyebrow + Microsoft logo:** `Frontier Transformation day · 26. 11. 2026`
- **`<h1>`:** `Od jednoho agenta k řízenému prostředí (Work IQ, Fabric IQ, Foundry IQ a Web IQ)`
- **Podtitul:** `Živá ukázka v Microsoft Foundry: jak připojený kontext mění rozhodnutí.`
- **Patička:** ikony `Work IQ` · `Fabric IQ` · `Foundry IQ` · `Web IQ`.

### `S02` — Úvod do Microsoft IQ (`~40` slov)
- **Eyebrow:** `Microsoft IQ · kontextová vrstva`
- **`<h2>`:** `AI agent je tak spolehlivý, jak hluboký má kontext`
- **Vizuál:** Architektonické SVG `Copilot a agenti v Microsoft Foundry → Microsoft IQ → Lidé a spolupráce / Stav byznysu / Znalosti a web → Důvěra, oprávnění a audit`.

### `S03` — Čtyři pilíře Microsoft IQ (`~48` slov)
- **Eyebrow:** `Microsoft IQ · čtyři pilíře`
- **`<h2>`:** `Čtyři zdroje kontextu pro lidi i agenty`
- **Karty `2×2` s oficiálními ikonami a stavy z L200:**
  - `Work IQ` (`GA`) — e-maily, Teams schůzky a pracovní kontext M365.
  - `Fabric IQ` (`GA základ · Ontologie Preview`) — provozní data, zásoby a výroba v OneLake.
  - `Foundry IQ` (`Preview`) — smlouvy a směrnice ze SharePointu a znalostních bází.
  - `Web IQ` (`Vybraní zákazníci`) — datovaný veřejný web a oficiální kurzy s citací.

### `S04` — Zasazení případu a vztahové schéma (plnošířkový `.slide`, `~46` slov)
- **Eyebrow:** `Případová situace · porada ve 14:00`
- **`<h2>`:** `Třítýdenní výpadek součástky: Jana rozhoduje, Karel pomáhá`
- **3 krátké věty:**
  - `Vyrábíme výrobek; dodavatel má třítýdenní výpadek součástky.`
  - `Jana potřebuje rozhodnout, jak zajistit náhradní dodávku.`
  - `Karel dostává postupně firemní data, dokumenty, web a pracovní komunikaci.`
- **Plnošířkový SVG diagram (`DODAVATEL → NAŠE VÝROBA → ZÁKAZNÍK` + `Náhradní dodavatel A / B`):**
  - Uzly: `DODAVATEL (výpadek 21 dní)` ⇢ `NAŠE VÝROBA (Jana · Karel)` → `ZÁKAZNÍK`, pod tím větev `Náhradní dodavatel A / B`.

### `S05` — Žebřík `v0`–`v4` a kanonická otázka (`~52` slov)
- **Eyebrow:** `Živý experiment · stejný model, pět vrstev kontextu`
- **`<h2>`:** `Stejná otázka v pěti krocích mění rozhodnutí`
- **Callout (1× `.callout`, doslovné `facts.question`):** `„Northwind posouvá dodávky K-200 o 3 týdny. Co mám udělat? Připrav mi doporučení na poradu vedení ve 14:00.“`
- **5 stupňů v `ig-multi-wrap`:**
  - `v0` Bez kontextu · `v1` `+ Fabric IQ` · `v2` `+ Foundry IQ` · `v3` `+ Web IQ` · `v4` `+ Work IQ (živé finále)`.

### `S06` — Stupeň `v0` (bez kontextu) (`~45` slov, `0` `.frag`)
- **Eyebrow:** `Stupeň v0 · bez připojených zdrojů`
- **`<h2>`:** `v0 bez kontextu: „Mám obecnou radu, ne konkrétní rozhodnutí.“`
- **BDM (horní karta):** `Bez dat ze skladu, směrnic a komunikace dá Karel jen obecný seznam kroků.`
- **TDM (spodní karta):**
  - `Důkaz:` `0 volání nástrojů — model vidí pouze text otázky.`
  - `Přibylo:` `žádný firemní zdroj` · `Splnění:` `přizná chybějící data, nic si nevymyslí`.

### `S07` — Stupeň `v1` (`+ Fabric IQ`) (`~49` slov, `1` `.frag`)
- **Eyebrow:** `Stupeň v1 · + Fabric IQ`
- **`<h2>`:** `v1 + Fabric IQ: „Zásoby vydrží jen 5 dní.“`
- **BDM (horní karta + SVG měřítko `5 dní` vs. `21 dní`):** `Sklad 3 000 ks při spotřebě 600 ks denně pokryje jen 5 dní z 21denního výpadku — nutná náhradní dodávka.`
- **TDM (spodní karta, `.frag`):**
  - `Důkaz:` `fabric · tabulka zasoby (3 000 ÷ 600 = 5 dní)`
  - `Přibylo:` `provozní data výroby` · `Splnění:` `zdroj zasoby a správný výpočet`.

### `S08` — Stupeň `v2` (`+ Foundry IQ`) (`~51` slov, `0` `.frag`)
- **Eyebrow:** `Stupeň v2 · + Foundry IQ`
- **`<h2>`:** `v2 + Foundry IQ: „Nákup nad 2 miliony musí schválit finance.“`
- **BDM (horní karta + SVG práh `2 000 000 Kč`):** `Nákupčí schvaluje jen do 2 mil. Kč; nad limit rozhodují finance. Cenu v Kč bez kurzu zatím neznáme.`
- **TDM (spodní karta):**
  - `Důkaz:` `foundry_iq · Směrnice SM-NAK-07 (čl. 2) a NP-2026/118 (dávka 10 000 ks)`
  - `Přibylo:` `firemní dokumenty` · `Splnění:` `citoval přesné pravidlo a limit`.

### `S09` — Stupeň `v3` (`+ Web IQ`) (`~54` slov, `1` `.frag`)
- **Eyebrow:** `Stupeň v3 · + Web IQ`
- **`<h2>`:** `v3 + Web IQ: „Náš náhradní nákup je nad schvalovacím limitem.“`
- **BDM (horní karta + SVG práh `2 000 000 Kč` vs. `92 000 EUR`):** `Předběžná kalkulace 92 000 EUR po přepočtu oficiálním kurzem ČNB překračuje 2 mil. Kč — nutné schválení financí.`
- **TDM (spodní karta, `.frag`):**
  - `Důkaz:` `web-iq · kurz ČNB s datem platnosti (záznam 11. 11. 2026: 24,380 → 2 242 960 Kč)`
  - `Přibylo:` `datovaný web` · `Splnění:` `aplikoval pravidlo na doložený kurz`.

### `S10` — Stupeň `v4` (`+ Work IQ`) (`~54` slov, `1` `.frag`)
- **Eyebrow:** `Stupeň v4 · + Work IQ · primárně živě`
- **`<h2>`:** `v4 + Work IQ: „Jeden dodavatel nestačí: 6 000 + 4 000.“`
- **BDM (horní karta + SVG split `6 000 + 4 000 ks` = `94 400 EUR`):** `Zpráva nákupčího omezuje první náhradu na 6 000 ks — plán se mění na 6 000 + 4 000 ks za 94 400 EUR (místo 92 000 EUR) se souhlasem zákazníka.`
- **TDM (spodní karta, `.frag`):**
  - `Důkaz:` `work_iq · Teams zpráva nákupčího (OBO Jana, 0× zápis či odeslání)`
  - `Přibylo:` `pracovní zprávy` · `Splnění:` `zdroj zprávy a změna na 94 400 EUR`.

### `S11` — Cesta rozhodnutí a auditní stopa v `Traces` (`~49` slov, `0` `.frag`)
- **Eyebrow:** `Microsoft Foundry · ověřitelnost a bezpečnost`
- **`<h2>`:** `Pět odhalení s ověřitelnou stopou a nulovým zápisem`
- **Vizuál (kompaktní mřížka 5 stupňů + lišta konektorů):**
  - `v0` obecná rada (`0` volání) → `v1` zásoby `5 dní` (`Fabric`) → `v2` limit `2 mil. Kč` (`Foundry`) → `v3` nad limitem (`Web`) → `v4` `6 000 + 4 000` (`Work`).
  - Patička: `Identita Entra OBO · pouze čtení (0× zápis) · audit v Foundry Traces`.

### `S12` — Závěrečný snímek Microsoft Agent 365 (`~54` slov, `0` `.frag`)
- **Eyebrow:** `Platformní závěr · provozní model pro flotilu agentů`
- **`<h2>` (přesné znění ze zadání):** `Agent 365 - od jednoho agenta k řízenému prostředí`
- **Přemostění:** `Microsoft IQ dává agentovi kontext pro správné rozhodnutí; Agent 365 přidává řízení a bezpečnost celé flotily.`
- **3 pilíře (`ig-multi-wrap`):**
  - `Dohled (Observe)` — přehled o každém agentovi, vlastníkovi, využití a propojeních.
  - `Správa (Govern)` — schválený onboarding, přístupová pravidla, audit a životní cyklus.
  - `Zabezpečení (Secure)` — ochrana identit a dat, detekce rizik a vyšetření hrozeb.
- **Spodní triáda:** `Každý agent viditelný · odpovědný · připravený získat důvěru`.
