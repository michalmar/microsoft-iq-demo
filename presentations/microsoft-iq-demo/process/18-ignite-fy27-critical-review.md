### Nezávislá kritická revize návrhu `MIQ-20-IGNITE-PLAN-V1` (`17-ignite-fy27-visual-plan-v1.md`)

**Celkové hodnocení připravenosti k implementaci:** Návrh správně pojmenovává základní estetické pilíře Microsoft Ignite FY27 (2026), zachovává 17 snímků, 35minutový rámec, český název i událost `Frontier Transformation day · 26. 11. 2026` a nedegraduje produktové ikony IQ na obecné piktogramy. **V současném znění však obsahuje 5 blokujících (`ZÁVAŽNÉ`) návrhových a technických chyb**, které by při přímé implementaci způsobily:
1. okamžitý pád `validate.js` i `pytest tests/test_presentation_deck.py`,
2. rozbití přenositelnosti standalone souboru `karel-microsoft-iq-prezentace.html`,
3. neviditelné nebo černé ikony na `S17`,
4. prokazatelná selhání kontrastu WCAG AA (`1.18:1` až `3.07:1` u běžného textu v Dark i Light režimu).

Níže následuje kompletní seznam nálezů se stabilními ID, závažností, důkazy z XML/renderů `Ignite 2026 - Design Guide and Resources.pptx` a kódu a konkrétními opravami.

---

### Souhrnný přehled nálezů

| ID | Závažnost | Oblast / Dotčené snímky a soubory | Stručná podstata problému |
| :--- | :--- | :--- | :--- |
| **`IG-CRIT-01`** | **ZÁVAŽNÉ** | WCAG AA kontrast na `#4BA647` a přechodech (`S02`, `S03`, `S06`, `S08`, `S10`, `S13`, `S17`) | Plán nepravdivě tvrdí kontrast `#FFFFFF` na `#4BA647` `≥ 4.6:1`; skutečný poměr je **`3.07:1`** (tvrdé selhání WCAG AA). |
| **`IG-CRIT-02`** | **ZÁVAŽNÉ** | `validate.js`, `sync-head.js --check`, `@media print`, akcenty (`<style data-deck-layout>`) | Přepis `--bg` nebo `--accent` na `html[data-theme]` shodí `validate.js` (`canonical accent shade`, `PDF uses the light palette`); chybí Light varianta pro `yellow` a selhává kontrast `red` v Dark (`4.37:1` / `2.43:1`) i `#0078D4` na `#F4F3F5` (`4.09:1`). |
| **`IG-CRIT-03`** | **ZÁVAŽNÉ** | Monochromatické SVG ikony z Ignite (`S17`, `image167.svg`, `image153.svg`, `image130.svg`) | Dvě ikony mají v `<style>` natvrdo `fill:#000000` a třetí `fill:#FBFAFA`; v `<img>` jsou v Dark/Light střídavě neviditelné, při inline `<svg>` přepíší globální CSS třídu `.MsftOfcThm_Text1_Fill_v2` a shodí limit 65 slov i unikátnost `[id]`. |
| **`IG-CRIT-04`** | **ZÁVAŽNÉ** | `bundle_standalone_html()` (`build_deck.py` ř. 2071–2135) a `tests/test_presentation_deck.py` (ř. 200–206, 284–291) | Bundler vůbec neinlinuje `url(...)` v CSS (všechna pozadí Pathways zůstanou externí) a `pytest` spadne na natvrdo testovaných cestách `assets/icon-fabric-iq.svg` a `assets/icon-foundry-iq.png`. |
| **`IG-CRIT-05`** | **ZÁVAŽNÉ** | Bezpečné zóny Pathways pozadí (`S04`, `S06`, `S14`, `S17` — `bg-*-section`, `bg-*-demo`) | Dělicí pozadí určená jen pro levostranné titulky (`≤ 46 %` šířky) jsou použita pod plnošířkovým obsahem; neonové linie v pásmu `38–100 %` srážejí kontrast textu na **`1.18:1` až `1.55:1`**. |
| **`IG-CRIT-06`** | **STŘEDNÍ** | Systém kontejnerů a rámečků v Light režimu (`S02`–`S17`, Sekce 3.1 a 3.2 vs. `Slide 2`) | Plán převrací Light režim oproti `Slide 2`: dává `#FFFFFF` karty na `#FFFFFF` plátno a ruší tmavý *Contrast container* `#2A446F` s bílým textem; přidává rámečky tam, kde má Ignite `noFill`. |
| **`IG-CRIT-07`** | **STŘEDNÍ** | Titulní snímek `S01` (`slideLayout53` / `slideLayout3`, `logo-microsoft.svg`) | Pilulka akce vpravo nahoře leží přes neonové křivky Pathways, chybí autentická barva titulku `#ADE5F1` v Dark režimu a 12slovný český titul při zúžení na `45–48 %` hrozí přetečením výšky `720px`. |
| **`IG-CRIT-08`** | **STŘEDNÍ** | 5 příběhových SVG scén (`S04`, `S05`, `S07`, `S12`, `S16`) a čitelnost tmavých log na tmavých čipech | Ponechání šedo-oranžových `scene-*.svg` jen s novým `border-radius: 16px` působí jako neintegrovaný cizí prvek; tmavé části log `Work IQ` / `Foundry` zanikají na `rgba(255,255,255,0.10)` a chybějící `width`/`height`/`alt` na `<img>` shodí `validate.js`. |
| **`IG-CRIT-09`** | **STŘEDNÍ** | Nulová rezerva počtu slov (`S03: 56/56`, `S08: 65/65`, `S13: 64/65`, `S11/S17: 63/65`) | `validate.js` počítá `current.textContent()` včetně `<title>`/`<style>` v inline SVG; přidání viditelných čísel kroků či štítků shodí validaci nebo `test_presentation_deck.py`. |
| **`IG-CRIT-10`** | **DROBNÉ** | Verifikace fontů (`Segoe UI` vs. `-apple-system`) na macOS (Sekce 3.4 a 6) | `document.fonts.check()` vrací pro nenainstalované `Segoe UI` falešné `true`; v `tokens.css` navíc `-apple-system` předbíhá `Segoe UI`. |
| **`IG-CRIT-11`** | **DROBNÉ** | Provenance Microsoft IP v `ASSETS.md` a nejednotné přípony `.jpg` vs. `.jpeg` | Zdrojová média v PPTX mají příponu `.jpeg` (~`951 KB` / ~`1,27 MB` v base64); v `ASSETS.md` je třeba oddělit licenci Microsoft IP od MIT kódu repozitáře. |

---

### Detailní nálezy a doporučené opravy

#### `IG-CRIT-01` — ZÁVAŽNÉ: Matematicky neplatné tvrzení o kontrastu `#FFFFFF` na `#4BA647` (`3.07:1`) a selhání WCAG AA na přechodech a stupních Ignite
- **Dotčená místa:** Sekce 3.1, 3.2 a 5 plánu; snímky **`S02`** (páteř s lineárním přechodem končícím `#4BA647`), **`S03`** (status pilulky `GA` / `Preview` na přechodu `#DA4494 → #0078D4 → #4BA647`), **`S06`** (5stupňová škála, zejména `#258A98` a `#4BA647` na uzlu `v4`), **`S08`** (bar `#4711` s přechodem `#0078D4 → #4BA647`), **`S10`** (zelené/gradientní sloupce s popisky), **`S13`** (řádek `Litware`), **`S17`** (`closing-trust-bar` s 20px bílým textem přes `#DA4494 → #0078D4 → #4BA647`).
- **Důkaz:**
  - Přesný výpočet kontrastního poměru dle WCAG 2.1:
    - `#FFFFFF` na `#4BA647` (Ignite Green): **`3.07 : 1`** — v Sekci 5 u `S13` plán výslovně tvrdí *„`Litware` split v `#4BA647` s bílým textem s vysokým kontrastem (`≥ 4.6:1`)“*, což je matematicky nepravdivé (na `17px` SVG textu v `S13` jde o tvrdé selhání pod `4.5:1`). Naproti tomu tmavý inkoust `#050721` na `#4BA647` dosahuje **`6.46 : 1`**.
    - Další stupně s bílým textem `#FFFFFF`: `#31937D` = **`3.75 : 1`** (FAIL), `#DA4494` (Magenta) = **`4.01 : 1`** (FAIL), `#258A98` (navržený 4. stupeň v `S06`) = **`4.06 : 1`** (FAIL), `#1981B3` = **`4.35 : 1`** (FAIL), `#0078D4` = **`4.53 : 1`** (těsně nad `4.5:1`, pod bezpečnou rezervou `4.6:1`). Bezpečné s `#FFFFFF` jsou z 8stupňové řady pouze `#6D59BF` (`5.48:1`), `#4960CD` (`5.47:1`) a `#9152B0` (`5.20:1`).
  - Ověření v XML `Ignite 2026 - Design Guide and Resources.pptx`: Na `slide13.xml` / `slide24.xml` jsou stupně `#1981B3`, `#31937D`, `#4AA647` použity výhradně pro **velké tučné číslice v kruzích `59×59 px`**, zatímco veškerý text karet sedí na `#FFFFFF` nebo `#050721`. Na `slide15.xml` / `slide26.xml` sedí texty `Agent Service`, `Models`, `IQ`, `Tools` uvnitř vložených tmavých **Inset kontejnerů** (`#050721` s krytím) položených na modrozeleném přechodu — nikoli jako drobný bílý text přímo na `#4BA647`.
- **Doporučená oprava:**
  1. Zakázat pokládání běžného bílého textu (`< 24px` Regular / `< 19px` Bold) přímo na `#4BA647`, `#31937D`, `#258A98`, `#1981B3` a čistou `#DA4494`.
  2. Na `S13` (`Litware`) použít buď tmavý inkoust `#050721` na `#4BA647` (`6.46:1`), nebo ztmavenou zelenou výplň `#246B22` s `#FFFFFF` (`6.39:1`).
  3. U gradientních pásů s textem (`S02` páteř, `S06` uzly, `S17` `closing-trust-bar`) použít autentický vzor **Highlight container + tmavý Inset container** ze `Slide 5` a `Slide 15`: vnější pás nese plný přechod `#DA4494 → #0078D4 → #4BA647` (jako `2–4px` živý lem/podklad) a textová plocha uvnitř má `rgba(5, 7, 33, 0.84)` s bílým textem (`> 12:1`). U status pilulek na `S03` použít buď ztmavený přechod *Magenta-Blue* (`#9E1B63 → #005BA1`, kontrast s `#FFFFFF` `≥ 5.8:1`), nebo světlý/tmavý Inset štítek.

---

#### `IG-CRIT-02` — ZÁVAŽNÉ: Kolize přepisů tokenů s tvrdými asercemi `validate.js` na `document.documentElement`, s `sync-head.js --check` a s `@media print`
- **Dotčená místa:** Sekce 3.1 a 6 plánu; `presentations/microsoft-iq-demo/build_deck.py` (`<style data-doc-tokens>`, `<style data-deck-layout>`), `/Users/mimarusa/.copilot/skills/html-docs/assets/validate.js` (ř. `41–46`, `98–118`, `129–144`, `333–337`), `/Users/mimarusa/.copilot/skills/html-docs/assets/sync-head.js` (ř. `12–25`).
- **Důkaz:**
  - `sync-head.js --check` kontroluje bajtovou shodu `<style data-doc-tokens>` s `/Users/mimarusa/.copilot/skills/html-docs/assets/tokens.css`.
  - `validate.js` čte `getComputedStyle(document.documentElement)` (`html`) a vyžaduje:
    - ř. `99` a `129`: `--accent` na `<html>` se **musí přesně rovnat** kanonickým hodnotám `accentColors` (`#006da0`/`#00a4ef`, `#bc3a16`/`#f25022`, `#4c7100`/`#7fba00`, `#805b00`/`#ffb900`),
    - ř. `333`: v `printChecks` (který otevírá stránku s `?theme=dark` a poté volá `emulateMedia({ media: "print" })`!) se `--bg` na `<html>` **musí rovnat `"#fafafa"`**.
  - Plán v Sekci 3.1 navrhuje nastavit Ignite vrstvu v `<style data-deck-layout>` *„na `.deck-stage` / `html[data-theme]`“*. Jakýkoli přepis `--bg` nebo `--accent` na `html` / `html[data-theme]` / `html[data-accent]` okamžitě shodí `validate.js`.
  - Navíc v samotné paletě akcentů v Sekci 3.1 selhává kontrast:
    - `red` v Dark režimu (`#F48FB1` / `#DA4494`) má na sekundárním povrchu `#2A446F` (`Med Blue`) kontrast jen **`4.37:1`** resp. **`2.43:1`** (a `#DA4494` na `#152142` jen **`3.94:1`**),
    - v tabulce 3.1 předepsaný textový akcent `#0078D4` má v Light režimu na `#F4F3F5` (`Pale Grey`) kontrast jen **`4.09:1`** (FAIL),
    - pro `yellow` plán uvádí pouze `#FFB900` (v Light režimu na `#FFFFFF` kontrast **`1.72:1`**!).
- **Doporučená oprava:**
  1. `<style data-doc-tokens>` i proměnné na `:root` / `html` ponechat **zcela beze změny**.
  2. Veškeré Ignite proměnné (`--ig-*` i lokální přemapování `--bg`, `--surface`, `--text`, `--accent` uvnitř prezentace) vázat **výhradně na `.deck-stage`** a tmavou variantu obalit do **`@media screen { html[data-theme="dark"] .deck-stage { ... } }`**. V `@media print` explicitně vypnout rastrová `background-image` pozadí Pathways na `.slide` a vynutit světlé tiskové povrchy, aby PDF z `printChecks(?theme=dark)` nemělo bílý text ani tmavé rastrové mapy.
  3. Použít ověřeně kontrastní páry akcentů na `.deck-stage` (`≥ 5.2:1` na všech površích v Dark i Light):
     - `blue`: Dark `#ADE5F1` (`9.9:1` na `#050721`, `5.8:1` na `#2A446F`) / Light `#0064B5` (`6.0:1` na `#FFFFFF`, `5.44:1` na `#F4F3F5`),
     - `green`: Dark `#8CE082` (`9.4:1` na `#050721`, `5.6:1` na `#2A446F`) / Light `#237021` (`6.0:1` na `#FFFFFF`, `5.48:1` na `#F4F3F5`),
     - `red`: Dark `#F9B4CE` (`9.1:1` na `#050721`, `5.2:1` na `#2A446F`) / Light `#9E1B63` (`6.5:1` na `#FFFFFF`, `5.86:1` na `#F4F3F5`),
     - `yellow`: Dark `#FFD34E` (`11.2:1` na `#050721`, `6.4:1` na `#2A446F`) / Light `#7A5600` (`6.3:1` na `#FFFFFF`, `5.75:1` na `#F4F3F5`).

---

#### `IG-CRIT-03` — ZÁVAŽNÉ: Nekonzistentní `#000000` vs. `#FBFAFA` v monochromatických SVG z Ignite (`S17`) a globální kolize `.MsftOfcThm_Text1_Fill_v2`, `[id]` a počtu slov
- **Dotčená místa:** Sekce 4 a 5 plánu (`S17` — ikony 3 pilířů Agent 365; přehled extrahovaných aktiv).
- **Důkaz (inspekce `/tmp/ignite2026/unpacked/ppt/media/` a `slide-09.jpg` / `slide-10.jpg`):**
  - `image167.svg` (`icon-observability-mono.svg`) a `image153.svg` (`icon-control-plane-mono.svg`) obsahují `<style>.MsftOfcThm_Text1_Fill_v2 { fill:#000000; }</style>`, které přebíjí inline atribut `fill="#FFFFFF"` — obě ikony se vykreslují **černě (`#000000`)**.
  - `image130.svg` (`icon-defender-mono.svg`) obsahuje `<style>.MsftOfcThm_Text1_Fill_v2 { fill:#FBFAFA; }</style>` — vykresluje se **téměř bíle (`#FBFAFA`)** (proto na `slide-09.jpg` v pravém sloupci vedle barevného Defenderu zdánlivě „chybí“ mono ikona — je bílá na bílém pozadí s kontrastem `1.03:1`).
  - Při vložení přes `<img>` nelze předat `currentColor`: v Dark režimu budou na `S17` dvě ikony černé na tmavém podkladu a třetí bílá; v Light režimu zmizí Defender bílá na bílé.
  - Při surovém inline vložení `<svg>` do DOM: (a) třída `.MsftOfcThm_Text1_Fill_v2` unikne globálně do celého HTML dokumentu, (b) CSS pravidlo uvnitř `<style>` se v `validate.js` (ř. `241`: `words(await current.textContent()) <= 65`) započítá jako běžná slova snímku (`S17` má dnes **63 slov z 65** — jediný `<style>` blok ho okamžitě shodí), (c) duplicitní `<defs>` ID (`paint0_linear_...`, `clip0_...`, `Layer_1`) v Ignite SVG shodí `validate.js` na ř. `382` (`unique ids`).
  - Věcná oprava k Sekci 4: na `Slide 15 / 26` není pro IQ použita barevná `image156.svg`, nýbrž bílý rastrový piktogram `image189.png`. Pro `Foundry IQ` je správným zdrojem barevná `image156.svg` ze `Slide 10`.
- **Doporučená oprava:**
  1. Na `S17` přednostně použít **oficiální plnobarevné Fluent verze týchž tří ikon z Ignite** (`image168.svg` Observability, `image154.svg` Control Plane, `image129.svg` Defender) vložené jako `<img src="..." width="..." height="..." alt="...">` na světlém/kontrastním medailonu — odpadá riziko globálního CSS, duplicitních `[id]` i nárůstu slov.
  2. Pokud se použijí mono SVG inline, při extrakci z nich **kompletně odstranit `<style>`, `<title>`, `<desc>`, všechna `id` i `class="MsftOfcThm_Text1_Fill_v2"`** a nahradit výplň čistým `fill="currentColor"` na `<svg aria-hidden="true">`.

---

#### `IG-CRIT-04` — ZÁVAŽNÉ: `bundle_standalone_html()` neinlinuje `url(...)` v CSS a `tests/test_presentation_deck.py` selže na změněných cestách ikon
- **Dotčená místa:** `presentations/microsoft-iq-demo/build_deck.py` (`bundle_standalone_html`, ř. `2071–2135`; `render_presenter_console`, ř. `1760–2068`), `tests/test_presentation_deck.py` (ř. `200–206`, `284–291`).
- **Důkaz:**
  - `bundle_standalone_html()` v `build_deck.py` (ř. `2117–2134`) přepisuje pouze HTML atributy `(href|src|poster)="..."`. **Vůbec nezpracovává `url(...)` uvnitř `<style>` bloků ani vložených `.css` souborů.** Všechna pozadí Pathways (`assets/ignite/bg-*.jpg`) přepínaná podle `html[data-theme]` přes CSS `background-image: url(...)` tak v `karel-microsoft-iq-prezentace.html` zůstanou jako externí relativní odkazy (a `presenter-console.html` přes bundler neprochází vůbec).
  - `tests/test_presentation_deck.py` (ř. `200–206`) natvrdo vyžaduje v `source_html` podřetězce `"assets/icon-fabric-iq.svg"` a `"assets/icon-foundry-iq.png"`. Jejich náhrada za `assets/ignite/icon-fabric-iq-ignite.png` a `assets/ignite/icon-foundry-iq-ignite.svg` bez úpravy testu způsobí okamžitý pád `pytest`. Test `test_standalone_html_has_no_external_asset_dependencies` (ř. `284–291`) navíc nekontroluje `assets/ignite/` ani `url(`.
- **Doporučená oprava:**
  1. Do `bundle_standalone_html()` doplnit přepis CSS `url\(["']?(?!data:|https?:|//|#)([^"')]+)["']?\)` na `url("data:image/...;base64,...")` po vložení externích stylesheetů i pro inline `<style data-deck-layout>` (a analogicky ošetřit `presenter-console.html`, aby zůstal 100% samostatný).
  2. V `tests/test_presentation_deck.py` aktualizovat aserce cest ikon na `S03` a rozšířit standalone test o `self.assertNotIn("assets/ignite/", standalone)` a kontrolu, že v CSS nezůstaly žádné relativní `url(assets/...)`.

---

#### `IG-CRIT-05` — ZÁVAŽNÉ: Kolize plnošířkového obsahu na `S04`, `S06`, `S14`, `S17` s neonovými křivkami dělicích pozadí `bg-*-section` a `bg-*-demo`
- **Dotčená místa:** Sekce 4 a 5 plánu; snímky **`S04`**, **`S06`**, **`S14`**, **`S17`**.
- **Důkaz (měření relativní svítivosti pixelů všech 6 Pathways JPEGů a XML layoutů `slideLayout42/92/44/94.xml`):**
  - V oficiální šabloně Ignite jsou `bg-*-section.jpeg` (`slideLayout44/94`) a `bg-*-demo.jpeg` (`slideLayout42/92`) výhradně **dělicí snímky sekcí/ukázek**, kde je veškerý text uzavřen v levých **`46 %` šířky** (`x = 61px, w = 594px`).
  - Měření svítivosti prokazuje:
    - v `bg-dark-section` (`image37.jpeg`) vstupují jasné neonové linie se svítivostí **`0.65`** už v pásmu **`37,5–50 %` šířky** a v pravé čtvrtině dosahují **`0.84`** — bílý text `.slide-head` na `S17` nebo text v poloprůhledné kartě `rgba(5,7,33,0.58)` má nad linií kontrast jen **`1.18 : 1` až `2.3 : 1`**,
    - v `bg-light-section` (`image31.jpeg`) a `bg-light-demo` (`image30.jpeg`) klesá svítivost tmavých linií v pásmu `75–100 %` až na **`0.03–0.04`**, což pod tmavým textem `#050721` sráží kontrast na **`1.55 : 1`**.
- **Doporučená oprava:**
  1. Na plnošířkových obsahových snímcích **`S06`**, **`S14`** a **`S17`** nepoužívat surové dělicí pozadí `bg-*-section` / `bg-*-demo` pod nezakrytým pravostranným textem; místo toho použít čistý vzor ze **`Slide 31` a `Slide 33`** oficiálního Ignite guide (`#050721` / `#2A446F` v Dark a `#FFFFFF` v Light s výrazným *Multi-container wrapperem* a gradientními akcenty).
  2. Pokud má `S04` (nebo `S17`) nést jemný citát motivu Pathways, aplikovat přes JPEG směrovou krycí masku (`linear-gradient`) nad všemi textovými zónami a zvýšit krytí karet nad grafikou na `≥ 0.90`, aby nikde pod textem neklesl kontrast pod `4.5:1`.

---

#### `IG-CRIT-06` — STŘEDNÍ: Převrácená logika povrchů a rámečků v Light režimu oproti oficiálnímu `Slide 2` (`Theme Guide: Light`)
- **Dotčená místa:** Sekce 3.1 a 3.2 plánu; snímky `S02`–`S17` v Light režimu (`?theme=light`).
- **Důkaz (`slide-02.jpg` / `slide2.xml` vs. `slide-05.jpg` / `slide5.xml`):**
  - V oficiálním Light režimu Ignite (`slideMaster1.xml` + `slide2.xml`) je plátno **`#FFFFFF`**, *Subtle container* má výplň **`rgba(0, 0, 0, 0.07)`** (`Black, 90–95% transparency`) **bez rámečku** a *Contrast container* je tmavě modrý **`#2A446F` (`Med Blue`) s bílým textem `#FFFFFF`**.
  - Plán v Sekci 3.1/3.2 dává v Light režimu běžným kartám i *Contrast containeru* `#FFFFFF` s tenkým obrysem — čímž v Light režimu zcela mizí hierarchie Ignite kontejnerů a prezentace padá zpět do původního vzhledu bílých obrysových karet.
  - V Ignite (`Slide 2`, `Slide 5`, `Slide 31`, `Slide 33`) navíc *Subtle*, *Contrast* ani *Highlight* kontejnery **nemají rámeček (`noFill`)**; plný `1pt` rámeček (`#FFFFFF` v Dark, `#000000` v Light) patří pouze vnějšímu **Multi-container wrapperu** (s koncentrickým poloměrem `~30–32px` kolem `16px` vnitřních karet) a poloprůhledný `1pt` rámeček patří **Inset containeru**.
- **Doporučená oprava:**
  - V Light režimu nastavit plátno `#FFFFFF`, *Subtle container* `rgba(5, 7, 33, 0.06)` bez rámečku, *Inset container* `rgba(255, 255, 255, 0.86)` s `1px solid rgba(5, 7, 33, 0.28)` a *Contrast container* `#2A446F` s dedikovanou proměnnou textu `--ig-on-contrast: #FFFFFF` (v Dark `--ig-surface-contrast: #F4F3F5` a `--ig-on-contrast: #050721`). Žluté `Corner guides` (`#FFB900` ze `Slide 2 / 5`) nikde do snímků nepřenášet — jde o konstrukční měřítko šablony.

---

#### `IG-CRIT-07` — STŘEDNÍ: Kompozice a typografie `S01` koliduje s pravou grafikou Pathways a opomíjí barvu titulku `#ADE5F1`
- **Dotčená místa:** Sekce 3.2 a 5 plánu (`S01`); `build_deck.py` (ř. `410–445`, `794–825`), `assets/logo-microsoft.svg`.
- **Důkaz (`slide-01.jpg`, `slideLayout53.xml`, `slideLayout3.xml`):**
  - V `slideLayout53.xml` (Dark Title) má nadpis barvu **`#ADE5F1`** (nikoli `#FFFFFF`) a šířku jen **`528 px` (`41,25 %` šířky snímku)**; pravá polovina snímku je vyhrazena pro Pathways. Stávající `.cover-brand-row` (`justify-content: space-between`) umisťuje pilulku `Frontier Transformation day · 26. 11. 2026` vpravo nahoře přímo přes neonové linie.
  - Při zúžení 12slovného českého názvu `Od jednoho agenta k řízenému prostředí (Work IQ, Fabric IQ, Foundry IQ a Web IQ)` do levého sloupce `≤ 560 px` při současné velikosti `56–68px` hrozí přetečení výšky `720 px` (`surface fits without clipping: S01`).
  - V `logo-microsoft.svg` má wordmark `fill="var(--text, #737373)"` — fallback `#737373` má na `#050721` kontrast jen `4.18:1` a při načtení přes `<img src="assets/logo-microsoft.svg">` se `var(--text)` **vůbec nevyhodnotí** (SVG v `<img>` nedědí CSS proměnné dokumentu, takže nápis „Microsoft“ zůstane šedý `#737373` v Dark i Light režimu!).
- **Doporučená oprava:**
  - Seskupit na `S01` logo, pilulku události/data, hlavní nadpis (v Dark `#ADE5F1`, v Light `#050721`; hlavní titul `~42–46px` + závorka se 4 IQ na samostatném řádku `~24–26px`) i 4 čipy IQ kompletně do levého sloupce (`max-width: 560px`).
  - `logo-microsoft.svg` na `S01` vložit buď inline s `fill="currentColor"` (bez `<title>` a duplicitních `id`), nebo připravit čistou bílou a tmavou variantu pro přepnutí Dark/Light.

---

#### `IG-CRIT-08` — STŘEDNÍ: Neintegrované palety v 5 `scene-*.svg` (`S04`, `S05`, `S07`, `S12`, `S16`), slévání tmavých log na tmavých čipech a atributy `<img>`
- **Dotčená místa:** Sekce 4 a 5 plánu; `assets/scene-s01-zlin-halt.svg`, `scene-s02-k200-chain.svg`, `scene-s04-blind-cockpit.svg`, `scene-s09-m365-signals.svg`, `scene-s13-boardroom-ready.svg`; produktové čipy na `S01–S03`, `S06`, `S15`, `S17`; `validate.js` ř. `398`.
- **Důkaz:**
  - Všech 5 scén má zapečené šedo-černé pozadí (`#090d16`, `#0f172a`, `#111827`, `#1e293b`) a oranžovo-červené akcenty (`#ef4444`, `#f97316`). Pouhé zaoblení rohů na `16px` (jak navrhuje Sekce 5) nechává na 5 ze 17 snímků původní vizuální jazyk mimo paletu Ignite FY27.
  - Ikony `image150.svg` (`Foundry`, stopy `#0A0B7E → #151698`) a `icon-work-iq.png` (fialovo-modré tóny `#4060c0` / `#604080`) na navrženém čipu `rgba(255,255,255,0.10)` nad `#050721` ztrácejí obrysovou čitelnost.
  - `validate.js` (ř. `398`) vyžaduje pro **každý** `<img>` v dokumentu `img.alt.trim().length > 3 && img.width > 0 && img.height > 0` (SVG bez `width`/`height` na skrytém snímku vrátí `0`, pokud `<img>` nemá explicitní HTML atributy `width` a `height`, a dekorativní `alt=""` validaci shodí).
- **Doporučená oprava:**
  - Přeladit pozadí a akcenty v 5 souborech `scene-*.svg` do tónů Ignite (`#050721` / `#131C47` / `#2A446F` základ, sémantické linky `#DA4494`, `#0078D4`, `#ADE5F1`, `#4BA647`, varovná `#FFB900`) — v Light režimu tyto tmavé ilustrační panely přirozeně fungují jako autentický tmavý *Contrast container* ze `Slide 2`.
  - Pod barevné produktové ikony použít světlý medailon (`#F4F3F5` / `rgba(255,255,255,0.92)`) a u každého `<img>` povinně uvádět `width`, `height` a český `alt` o délce alespoň 4 znaků.

---

#### `IG-CRIT-09` — STŘEDNÍ: Nulová rezerva počtu slov na `S03`, `S08`, `S11`, `S13`, `S17` vůči novým odznakům a inline SVG
- **Dotčená místa:** Sekce 5 plánu; `validate.js` (ř. `241`), `tests/test_presentation_deck.py` (ř. `169`, `197`).
- **Důkaz:**
  - Stávající počty slov činí: **`S08 = 65/65`**, **`S03 = 56/56`** (tvrdý strop `<= 56` v `test_presentation_deck.py` ř. `197`), **`S13 = 64/65`**, **`S11 = 63/65`**, **`S17 = 63/65`**, **`S09 = 62/65`**, **`S14 = 61/65`**, **`S15 = 60/65`**.
  - V `deck` režimu počítá `validate.js` `words(await current.textContent()) <= 65` **bez odstranění `<title>`, `<desc>` či `<style>` v inline `<svg>`**. Přidání jediného textového odznaku (`01`–`04`) na `S08` či `S03` nebo dvou slov na `S13` okamžitě shodí testy.
- **Doporučená oprava:**
  - Na snímcích s `≥ 60` slovy (a na `S03`) nepřidávat žádné nové DOM textové uzly; případné číslování kroků generovat přes CSS `counter()` / `::before` (které `textContent` nezahrnuje) a v inline `<svg aria-hidden="true">` neuvádět `<title>` ani `<desc>`.

---

#### `IG-CRIT-10` — DROBNÉ: Falešně pozitivní `document.fonts.check()` pro `Segoe UI` na macOS a pořadí fontů v `--font-sans`
- **Dotčená místa:** Sekce 3.4 a 6 plánu; `<style data-deck-layout>` a `scene-*.svg`.
- **Důkaz:**
  - Na tomto macOS prostředí nejsou `Segoe Sans Display`, `Segoe UI Variable Display` ani `Segoe UI` v systémových fontech nainstalovány, avšak `document.fonts.check('16px "Segoe UI Variable Display"')` v Chromiu vrací `true` (dle specifikace CSS Font Loading vrací `true` pro každou rodinu bez `@font-face`). V `tokens.css` navíc stojí `-apple-system, BlinkMacSystemFont` před `"Segoe UI"`.
- **Doporučená oprava:**
  - Na `.deck-stage` (i v atributech `font-family` uvnitř SVG) uvést `"Segoe UI Variable Display", "Segoe UI", -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif` a skutečně vykreslený font v Playwrightu ověřit porovnáním šířky českého řetězce s diakritikou (`Řízené prostředí — Žluťoučký kůň`) přes `canvas.measureText()`, nikoli přes `document.fonts.check()`.

---

#### `IG-CRIT-11` — DROBNÉ: Sjednocení přípon `.jpg` / `.jpeg` a licenční oddělení Microsoft IP v `ASSETS.md`
- **Dotčená místa:** Sekce 4, 5 a 6 plánu; `presentations/microsoft-iq-demo/ASSETS.md`.
- **Důkaz:**
  - Zdrojové soubory v `/tmp/ignite2026/unpacked/ppt/media/` mají příponu `.jpeg` (`1920×1080`, souhrnně ~`951 KB`, po base64 zabalení ~`1,27 MB`), zatímco plán v Sekci 4 uvádí `.jpg` a v Sekci 5 obojí.
- **Doporučená oprava:**
  - Sjednotit příponu při kopírování do `assets/ignite/` (např. `.jpg`), zkontrolovat případnou bezeztrátovou optimalizaci velikosti a v `ASSETS.md` uvést exaktní tabulku mapování `ppt/media/imageXX → assets/ignite/...`, popis provedené sanitizace SVG a výslovnou poznámku, že extrahovaná loga a pozadí Ignite FY27 podléhají duševnímu vlastnictví společnosti Microsoft Corporation a nespadají pod MIT licenci zdrojového kódu repozitáře.