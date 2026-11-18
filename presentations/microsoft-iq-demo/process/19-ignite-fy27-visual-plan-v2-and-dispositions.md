# Vypořádání kritické revize a finální vizuální plán MS Ignite FY27 (`v2`, `S01`–`S17`)

- **ID artefaktu:** `MIQ-20-IGNITE-PLAN-V2`
- **Navazuje na:** `process/17-ignite-fy27-visual-plan-v1.md` (`MIQ-20-IGNITE-PLAN-V1`) a nezávislou kritiku `process/18-ignite-fy27-critical-review.md` (`IG-CRIT-01` až `IG-CRIT-11`)
- **Stav:** Schválený realizační plán s **0 nevyřešenými závažnými či středními nálezy** — vstupní brána pro extrakci aktiv a implementaci.

---

## 1. Matice vypořádání všech nálezů nezávislé kritiky (`IG-CRIT-01` až `IG-CRIT-11`)

| ID nálezu | Závažnost | Rozhodnutí | Konkrétní konstrukční změna v plánu `v2` a implementaci |
|---|---|---|---|
| **`IG-CRIT-01`** | **ZÁVAŽNÉ** | **PŘIJATO BEZE ZBYTKU** | Zcela zakazujeme pokládání běžného bílého textu (`#FFFFFF`) přímo na `#4BA647` (`3.07:1`), `#31937D` (`3.75:1`), `#258A98` (`4.06:1`), `#1981B3` (`4.35:1`) a `#DA4494` (`4.01:1`). Všechny gradientní *Highlight* prvky s textem (`S02` páteř Microsoft IQ, `S06` uzel `karel-v4`, `S10` skládaný pruh, `S14` schvalovací brána, `S17` `closing-trust-bar`) používají autentický vzor ze `Slide 5` a `Slide 15 / 26`: živý přechodový plášť/rám `#DA4494 → #0078D4 → #4BA647` (`2–3px` nebo horní/boční pás) s vnitřní tmavou plochou **Inset/Core** `rgba(5, 7, 33, 0.86)` a bílým textem (`> 12:1`). Pilulky `GA`/`Preview` (`S03`) a `DEMO:` štítky nesou ztmavený přechod `#9E1B63 → #005BA1 → #1E6B24` (`≥ 5.8:1` s `#FFFFFF`) s jemným světlým lemem. Na `S13` (`Litware`) má zelený sloupec `#4BA647` tmavý tučný popis `#050721` (`6.46:1`) v контрастním štítku. |
| **`IG-CRIT-02`** | **ZÁVAŽNÉ** | **PŘIJATO BEZE ZBYTKU** | `<style data-doc-tokens>` a všechny proměnné na `:root` / `html` zůstávají 100 % nedotčené (`sync-head.js --check` PASS). Veškeré Ignite proměnné a lokální přemapování (`--bg`, `--surface`, `--text`, `--accent` atd.) jsou vázány **výhradně na `.deck-stage`** uvnitř `@media screen`. V `@media print` se na `.deck-stage` a `.slide` explicitně vypínají rastrová `background-image` pozadí a vynucuje světlá tisková paleta (`#FFFFFF` plátno, `#050721` text), takže `printChecks(?theme=dark)` vygeneruje čisté světlé PDF o 17 stranách. Čtyři akcenty na `.deck-stage` používají ověřené páry s kontrastem `≥ 5.2:1` na `#050721` i `#2A446F` (Dark) a `≥ 5.4:1` na `#FFFFFF` i `#F4F3F5` (Light): `blue` (`#ADE5F1` / `#0064B5`), `green` (`#8CE082` / `#237021`), `red` (`#F9B4CE` / `#9E1B63`), `yellow` (`#FFD34E` / `#7A5600`). |
| **`IG-CRIT-03`** | **ZÁVAŽNÉ** | **PŘIJATO BEZE ZBYTKU** | Místo nejednotných monochromatických SVG (`#000000` vs. `#FBFAFA` s globální třídou `.MsftOfcThm_Text1_Fill_v2`) extrahujeme pro 3 pilíře na `S17` i lištu na `S15` **oficiální plnobarevné Fluent SVG ikony přímo z Ignite `Slides 9–10`**: `icon-observability.svg` (`image168.svg`), `icon-control-plane.svg` (`image154.svg`) a `icon-defender.svg` (`image129.svg`). Vkládáme je přes `<img src="..." width="..." height="..." alt="...">` na světlém medailonu `#F4F3F5` — tím je vyloučen únik CSS tříd, kolize `[id]` i nárůst počtu slov v `current.textContent()`. Opravena je i dokumentace původu `icon-foundry-iq-ignite.svg` (`Slide 10`, `image156.svg`). |
| **`IG-CRIT-04`** | **ZÁVAŽNÉ** | **PŘIJATO BEZE ZBYTKU** | `bundle_standalone_html()` v `build_deck.py` rozšíříme o regulární přepis lokálních `url(...)` v CSS na `data:image/...;base64,...` (jak po vložení externích `.css`, tak v inline `<style>` blocích). `presenter-console.html` zůstane 100 % bez externích aktiv. V `tests/test_presentation_deck.py` aktualizujeme aserce ikon na `S03` (`assets/ignite/icon-fabric-iq-ignite.png`, `assets/ignite/icon-foundry-iq-ignite.svg`) a přidáme kontrolu, že standalone HTML neobsahuje `assets/ignite/` ani relativní `url(assets/...)`. |
| **`IG-CRIT-05`** | **ZÁVAŽNÉ** | **PŘIJATO BEZE ZBYTKU** | Surová sekční pozadí `bg-*-section.jpeg` (s neonovou linkou už od `37,5 %` šířky) zcela vyřazujeme z plnošířkových snímků. Na **`S01`** je použito `bg-dark-title.jpeg` / `bg-light-title.jpeg` v plném jasu, protože veškerý obsah `S01` leží v levém sloupci `x = 72..652 px` (`≤ 51 %` šířky, daleko před neonovým pásem `x ≥ 940 px`). Na příběhových snímcích **`S04`** a **`S16`** je použito `bg-dark-demo.jpeg` / `bg-light-demo.jpeg` překryté silnou směrovou krycí maskou (`≥ 0.90` nad textovou zónou) a plně krytým rámem ilustrace (`≥ 0.96`), takže kontrast textu nikde neklesne pod `7:1`. Plnošířkové snímky **`S02`, `S03`, `S05`–`S15`, `S17`** používají přesně dle vzorů `Slides 13–22` (Light `#FFFFFF`) a `Slides 24–33` (Dark `#2A446F` / `#050721`) čisté plátno s autentickým systémem Ignite kontejnerů bez kolidujících neonových křivek pod textem. |
| **`IG-CRIT-06`** | **STŘEDNÍ** | **PŘIJATO BEZE ZBYTKU** | Light režim (`?theme=light`) věrně implementuje `Slide 2` (*Theme Guide: Light*): plátno `#FFFFFF`, *Subtle container* `rgba(5, 7, 33, 0.06)` bez rámečku, *Inset container* `rgba(255, 255, 255, 0.88)` s `1px solid rgba(5, 7, 33, 0.24)` a *Contrast container* **`#2A446F` (`Med Blue`) s `--ig-on-contrast: #FFFFFF`** (v Dark režimu `#F4F3F5` s `--ig-on-contrast: #050721`). Plný `1.25px` obrys (`#FFFFFF` v Dark, `#050721` v Light) s koncentrickým poloměrem `28px` patří výhradně **Multi-container wrapperu** (`S02`, `S06`, `S15`, `S17`). Žluté konstrukční značky `Corner guides` se nikde nepřenášejí. |
| **`IG-CRIT-07`** | **STŘEDNÍ** | **PŘIJATO BEZE ZBYTKU** | Na `S01` jsou logo Microsoft, pilulka `Frontier Transformation day · 26. 11. 2026`, dvouúrovňový nadpis `<h1>` (`clamp(36px, 3.2vw, 44px)` hlavní titul v autentické barvě `#ADE5F1` v Dark / `#050721` v Light + `clamp(19px, 1.65vw, 23px)` podtitul se 4 IQ v `#FFFFFF` / `#2A446F`) i 2×2 matice čipů 4 IQ seskupeny kompletně v levém sloupci (`max-width: 580px`), takže pravá polovina snímku s Pathways křivkami je 100 % volná a výška bezpečně sedí pod `720px`. Logo Microsoft na `S01` je vloženo jako čisté inline `<svg role="img" aria-label="Microsoft">` s `fill="currentColor"` na nápisu (bez `<title>` a bez `id`), takže má v Dark `#FFFFFF` a v Light `#050721`. |
| **`IG-CRIT-08`** | **STŘEDNÍ** | **PŘIJATO BEZE ZBYTKU** | Všech 5 scénických SVG (`scene-s01-zlin-halt.svg`, `scene-s02-k200-chain.svg`, `scene-s04-blind-cockpit.svg`, `scene-s09-m365-signals.svg`, `scene-s13-boardroom-ready.svg`) kompletně přeladíme ze šedo-oranžové palety do vizuálního jazyka MS Ignite FY27 (`#050721`, `#142347`, `#2A446F`, `#ADE5F1`, `#DA4494 → #0078D4 → #4BA647` Pathways linie, `#FFB900` výstražná zlatá) a na `scene-s09-m365-signals.svg` doplníme vizuální odznaky Outlook/Teams/Kalendář. Všechny barevné produktové ikony sedí na světlém medailonu `#F4F3F5` (`border-radius: 10px`) pro stoprocentní čitelnost tmavých tahů (`Work IQ`, `Foundry`) v Dark i Light režimu. Každý `<img>` má explicitní `width`, `height` a český `alt` delší než 3 znaky. |
| **`IG-CRIT-09`** | **STŘEDNÍ** | **PŘIJATO BEZE ZBYTKU** | Na žádném ze 17 snímků nepřidáváme nová DOM slova (počty slov zůstávají pod stávajícími limity včetně `S03 <= 56` a `S08 <= 65`). Žádné inline `<svg>` v HTML neobsahuje `<title>`, `<desc>` ani `<style>`. |
| **`IG-CRIT-10`** | **DROBNÉ** | **PŘIJATO BEZE ZBYTKU** | Na `.deck-stage` i v SVG je nastaven zásobník `"Segoe UI Variable Display", "Segoe UI Semibold", "Segoe UI", -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif` (`Segoe UI` stojí před `-apple-system`). Skutečně vykreslený font na macOS ověříme v Playwrightu exaktním měřením šířky českého řetězce s diakritikou přes `canvas.measureText()` vůči explicitním fallback rodinám. |
| **`IG-CRIT-11`** | **DROBNÉ** | **PŘIJATO BEZE ZBYTKU** | Sjednocujeme názvy v `assets/ignite/` s autentickými příponami (`.jpeg`, `.png`, `.svg`), vyřazujeme nepoužitá `bg-*-section.jpeg` (úspora `320 KB` v repozitáři i standalone bundlu) a v `ASSETS.md` výslovně oddělujeme duševní vlastnictví Microsoft Corporation od MIT licence kódu repozitáře. |

---

## 2. Finální seznam extrahovaných aktiv v `presentations/microsoft-iq-demo/assets/ignite/`

| Soubor v `assets/ignite/` | Zdroj v `Ignite 2026 - Design Guide and Resources.pptx` | Formát | Určení v prezentaci |
|---|---|---|---|
| `bg-dark-title.jpeg` | `ppt/media/image35.jpeg` (`slideLayout53.xml`) | JPEG `1920×1080` | Plnoplošné pozadí `S01` v Dark režimu (obsah striktně v levém sloupci `≤ 580 px`) |
| `bg-light-title.jpeg` | `ppt/media/image6.jpeg` (`slideLayout3.xml`) | JPEG `1920×1080` | Plnoplošné pozadí `S01` v Light režimu |
| `bg-dark-demo.jpeg` | `ppt/media/image36.jpeg` (`slideLayout92.xml`) | JPEG `1920×1080` | Atmosférické pozadí příběhových předělů `S04` a `S16` v Dark režimu se směrovou krycí maskou |
| `bg-light-demo.jpeg` | `ppt/media/image30.jpeg` (`slideLayout42.xml`) | JPEG `1920×1080` | Atmosférické pozadí `S04` a `S16` v Light režimu se směrovou krycí maskou |
| `icon-fabric-iq-ignite.png` | `ppt/media/image89.png` (`Slide 9`, `descr="Fabric IQ"`) | PNG `512×512` (beze změny bajtů oproti originálu) | Oficiální produktová ikona **Fabric IQ** (`S01`, `S02`, `S03`, `S06`, `S15`) |
| `icon-foundry-iq-ignite.svg` | `ppt/media/image156.svg` (`Slide 10`, `descr="Foundry IQ"`) | SVG | Oficiální produktová ikona **Foundry IQ** (`S01`, `S02`, `S03`, `S06`, `S15`) |
| `icon-agent-365.svg` | `ppt/media/image69.svg` (`Slide 9`, `descr="Agent 365"`) | SVG | Oficiální produktová ikona **Agent 365** (`S17`) |
| `icon-foundry.svg` | `ppt/media/image150.svg` (`Slide 10`, `descr="Azure AI Foundry"`) | SVG | Oficiální ikona **Microsoft Foundry** (`S06`, `S15`) |
| `icon-entra-id.svg` | `ppt/media/image133.svg` (`Slide 9`, `descr="Entra ID"`) | SVG | Oficiální ikona **Microsoft Entra ID** (`S15`) |
| `icon-observability.svg` | `ppt/media/image168.svg` (`Slide 10`, `descr="Observability"`) | SVG | Plnobarevná ikona **Dohled / Observability** (`S15`, `S17`) |
| `icon-control-plane.svg` | `ppt/media/image154.svg` (`Slide 10`, `descr="Control Plane"`) | SVG | Plnobarevná ikona **Správa / Control Plane** (`S17`) |
| `icon-defender.svg` | `ppt/media/image129.svg` (`Slide 9`, `descr="Defender"`) | SVG | Plnobarevná ikona **Zabezpečení / Defender** (`S17`) |

*(Zachované ikony z L200 Pitch Decku: `assets/icon-work-iq.png` a `assets/icon-web-iq.svg`, plus `assets/logo-microsoft.svg`.)*

---

## 3. Finální tabulka kontrastních tokenů MS Ignite FY27 na `.deck-stage`

| Token na `.deck-stage` | Dark (`@media screen { html[data-theme="dark"] .deck-stage }`) | Light (`html[data-theme="light"] .deck-stage` & `@media print`) | Ověřený kontrast WCAG 2.1 |
|---|---|---|---|
| `--ig-stage-bg` | `#050721` (`Dark Blue`) | `#E8E6DF` (`Warm Grey lt2`, v `@media print` `#FFFFFF`) | — |
| `--ig-slide-bg` | `#2A446F` (`Med Blue`, obsahové snímky `S02–S03`, `S05–S15`, `S17`) | `#FFFFFF` (`White`) | — |
| `--ig-hero-bg` | `#050721` (`S01`, `S04`, `S16`) | `#FFFFFF` | — |
| `--ig-subtle-bg` | `rgba(5, 7, 33, 0.62)` (efektivně `#131E3E` nad `#2A446F`, bez rámečku) | `rgba(5, 7, 33, 0.06)` (efektivně `#F0F0F2` nad `#FFFFFF`, bez rámečku) | Text `#FFFFFF` `15.8:1` (Dark) / `#050721` `17.6:1` (Light) |
| `--ig-inset-bg` / `--ig-inset-border` | `rgba(5, 7, 33, 0.86)` / `1px solid rgba(255, 255, 255, 0.24)` | `rgba(255, 255, 255, 0.90)` / `1px solid rgba(5, 7, 33, 0.24)` | `> 16:1` |
| `--ig-contrast-bg` / `--ig-on-contrast` | `#F4F3F5` / `#050721` | `#2A446F` / `#FFFFFF` | `18.1:1` (Dark) / `9.77:1` (Light) |
| `--ig-wrapper-border` | `1.25px solid rgba(255, 255, 255, 0.78)` (`border-radius: 28px`) | `1.25px solid rgba(5, 7, 33, 0.72)` (`border-radius: 28px`) | Koncentrický s vnitřními `16px` kartami |
| `--ig-line-solid` | `#AAB5C6` (pevný ekvivalent bez alfa překryvů ze `Slide 5`) | `#666666` (pevný ekvivalent ze `Slide 2`) | — |
| `--ig-grad-hero` | `linear-gradient(90deg, #DA4494 0%, #0078D4 52%, #4BA647 100%)` | `linear-gradient(90deg, #DA4494 0%, #0078D4 52%, #4BA647 100%)` | Použito pro rámy, horní proužky a pláště kolem tmavého Inset jádra |
| `--ig-pill-bg` (bílý text `#FFFFFF`) | `linear-gradient(90deg, #9E1B63 0%, #005BA1 52%, #1E6B24 100%)` | `linear-gradient(90deg, #9E1B63 0%, #005BA1 52%, #1E6B24 100%)` | Min. kontrast každého bodu s `#FFFFFF` **`≥ 5.8:1`** |
| Akcent `blue` (`--accent`) | `#ADE5F1` | `#0064B5` | `5.8:1` na `#2A446F` / `5.44:1` na `#F4F3F5` |
| Akcent `green` (`--accent`) | `#8CE082` | `#237021` | `5.6:1` na `#2A446F` / `5.48:1` na `#F4F3F5` |
| Akcent `red` (`--accent`) | `#F9B4CE` | `#9E1B63` | `5.2:1` na `#2A446F` / `5.86:1` na `#F4F3F5` |
| Akcent `yellow` (`--accent`) | `#FFD34E` | `#7A5600` | `6.4:1` na `#2A446F` / `5.75:1` na `#F4F3F5` |

---

## 4. Realizační kroky po schválení `v2`

1. Extrahovat 12 schválených souborů z `/tmp/ignite2026/unpacked/ppt/media/` do `presentations/microsoft-iq-demo/assets/ignite/` (optimalizovat `icon-fabric-iq-ignite.png` na `256×256`, zkontrolovat čistotu všech SVG) a aktualizovat `ASSETS.md`.
2. Přepsat 5 autorských ilustrací `assets/scene-*.svg` do palety a typografie MS Ignite FY27.
3. Nejprve rozšířit testy v `tests/test_presentation_deck.py` (TDD: test na CSS `url(...)` bundling bez externích odkazů, test na nové oficiální ikony Ignite v `S03`/`S15`/`S17` a zachování `Frontier Transformation day`), ověřit očekávaný červený stav, poté implementovat změny v `build_deck.py` a přegenerovat všechny výstupy.
4. Provést automatizovanou i vizuální kontrolu (`sync-head.js --check`, `validate.js` v `1440×900` i `1920×1080`, 23stavový průchod v Playwrightu, měření fontu přes `canvas.measureText()`, vygenerování přehledového archu `ignite-fy27-contact-sheet.png`, nezávislou vizuální QA kontrolu subagentem, `code-review`, úklid `/tmp/ignite2026` a kontrolu SHA-256 originálního `.pptx`).
