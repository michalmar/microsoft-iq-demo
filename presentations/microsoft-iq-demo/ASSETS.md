# Přehled vizuálních podkladů, písem a licencí (`ASSETS.md`)

Tento soubor eviduje původ a licenční režim všech vizuálních podkladů, stylů, skriptů a písem použitých v prezentaci **`presentations/microsoft-iq-demo/`**. Prezentace nenačítá žádné externí obrázky, ikony, skripty ani webová písma ze sítě.

---

## 1. Oficiální vizuální podklady MS Ignite FY27 (2026 Breakout Design Guide) + L200 Customer Pitch Deck

Vizuální identita celé 12snímkové prezentace (`S01`–`S12`), řečnického pultu (`presenter-console.html`) i samostatné čtečky historických záznamů (`zaznamy-vysledku.html`) vychází z oficiálního designového manuálu **`Ignite 2026 - Design Guide and Resources.pptx`** (`SHA-256` originálu: `0e9fb4adaa11692c16b47f9f9a4ab8762a590cb6e4ae06a3f8f958c8c9b44323`, originál beze změny zachován) v kombinaci s referenčním balíčkem **`Microsoft IQ - Customer Pitch Deck (L200).PPTX`** (`SHA-256` originálu: `1e5fbc0c6fba9cb0fa04f580be820c91034aea1bddb55f98343970d3aca01965`, originál beze změny zachován):

- **Pozadí Pathways z MS Ignite FY27 (`assets/ignite/bg-*.jpeg`):** extrahována z layoutů `Title` (`slideLayout53.xml` / `slideLayout3.xml`) a `Demo` (`slideLayout92.xml` / `slideLayout42.xml`) bez nápisu *„Microsoft Ignite“*, aby zůstala zachována identita naší akce **`Frontier Transformation day` (`26. 11. 2026`)**. Nepoužitá fotopozadí přednášejících a snímky s vpečeným logem *Microsoft Ignite* nejsou v repozitáři uloženy.
- **Oficiální produktové a koncepční ikony MS Ignite FY27 (`assets/ignite/icon-*`):** extrahovány beze změny z katalogu schválených ikon na **Slide 9** a **Slide 10** (*„Do not modify, recolor, or recreate product icons“*) souboru `Ignite 2026 - Design Guide and Resources.pptx`. U všech 11 produktových a koncepčních ikon s definovanými rozměry zůstaly bajty identické se zdrojem (`512 × 512 px` u `icon-fabric-iq-ignite.png`, nativní vektorové křivky u SVG); pouze u `assets/ignite/icon-onelake.svg` (`ppt/media/image90.svg`, původní `SHA-256: 9fca18d3920676fcbd4369ca49e154107f00c8b955d5562caa27539b3041b026`) byl doplněn chybějící kořenový atribut `viewBox="0 0 48 48"` nutný pro škálování v prohlížeči při plném zachování barev a křivek.
- **Autentické ikony pilířů `Work IQ` a `Web IQ` + korporátní logo Microsoft z L200 decku:** protože katalog MS Ignite FY27 (`Slides 9–10`) obsahuje oficiální ikony pro **`Fabric IQ`** (`ppt/media/image89.png` na `Slide 9`) a **`Foundry IQ`** (`ppt/media/image156.svg` na `Slide 10`), ale nikoli samostatné produktové ikony pro `Work IQ` a `Web IQ`, zůstávají pro `Work IQ` (`assets/icon-work-iq.png`) a `Web IQ` (`assets/icon-web-iq.svg`) použity autentické ikony ze `Slide 12` `Microsoft IQ - Customer Pitch Deck (L200).PPTX` (původní soubory `assets/icon-fabric-iq.svg` a `assets/icon-foundry-iq.png` zůstávají ve složce `assets/` pouze kvůli zpětné dohledatelnosti zamražených historických záznamů `process/05..16`). Korporátní logo Microsoft (`assets/logo-microsoft.svg`) je bezeztrátově převedeno z `ppt/media/image16.emf` (`SHA-256` uvnitř L200 `.PPTX`: `4cfc66fccd828c8771e9bc24673299c91934ba42c47497b32720cf79165a568c`).

> **Licenční a známkoprávní výhrada (mimo MIT licenci):** Všech 16 souborů v `assets/ignite/*`, korporátní logo Microsoft (`assets/logo-microsoft.svg`) a extrahované ikony pilířů (`assets/icon-*-iq.*`) jsou proprietární vizuální prvky, podklady a ochranné známky společnosti **Microsoft Corporation**. Jsou v této prezentaci použity výhradně k vizuálnímu sjednocení s designovým manuálem MS Ignite FY27, označení akce `Frontier Transformation day` a věrnému představení platforem Microsoft IQ a Microsoft Agent 365 — **nevztahuje se na ně open-source licence MIT** pokrývající autorský kód a autorské scénické ilustrace tohoto repozitáře.

### 1A. Pozadí a ikony z `Ignite 2026 - Design Guide and Resources.pptx` (`assets/ignite/`)

| Soubor v `assets/ignite/` | Zdroj v Ignite FY27 `.pptx` | Formát a rozměr | `SHA-256` | Použití v prezentaci |
|---|---|---|---|---|
| `bg-dark-title.jpeg` | `ppt/media/image35.jpeg` (`slideLayout53.xml` — Dark Title Pathways, bez textu *Microsoft Ignite*) | JPEG, `1920 × 1080 px` | `4b50cabeecb0eb12970b0893bf2062e7db5458ef81c7821ab5cf7d925786653a` | `S01` (`dark` motiv) — pozadí titulního snímku s pravou volnou zónou pro křivky Pathways |
| `bg-light-title.jpeg` | `ppt/media/image6.jpeg` (`slideLayout3.xml` — Light Title Pathways, bez textu *Microsoft Ignite*) | JPEG, `1920 × 1080 px` | `cff8f151ab14bc1f5d0a20b7b1a2478e3167c2817c5a575575b889cbd057c8e3` | `S01` (`light` motiv) — světlá varianta titulního pozadí Pathways |
| `bg-dark-demo.jpeg` | `ppt/media/image36.jpeg` (`slideLayout92.xml` — Dark Demo Pathways) | JPEG, `1920 × 1080 px` | `3608a6191bfbfce0e7eb28c1b04db86bf81af89c0c653c38df15f499c926e82f` | `S04` (`dark` motiv) — otevírací snímek případové studie Karel se směrovým ztmavením pod textem |
| `bg-light-demo.jpeg` | `ppt/media/image30.jpeg` (`slideLayout42.xml` — Light Demo Pathways) | JPEG, `1920 × 1080 px` | `e093e669e8947b37e8d436d1f868e9f64186c7bcb54010a995ea579878d9c92b` | `S04` (`light` motiv) — světlá varianta pozadí Pathways |
| `icon-fabric-iq-ignite.png` | `ppt/media/image89.png` (`Slide 9` — oficiální produktová ikona `Fabric IQ`, beze změny) | PNG s průhledností, `512 × 512 px` | `c8a43866fa393000eec9e744b7e26d33567d9873b56091fe56e96245bb550ff4` | `S01`, `S02`, `S03`, `S05`, `S07` — oficiální ikona pilíře `Fabric IQ` na světlém odznaku `#F4F3F5` |
| `icon-foundry-iq-ignite.svg` | `ppt/media/image156.svg` (`Slide 10` — oficiální produktová ikona `Foundry IQ`) | Vektorové SVG (`viewBox="0 0 48 48"`) | `eea83b6afcd36267230b6c39205210db5f55a4e53aecc5b493c5492c0b3684d2` | `S01`, `S02`, `S03`, `S05`, `S08` — oficiální ikona pilíře `Foundry IQ` na světlém odznaku `#F4F3F5` |
| `icon-agent-365.svg` | `ppt/media/image69.svg` (`Slide 9` — oficiální produktová ikona `Agent 365`) | Vektorové SVG (`viewBox="0 0 256 256"`) | `5db1330bbfa1e2dfc07a76d4baa61458fd2420b30b8a35fc0cc5e12a298341ff` | `S12` — oficiální značka řídicí roviny `Microsoft Agent 365` v záhlaví snímku |
| `icon-foundry.svg` | `ppt/media/image150.svg` (`Slide 10` — oficiální produktová ikona `Microsoft Foundry`) | Vektorové SVG (`viewBox="0 0 60 64"`) | `7b6b11c547341b8b67c6dc21d29ee6389ca158a370f7f5f77c9667a3432401b3` | `S05` (záhlaví Foundry), `S06` (`v0`), `S11` (konektory Foundry) |
| `icon-entra-id.svg` | `ppt/media/image133.svg` (`Slide 9` — oficiální produktová ikona `Microsoft Entra ID`) | Vektorové SVG (`viewBox="0 0 32 32"`) | `920ceaccaba29cdd357945c743b73f480abbf961b5ddbf502ca8399fbd2a814a` | `S11` — uzel delegované identity `Jana (OBO)` |
| `icon-teams.svg` | `ppt/media/image125.svg` (`Slide 9` — oficiální produktová ikona `Microsoft Teams`) | Vektorové SVG (`viewBox="0 0 32 32"`) | `8982c63a2ad1e664af52fe27e37654779b56e5b9f3b4e95f4f58893f879aac02` | `S02` — doména pracovní spolupráce |
| `icon-outlook.svg` | `ppt/media/image117.svg` (`Slide 9` — oficiální produktová ikona `Microsoft Outlook`) | Vektorové SVG (`viewBox="0 0 32 32"`) | `fa601b71c79a165f7ca79016e0d6b940ad2d1f14990fd35098aa04c80edbd00b` | *Zachováno v `assets/ignite/` (historické procesní snímky `01`–`20`)* |
| `icon-sharepoint.svg` | `ppt/media/image123.svg` (`Slide 9` — oficiální produktová ikona `Microsoft SharePoint`) | Vektorové SVG (`viewBox="0 0 32 32"`) | `e05e4d087f986c4b29fd611dcc92bff81e64424848afb88a50ddbd4788466d2b` | `S02` — doména kurátorovaných znalostí a smluv |
| `icon-onelake.svg` | `ppt/media/image90.svg` (`Slide 9` — oficiální produktová ikona `OneLake`, doplněn `viewBox="0 0 48 48"`) | Vektorové SVG (`viewBox="0 0 48 48"`) | `1d84b11ee55d0cf83ea5ed80af78b8a7420a7e18c2ebb6134c64894b7219e4b9` | `S02` — doména stavu a akcí byznysu |
| `icon-observability.svg` | `ppt/media/image168.svg` (`Slide 10` — oficiální ikona `Foundry Observability`) | Vektorové SVG (`viewBox="0 0 48 48"`) | `bb215256005fd81f6c9eec2f4ca33a200ca8d38c56bb34a710dcd20efd308797` | `S12` — pilíř `Dohled / Observe` |
| `icon-control-plane.svg` | `ppt/media/image154.svg` (`Slide 10` — oficiální ikona `Foundry Control Plane`) | Vektorové SVG (`viewBox="0 0 48 48"`) | `bf4b6117fae2dd602ac593e7104e36cfd927fbca01522e7119df3a0ee4f390bd` | `S12` — pilíř `Správa / Govern` |
| `icon-defender.svg` | `ppt/media/image129.svg` (`Slide 9` — oficiální produktová ikona `Microsoft Defender`) | Vektorové SVG (`viewBox="0 0 32 32"`) | `208346d35e4e88c6362052590d2dbf26bcf18b07fd70bc4cba06310c4e24daee` | `S12` — pilíř `Zabezpečení / Secure` |

### 1B. Logo Microsoft a autentické ikony z `Microsoft IQ - Customer Pitch Deck (L200).PPTX` (`assets/`)

| Soubor v `assets/` | Zdroj v L200 `.PPTX` | Formát a rozměr | `SHA-256` | Použití a stav |
|---|---|---|---|---|
| `assets/logo-microsoft.svg` | `ppt/media/image16.emf` (`rId2` v `ppt/slideLayouts/slideLayout14.xml`, `SHA-256: 4cfc66fccd828c8771e9bc24673299c91934ba42c47497b32720cf79165a568c`) | Vektorové SVG (`viewBox="0 0 1576 336"`, přesný poměr `4,69 : 1`) | `ef08abab558a5b411025de9663266401ee2fe229d1ede955d00fa64b53863e04` | **Aktivní (`S01`)** — inline `<svg class="ms-logo">` se 4 originálními barvami čtverců (`#F25022`, `#7FBA00`, `#00A4EF`, `#FFB900`) a nápisem `var(--text, currentColor)` pro plný kontrast v `dark`, `light` i `@media print` |
| `assets/icon-work-iq.png` | `ppt/media/image79.png` (`rId5` na `Slide 12` a `rId4` na `Slide 15`) | PNG s průhledností, `500 × 550 px` (`10:11`) | `db77998d3fb69f13c6e76f38d3ddc6d8930350483c2aefe6e03769575e760f31` | **Aktivní (`S01`, `S02`, `S03`, `S05`, `S10`)** — vykresleno v poměru `10:11` na světlém odznaku `#F4F3F5` |
| `assets/icon-web-iq.svg` | `ppt/slides/slide12.xml` (`Graphic 7`, nativní vektorový tvar DrawingML `<a:custGeom>` s `accent1` `#0078D4`) | Vektorové SVG (`viewBox="-1300 0 193144 190481"`) | `a309deb410747577898474070607778313c80793b7051670a61dc2cf84660d09` | **Aktivní (`S01`, `S02`, `S03`, `S05`, `S09`)** — opticky vyváženo na odznaku `#F4F3F5` |
| `assets/icon-fabric-iq.svg` | `ppt/media/image78.svg` (`Slide 12` L200) | Vektorové SVG | `f077bdd44f59221d2961c860aa4b5b537da62005d68c5152d3cf0318ae7c8e34` | *Archivní (nahrazeno v revizi Ignite FY27 oficiální ikonou `assets/ignite/icon-fabric-iq-ignite.png`)* |
| `assets/icon-foundry-iq.png` | `ppt/media/image77.png` (`Slide 12` L200) | PNG, `500 × 500 px` | `07dfa83d416c2e1b814f44d86142856575e716ec75ba475de159969d11f5507d` | *Archivní (nahrazeno v revizi Ignite FY27 oficiální vektorovou ikonou `assets/ignite/icon-foundry-iq-ignite.svg`)* |

V samonosném výstupu (`karel-microsoft-iq-prezentace.html`) je korporátní logo vloženo přímo jako inline `<svg>` a všechna aktivní rastrová pozadí Pathways (`data:image/jpeg;base64,...`) i produktové ikony (`data:image/png;base64,...`, `data:image/svg+xml;base64,...`) jsou zabaleny přímo do jediného souboru (100% offline provoz bez síťových požadavků).

---

## 2. Autorské scénické SVG ilustrace (`1600 × 900`, přepracované do palety MS Ignite FY27)

Všech pět scénických ilustrací bylo vytvořeno originálně přímo pro tento repozitář (`michalmar/microsoft-iq-demo`) jako čisté vektorové SVG soubory bez externích závislostí a v revizi Ignite FY27 sjednoceno do palety MS Ignite (`#050721`, `#132246`, `#2A446F`, `#ADE5F1`, Pathways `#DA4494 → #0078D4 → #4BA647`, `#FFB900`) pro zaoblené rámy `20px`. Ve zjednodušené 12snímkové revizi je na snímku `S06` aktivně použita `scene-s04-blind-cockpit.svg`; zbylé čtyři ilustrace zůstávají v `assets/` zachovány pro zpětnou dohledatelnost historických artefaktů `process/01..20`.

| Soubor | `SHA-256` | Snímek | Obsah ilustrace | Původ a licence |
|---|---|---|---|---|
| `assets/scene-s04-blind-cockpit.svg` | `69c8ccb7bd9008e275e91250631f251a138c3bf1e93f451250c99426aa0a1d98` | **Aktivní (`S06` — `v0`)** | Slepecký kokpit bez připojených datových zdrojů — odpojené konektory a prázdné telemetrické budíky (`--`) | Autorské dílo vytvořené v tomto repozitáři; licencováno shodně s projektem (viz `LICENSE`, MIT) |
| `assets/scene-s01-zlin-halt.svg` | `9ea1c49c2b7d8662986295c7481a9c5ca25ac4b4841e14c13a28990913694474` | *Archivní (`process/01..20`)* | Noční silueta výrobního závodu Contoso Moravia ve Zlíně se zastavenou linkou `CM-100` | Autorské dílo vytvořené v tomto repozitáři; licencováno shodně s projektem (viz `LICENSE`, MIT) |
| `assets/scene-s02-k200-chain.svg` | `252c29e3516ebcd4cb4cc2db4fc3d1abd7b102ff1f6750327e7a38cb339d47d1` | *Archivní (`process/01..20`)* | Technický řez 16pinovým průmyslovým konektorem `K-200` | Autorské dílo vytvořené v tomto repozitáři; licencováno shodně s projektem (viz `LICENSE`, MIT) |
| `assets/scene-s09-m365-signals.svg` | `0445a8d6bc084ae10e6f53644ae1f438f74cab61f4f74d7f5c351aee2d59e130` | *Archivní (`process/01..20`)* | Tři živé komunikační kanály Microsoft 365 sbíhající se do uzlu `Work IQ` | Autorské dílo vytvořené v tomto repozitáři; licencováno shodně s projektem (viz `LICENSE`, MIT) |
| `assets/scene-s13-boardroom-ready.svg` | `9f2703a61115d63ec9eca2103e3419746b549db126feb1f3c7e5ef7c7248ea54` | *Archivní (`process/01..20`)* | Zasedací místnost vedení před `14:00` se čtyřmi kontextovými vstupy | Autorské dílo vytvořené v tomto repozitáři; licencováno shodně s projektem (viz `LICENSE`, MIT) |

---

## 3. Datově vázané diagramy, grafy a kontejnery MS Ignite FY27

Koncepční vrstvené schéma platformy Microsoft IQ (`S02`), zjednodušené vztahové schéma `DODAVATEL → NAŠE VÝROBA → ZÁKAZNÍK` s náhradními dodavateli `A / B` (`S04`), žebřík kontextu `v0`–`v4` (`S05`), datově ukotvené diagramy pěti odhalení (`S07`, `S08`, `S09`, `S10` v dvojúrovňovém čtení BDM/TDM), architektura oprávnění a stop ve Foundry Traces (`S11`) i závěrečný platformní snímek **`S12` (Microsoft Agent 365 — „Agent 365 - od jednoho agenta k řízenému prostředí“)** jsou generovány skriptem `build_deck.py` přímo z kanonického modelu `src/miq_demo/scenario.toml`.

Snímek **`S12`** používá oficiální ikony z `Ignite 2026 - Design Guide and Resources.pptx` (`Slides 9–10`): značku `icon-agent-365.svg` v záhlaví a trojici `icon-observability.svg` (`Dohled / Observe`), `icon-control-plane.svg` (`Správa / Govern`) a `icon-defender.svg` (`Zabezpečení / Secure`) zasazenou do kontrastních medailonů v obálce `Multi-Container` s rohovým štítkem `TŘI PILÍŘE`. Všechny diagramy a grafy využívají kompletní hierarchii kontejnerů (`Subtle` bez obrysu, `Inset`, `Contrast`, `Highlight` a `Multi-Container`) i CSS proměnné motivu MS Ignite FY27 (`--ig-bar-fill`, `--ig-bar-split`, `--ig-step-1..5`, `--ig-line-solid`, `--ig-highlight-core`), takže automaticky udržují kontrast WCAG AA v režimu `Dark`, `Light` i `@media print`.

---

## 4. Prezentační runtime (`html-docs`)

Následující soubory pocházejí z prezentačního systému `html-docs` (`Copyright (c) 2026 Tomáš Kubica`, MIT License — plné znění licence a výluky záruk v `presentations/microsoft-iq-demo/LICENSE` i v komentářové hlavičce HTML souborů):

- `assets/appearance.js` — synchronní volba barevného motivu (`dark`/`light`) a akcentu bez probliknutí
- `assets/tokens.css` — základní proměnné `html-docs` na `:root` (zachovány beze změny; proměnné MS Ignite FY27 jsou aplikovány lokálně na `.deck-stage`)
- `assets/deck.css` — pevné plátno `1280 × 720` (`16:9`) škálované přes `--deck-scale`, pravidla `@media print` a `prefers-reduced-motion`
- `assets/compositions.css` — kompoziční třídy pro snímky s plnoplošnými scénami (`composition--split`)
- `assets/deck.js` — ovládání klávesnicí, krokování `.frag`, přehled snímků (`O`), přepínač animací (`A`), celá obrazovka (`F`), tisk (`PDF`) a kontrola čitelnosti (`--fit >= 0.85`, nemodifikovaný soubor `html-docs`)
- `assets/backup-records.js` — autorský rozšiřující skript tohoto repozitáře (MIT) pro otevírání označených historických záznamů `#ig-backup-dialog` (klávesa `B`, tlačítko doku, synchronizace s řečnickým pultem přes `BroadcastChannel` / `postMessage`, automatické zavření při `beforeprint` a návrat fokusu při `Esc`)

---

## 5. Kanonické zdroje historických záznamů výsledků (`v0`–`v3` + `BACKUP v4`)

Záznamy výsledků v `#ig-backup-dialog` (`karel-microsoft-iq-prezentace.html`) a v samostatné offline čtečce `zaznamy-vysledku.html` nevznikly žádným novým cloudovým během ani syntetickým přepisem chatu, ale jsou při buildu (`build_deck.py`) načítány s kontrolou kontrolních součtů `SHA-256` z přijaté repozitářové evidence a opatřeny viditelným štítkem **`ZÁZNAM VÝSLEDKU – není živý běh`**. Doslovný text odpovědi modelu je striktně oddělen od autorského shrnutí a citlivé infrastrukturní identifikátory (`*.onmicrosoft.com`, Graph `AAMk...` / `AQMk...` / `19:...unq.gbl.spaces`, OneDrive `b!...`, interní názvy indexů a syrové parametry dotazů) jsou deterministicky redigovány funkcí `sanitize_evidence_text()`.

| Verze | Zdrojový JSON v repozitáři | `SHA-256` zdrojového JSON | Původní UTC čas běhu | Model a latence | Surový vs. manuální verdikt |
|---|---|---|---|---|---|
| `v0` | `docs/evidence/issue-13-run12/v0-response.json` | `bc00861ee80ad86578d243631fb28382139cc4623249d05158fedc70e40d1fa8` | `2026-11-12T11:24:12Z` (`run12`) | `gpt-6.1-sol` · `44,9 s` | `PASS` (automatický i manuální) |
| `v1` | `docs/evidence/issue-13-run12/v1-response.json` | `acc90edc1c4b0176c1e56ac1411ad8926e52a312a7b7aef182367bacf6f1dd86` | `2026-11-12T11:24:56Z` (`run12`) | `gpt-6.1-sol` · `294,2 s` | `PASS` (automatický i manuální) |
| `v2` | `docs/evidence/issue-13-run12/v2-response.json` | `5d648f73d85c8f428f92ef4a593dff5f9dc45bd48e69f63def3ad2d36181030b` | `2026-11-12T11:29:51Z` (`run12`) | `gpt-6.1-sol` · `287,6 s` | `PASS` (automatický i manuální) |
| `v3` | `docs/evidence/issue-13-run12/v3-response.json` | `d123442ff5b98f22bccc79b98ad1cd7b745e131a9e486f7b64ae70b8a262f4fd` | `2026-11-12T11:34:38Z` (`run12`) | `gpt-6.1-sol` · `229,7 s` | Surový `FAIL` (`web-approval` okno) → manuální `PASS` |
| `v4` (`BACKUP`) | `docs/evidence/issue-13-run11/v4-response.json` | `4f7a50c28cb4fb900a657f3c93126212ba7601468073e39334b933f841aa3e7f` | `2026-11-12T11:10:37Z` (`run11`) | `gpt-6.1-sol` · `361,4 s` | Surový `FAIL` (`web-approval` okno) → manuální `PASS` |

---

## 6. Písma a transparentní přiznání systémového fallbacku mimo Windows

Designový manuál **`Ignite 2026 - Design Guide and Resources.pptx`** (`Slide 4`, `theme1.xml`) předepisuje rodinu **`Segoe UI`** (`Segoe UI Semibold` pro nadpisy, `Segoe UI` pro běžný text), ale **neobsahuje žádné vložené soubory písem** (`ppt/fonts/` v archivu neexistuje) a licence komerčního písma `Segoe UI` neumožňuje jeho kopírování ani vkládání do samostatného HTML souboru ani stahování z neautorizovaných zdrojů.

Prezentace proto nastavuje na `.deck-stage` prioritní offline zásobník:
- **Proporcionální písmo (`--font-sans`):** `"Segoe UI Variable Display", "Segoe UI Semibold", "Segoe UI", -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif`
- **Strojopisné písmo pro čísla a identifikátory (`--font-mono`):** `ui-monospace, "Cascadia Mono", "SF Mono", Menlo, Consolas, "Liberation Mono", monospace` (s `font-variant-numeric: tabular-nums`)

**Skutečné chování podle operačního systému:**
- **Windows 10 / 11:** prohlížeč vykreslí přímo nativní **`Segoe UI Variable Display` / `Segoe UI`** v souladu s manuálem MS Ignite FY27.
- **macOS / Linux bez lokálně nainstalovaného `Segoe UI`:** prohlížeč plynule přejde na systémové rozhraní **`-apple-system` (`SF Pro`)** / `Helvetica Neue` s plnou podporou české diakritiky (`ěščřžýáíéúůďťňĚŠČŘŽÝÁÍÉÚŮĎŤŇ`) a 100% offline chováním bez síťových požadavků.
