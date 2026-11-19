# Záznam koncového ověření titulního snímku a závěrečného nadpisu Agent 365 (`S01`–`S17`)

- **ID dokumentu:** `MIQ-20-VERIFICATION-V5`
- **Ověřovaný samonosný artefakt:** `presentations/microsoft-iq-demo/karel-microsoft-iq-prezentace.html` (testován v izolované dočasné složce mimo repozitář bez adresáře `assets/` v offline kontextu prohlížeče `context.setOffline(true)`)
- **Ověřované doprovodné výstupy:** `presentations/microsoft-iq-demo/presenter-guide.md`, `presentations/microsoft-iq-demo/presenter-console.html`, `presentations/microsoft-iq-demo/ASSETS.md`, `presentations/microsoft-iq-demo/README.md`, `presentations/microsoft-iq-demo/assets/logo-microsoft.svg`
- **Referenční předloha:** schválený storyboard `15-storyboard-v5-and-dispositions.md` (`v5`, `17` snímků `S01`–`S17`), L200 Customer Pitch Deck (`ppt/slideLayouts/slideLayout14.xml` → `ppt/media/image16.emf` pro korporátní logo Microsoft; `Slide 12` pro 4 ikony pilířů IQ; `Slide 54`, `Slide 56`–`63` pro Agent 365) a harmonogram `docs/demo-runbook.md` (`35:00`)

---

## 1. Automatizovaná validace `html-docs` (`validate.js` + `sync-head.js`) a jednotkové testy

1. **`sync-head.js --check presentations/microsoft-iq-demo/karel-microsoft-iq-prezentace.source.html`:** `PASS` (`exit code 0` — kanonický bootstrap `appearance.js` + `tokens.css` 100 % synchronní).
2. **`validate.js <isolated-dir>/karel-microsoft-iq-prezentace.html`:**
   - **Výsledek:** **`1584 / 1584` kontrol PASS** (`exit code 0`).
   - **Všech 8 barevných kombinací (`1440 × 900`):** `light/blue`, `light/red`, `light/green`, `light/yellow`, `dark/blue`, `dark/red`, `dark/green`, `dark/yellow` — **PASS** (kontrast textu, loga Microsoft i odznaků ikon, žádné přetečení, `≤ 65` slov na všech 17 snímcích, platný `alt` text a rozměry všech obrázků).
   - **Tiskový režim (`@media print`):** **`PASS print slides: 17 page(s)`** (všech 17 snímků vytištěno na 17 samostatných stranách `16:9` bez přetečení; 4 barevné čtverce loga Microsoft na `S01` i medailony a spodní pás na `S17` zachovávají barvy díky `print-color-adjust: exact`).
   - **Offline (`setOffline(true)`), `prefers-reduced-motion: reduce`, `javaScriptEnabled: false`:** **PASS** (`0` externích síťových požadavků, `0` chyb v konzoli).
3. **`PYTHONPATH=src python3 -m unittest -v tests.test_presentation_deck`:** **`4 / 4` testovacích sad PASS** (odvození faktů scénáře, posun dat přes `--date` včetně data na titulním snímku `S01`, anti-leak hranice posunuté o `+1` napříč `S01`–`S17`, rozpočet `≤ 65` slov a offline samonosnost celého balíčku).

---

## 2. Průchod celou prezentací v prezentačním režimu (`Playwright` + vizuální kontrola snímků)

Proveden kompletní krokový průchod `S01` → `S17` klávesou `ArrowRight` v offline režimu na projekčním rozlišení **`1920 × 1080`** i notebookovém rozlišení **`1440 × 900`**, následně kontrola modalu přehledu snímků (`O`), tiskové emulace (`@media print`) a řečnického pultu (`1440 × 820`):

- **Celkem stavů průchodu:** **23 stavů** (`17` snímků `S01`–`S17` + po `2` krocích `.frag` na `S08`, `S12`, `S13`; `S01`, `S02` a `S17` mají `0` fragmentů a zobrazí se okamžitě celé).
- **Měřítko `--fit` a přetečení:** na všech 17 snímcích (`S01` až `S17`) je `--fit = 1` v obou rozlišeních (`1920 × 1080` i `1440 × 900`) a maximální vertikální přetečení `maxOverflow = 0 px` — nikde nedochází k nouzovému zmenšování písma.
- **Vizuální a geometrická kontrola titulního snímku `S01` (`1920 × 1080` a `1440 × 900`, `dark/blue`, `light/blue`, `dark/red`, `@media print`):**
  - **Autentické logo Microsoft (`svg.ms-logo`):** vykresleno v rozměru `267,35 × 57,00 px` při `1920 × 1080` (`200,51 × 42,75 px` při `1440 × 900`), tedy v přesném poměru stran **`4,6904 : 1`** (`1576 / 336`, nulová deformace proporcí). Nápis *Microsoft* má plný kontrast v tmavém motivu (`rgb(242, 242, 242)`), světlém motivu (`rgb(22, 22, 22)`) i při tisku (`rgb(22, 22, 22)`). Automatický horní pruh `.slide--title::before` je čistě potlačen (`content: none`).
  - **Štítek akce a data (`.cover-event`):** doslovný text **`Frontier Transformation day · 26. 11. 2026`** (velikost písma `20 px` na plátně `1280 × 720`, zachována přesná velikost písmen bez `uppercase`, čisté oddělení pod horní ovládací lištou prohlížeče).
  - **Hlavní titul a podtitul (`h1.cover-h1`):** normalizovaný text i `aria-label` snímku nesou přesné znění **`Od jednoho agenta k řízenému prostředí (Work IQ, Fabric IQ, Foundry IQ a Web IQ)`** (`22 / 65` slov na celém `S01`: `7` ve štítku akce + `15` v `<h1>`). Hlavní titul (`62 px`) leží na **2 vyvážených řádcích** (*„Od jednoho agenta“* / *„k řízenému prostředí“*) a závorkový podtitul se čtyřmi IQ (`28 px`) sedí čistě na **1 řádku** (`getClientRects().length === 1`). Spodní dekorativní lišta (`aria-hidden="true"`) se 4 originálními ikonami IQ v pořadí `Work IQ`, `Fabric IQ`, `Foundry IQ`, `Web IQ` má spodní hranu na `975 px` z `1080 px` s čistou rezervou nad čítačem `1 / 17`. Na snímku nejsou žádné nepodložené odbočky ani domyšlené jméno řečníka.
- **Vizuální a geometrická kontrola závěrečného snímku `S17` (`Agent 365`):**
  - **Nový hlavní nadpis (`h2.slide-title`):** přesné požadované znění **`Agent 365 - od jednoho agenta k řízenému prostředí`** (`37 px` na plátně `1280 × 720`). Výška boxu `63,26 px` při `1920 × 1080`, `47,44 px` při `1440 × 900` a `42,17 px` v `@media print` — ve všech třech režimech sedí nadpis čistě na **1 řádku** (`h2LineRects === 1`) bez zalomení či kolize české diakritiky (`í`, `ě`).
  - **Celková kompozice `S17`:** nadtitul *„Cílová řídicí rovina“*, podtitul *„Od pilota Karel k flotile: IQ dodává kontext, Agent 365 provozní model.“*, tři vyrovnané karty pilířů (`Dohled / Observe`, `Správa / Govern`, `Zabezpečení / Secure`) a spodní pás důvěry (`spodní hrana 848,8 px` z `1080 px`; v `@media print` `scrollHeight === clientHeight === 446 px`) tvoří čitelný celek o `63 / 65` slovech nad čítačem `17 / 17`.
- **Přehled snímků (`O`):** zobrazuje všech **17 položek (`1`–`17`)** na jedné obrazovce bez posuvníku — od `1 Od jednoho agenta k řízenému prostředí (Work IQ, Fabric IQ, Foundry IQ a Web IQ) Title` po `17 Agent 365 - od jednoho agenta k řízenému prostředí`.
- **Řečnický pult (`presenter-console.html`, `1440 × 820`):** všech **17 tlačítek** (`S01 · Titulní (00:00–00:20)` až `S17 · Agent 365 (32:45–35:00)`) sedí na **1 řádku** (`wrappedButtons: []`), 35minutový rámec drží vstup do živého `karel-v0` v `04:00` a na `S17` se automaticky rozbaluje srovnávací tabulka `#l200-scope-details` (`scopeOpenOnS17: true`).

---

## 3. Poctivé vymezení rozsahu a známých omezení

- **Původ loga a ochranné známky:** `assets/logo-microsoft.svg` bylo bezeztrátově převedeno z vektorového `ppt/media/image16.emf` (`ppt/slideLayouts/slideLayout14.xml`) v nedotčeném referenčním souboru `Microsoft IQ - Customer Pitch Deck (L200).PPTX` (`SHA-256` originálu nezměněn: `1e5fbc0c6fba9cb0fa04f580be820c91034aea1bddb55f98343970d3aca01965`). Logo Microsoft a čtyři ikony pilířů IQ jsou v `ASSETS.md` i v hlavičce HTML výslovně vyňaty z projektové licence MIT jako ochranné známky Microsoft Corporation.
- **Microsoft Agent 365 jako platformní závěr:** `Agent 365` je na `S17` i v řečnickém průvodci prezentován výhradně jako cílová řídicí rovina pro flotilu agentů — nikoli jako součást nově nasazená nebo runtime-ověřená v demo tenantu `miq-demo`.
- **Navazující úkoly mimo tuto prezentaci:** `#17` bylo uzavřeno 14. 11. po potvrzení Playgroundu `v1`/`v4` pod účtem Jany; `#14` (živý běh `demo_day` ze zastavené kapacity, drží `NEEDS-REVIEW`) a `#19` (záložní video nahrávky a finální generálka) zůstávají samostatnými otevřenými úkoly.
