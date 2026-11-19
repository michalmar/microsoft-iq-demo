# Zdrojovaný vizuální plán a mapování MS Ignite FY27 (`v1`, 17 snímků `S01`–`S17`)

- **ID artefaktu:** `MIQ-20-IGNITE-PLAN-V1`
- **Stav:** Výchozí zdrojovaný návrh před nezávislou kritickou revizí (`process/18-ignite-fy27-critical-review.md`)
- **Primární vizuální zdroj:** `/Users/mimarusa/Downloads/Ignite 2026 - Design Guide and Resources.pptx` (`13 608 168 B`, `SHA-256: 0e9fb4adaa11692c16b47f9f9a4ab8762a590cb6e4ae06a3f8f958c8c9b44323`, originál beze změny a mimo git repozitář)
- **Doplňkový zdroj zachovaných prvků:** `/Users/mimarusa/Downloads/Microsoft IQ - Customer Pitch Deck (L200).PPTX` (`SHA-256: 1e5fbc0c6fba9cb0fa04f580be820c91034aea1bddb55f98343970d3aca01965` — původní ikony `Work IQ` a `Web IQ`, které Ignite 2026 guide na snímcích 9–10 neobsahuje, a faktické vymezení platformy)
- **Nedotčené historické artefakty:** `presentations/microsoft-iq-demo/process/01-*.md` až `16-*.md` zůstávají beze změny jako zamražený auditní záznam předchozích fází.

---

## 1. Zachované obsahové, názvové a provozní invarianty

Vizuální přepracování mění **výhradně grafickou identitu, kompozici kontejnerů, paletu, pozadí, ikony a scénické ilustrace**. Následující schválené parametry se **nesmějí změnit**:

1. **Přesný název prezentace (`<title>` i jediné `<h1>` na `S01`):**
   `Od jednoho agenta k řízenému prostředí (Work IQ, Fabric IQ, Foundry IQ a Web IQ)`
2. **Identita akce a datum na `S01`:**
   `Frontier Transformation day · 26. 11. 2026` (dynamicky odvozeno z `facts.demo_date_cs`; akci **nepřejmenováváme** na *Microsoft Ignite*).
3. **Přesný hlavní nadpis závěrečného snímku `S17`:**
   `Agent 365 - od jednoho agenta k řízenému prostředí`
4. **Struktura a časování (`17` snímků `S01`–`S17`, celkem `35:00` včetně živého dema):**
   - `00:00–04:00`: `S01` (`00:00–00:20`), `S02` (`00:20–01:05`), `S03` (`01:05–02:00`), `S04` (`02:00–02:40`), `S05` (`02:40–03:20`), `S06` (`03:20–04:00` → vstup do živého `karel-v0` v `04:00`).
   - `04:00–32:00`: `S07`–`S15` synchronizované s `docs/demo-runbook.md` (včetně plného 7min okna `23:00–30:00` pro `karel-v4` a `Cutoff 30:00`); krokovací fragmenty `.frag` pouze na `S08` (`2`), `S12` (`2`) a `S13` (`2`).
   - `32:00–35:00`: `S16` (`32:00–32:45`, shrnutí případu Karel) a `S17` (`32:45–35:00`, platformní závěr Agent 365 + Q&A).
5. **Faktická a anti-leak kázeň:** všechna čísla z `src/miq_demo/scenario.toml`, historický kurz ČNB `24,380 Kč/EUR` z `11. 11. 2026` (Run 11/12), měny výhradně slovně `Kč`/`CZK` a `EUR` (nikdy symbol `€`), strop `≤ 65` slov na snímek a vymezení `Agent 365` jako cílové platformní roviny mimo nasazení v `miq-demo`.

---

## 2. Konkrétní pravidla z `Ignite 2026 - Design Guide and Resources.pptx`

Analýzou `ppt/theme/theme1.xml` (Light), `ppt/theme/theme2.xml` (Dark), `slideMaster1.xml`, `slideMaster2.xml`, 100 layoutů (`slideLayout1..100.xml`) a renderovaných snímků `Slide 1`–`Slide 33` byla zjištěna tato závazná pravidla MS Ignite FY27:

### 2.1 Barevné palety a přechody (`Slides 2–7`, `theme1.xml`, `theme2.xml`)
- **Základní plochy a texty:**
  - `Dark Blue`: `#050721` — nejhlubší půlnoční pozadí titulních/sekčních/demo snímků a výplň jemných kontejnerů v tmavém režimu (`50–70 %` průhlednost nad `#2A446F`).
  - `Med Blue`: `#2A446F` (`dk2`) — základní plátno obsahových snímků v tmavém režimu (`Slides 24–33`) a kontrastní kontejner ve světlém režimu.
  - `Light Blue`: `#8DC8E8` (`theme2 accent1`) a `#ADE5F1` (`slideLayout53 Title 1`) — zvýrazněný titulní a akcentní text na tmavém pozadí.
  - `Pale Grey`: `#F4F3F5` — kontrastní kontejner s černým textem v tmavém režimu a jemná plocha ve světlém režimu.
  - `White` / `Black`: `#FFFFFF` / `#000000` (doplněné teplým neutrálem `lt2` `#E8E6DF`).
- **Tři oficiální gradientní rodiny a krokové barevné škály (`Slides 2–7`):**
  1. **Magenta–Blue–Green (`Slides 2 & 5` — hlavní podpisová paleta Ignite 2026):**
     - Lineární přechod: `#DA4494` (`0 %`) → `#0078D4` (`50 %`) → `#4BA647` (`100 %`).
     - Diskrétní kroková škála (pro vícepoložkové diagramy a grafy):
       - 5 kroků (žebřík `v0`–`v4`): `#DA4494` → `#6D59BF` → `#0078D4` → `#258A98` → `#4BA647`.
       - 6 kroků (6 zakázek na `S08`): `#DA4494`, `#9152B0`, `#4960CD`, `#0078D4`, `#258A98`, `#4BA647`.
  2. **Blue–Green (`Slides 3 & 6`, ukázky `Slides 13, 15, 24, 26, 27, 31`):**
     - Lineární přechod: `#0078D4` → `#1981B3` → `#31937D` → `#4BA647`.
  3. **Magenta–Blue (`Slides 4 & 7`):**
     - Lineární přechod: `#DA4494` → `#6D59BF` → `#0078D4`.
  - Doplňková výstražná/akcentní barva přítomná na všech paletových listech (`Slides 2–7`): `#FFB900`.

### 2.2 Systém kontejnerů, čar a zaoblení (`Slides 2–7, 11, 13, 15, 19, 24, 26, 29, 31`)
1. **Multi-container wrapper (`Slides 2–7, 15, 26, 29, 31`):** vnější zaoblený rámec (`border-radius: 20px`) s tenkou linkou `1pt` (`1.33px` na plátně `1280×720`: `#FFFFFF` v Dark, `#000000` / `#2A446F` v Light) a přerušenou linkou pro středový popisek (např. *„Governed agent lifecycle“* na `Slide 26`).
2. **Subtle container:** v Dark režimu `Dark Blue #050721` s průhledností `50–70 %` (`rgba(5, 7, 33, 0.56)`), bílý text; v Light režimu `rgba(5, 7, 33, 0.055)` (odpovídá `Black 90–95% transparency`), černý text; zaoblení `16px`. Vícesloupcové sestavy (`Slides 13 & 24`) používají jeden sjednocený subtle kontejner dělený svislými `1pt` linkami (`rgba(255,255,255,0.35)` v Dark, `rgba(0,0,0,0.2)` v Light).
3. **Highlight container (`Slides 13, 15, 24, 26, 27`):** plný lineární přechod (`#0078D4 → #4BA647` nebo `#DA4494 → #0078D4 → #4BA647`) s bílým tučným textem a vnitřními dělicími linkami `1pt` v barvě pozadí snímku (`#2A446F` v Dark, `#FFFFFF` v Light).
4. **Contrast container (`Slides 2–7, 22, 33`):** v Dark režimu `Pale Grey #F4F3F5` s černým/tmavomodrým textem (`#050721`); v Light režimu `Med Blue #2A446F` s bílým textem.
5. **Inset container:** vnořená karta s `1pt` poloprůhledným okrajem a jemnou výplní pro vnořené metriky.
6. **Secondary announcing bugs / Announcement pills (`Slides 2–7, 11`):** plně zaoblené pilulky (`border-radius: 999px`) s lineárním/radiálním přechodem a bílým tučným písmem (`Segoe UI Bold`) nebo s přechodovým okrajem.
7. **Pravidlo nepřekrývaných čar v diagramech (`Slides 2–7`):** *„Do not use transparency if the lines have overlapping points (You can eyedropper the equivalent solid color instead)“* — v Dark režimu použijeme v SVG diagramech pevný ekvivalent **`#AAB5C6`** (ze `Slide 5`) a v Light režimu **`#666666`** (ze `Slide 2`), nikoli poloprůhledné čáry v rozvětveních (`S02`, `S09`, `S14`, `S15`).
8. **Zaoblené rohy médií (`Corner guides`, `Slides 2–7, 19`):** scénické ilustrace a vizuální panely mají velké sjednocené zaoblení (`20px`) a jemný obrys (`1.5px`) pro čisté oddělení od plátna.

### 2.3 Bezpečné zóny plnoplošných pozadí Pathways (`slideLayout3/53`, `slideLayout42/92`, `slideLayout44/94`)
Měřením pixelů na plátně `1280 × 720` bylo ověřeno:
- **`Title Slide` (`image35.jpeg` Dark / `image6.jpeg` Light) a `Demo slide` (`image36.jpeg` Dark / `image30.jpeg` Light):** neonové křivky Pathways leží výhradně v pravém pásu **`x = 940..1280 px`**, zatímco levá a střední část `x = 0..880 px` je zcela klidná. V layoutu `slideLayout53.xml` sedí logo Microsoft na `x = 61 px, y = 61 px` (`143 × 30 px`) a titulní blok má šířku `528–633 px`.
- **`Section Title` (`image37.jpeg` Dark / `image31.jpeg` Light):** kromě pravého dolního oblouku (`x = 1140..1280 px`) vede při horní hraně (`y = 0..18 px`, `x = 320..1200 px`) tenká neonová linka — nadpisy proto musejí začínat bezpečně pod horní hranou (`y ≥ 64 px`) a pravý okraj obsahu u sekčních/hero snímků nesmí kolidovat s nechráněnými křivkami.

### 2.4 Typografie a poctivé vymezení dostupnosti písem
- Guide v `theme1.xml`/`theme2.xml` předepisuje rodinu **`Segoe UI Semibold`** (nadpisy), **`Segoe UI`** (tělo), **`Segoe UI Bold`** (štítky) a **`Segoe UI Variable Display`** (velká čísla a displejové titulky), avšak soubor `.pptx` **neobsahuje žádné vložené fonty** (`ppt/fonts/` neexistuje).
- Na cílovém macOS prostředí není `Segoe UI` nainstalováno v `/System/Library/Fonts`, `/Library/Fonts`, `~/Library/Fonts` ani v `/Applications/Microsoft PowerPoint.app/Contents/Resources/DFonts` (kde jsou pouze `Aptos`/`Calibri` a licenčně neembedovatelné soubory sady Office).
- **Řešení v souladu s pravidly:** nastavíme primární zásobník `--font-sans` a `--font-display` na `"Segoe UI Variable Display", "Segoe UI Semibold", "Segoe UI", system-ui, -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif`. Na stanicích s Windows se tak nativně vykreslí předepsané `Segoe UI Variable Display` / `Segoe UI`, zatímco na macOS se bez stahování neautorizovaných fontů použije systémové písmo Apple (`-apple-system` / `.AppleSystemUIFont`) s plnou českou diakritikou (`ěščřžýáíéúůďťň`). Tuto skutečnost ověříme přes `document.fonts` v Playwrightu a explicitně uvedeme v `ASSETS.md`, `README.md` i závěrečném protokolu.

### 2.5 Animace (`Slide 8`)
- Guide doporučuje jemné postupné zobrazení položek (**Fade in staggered by items**: zpoždění `0.05s – 0.1s`, trvání `0.5s`; nadpis `0.2s`). Toto pravidlo promítneme do přechodu aktivního snímku a odhalování `.frag` prvků (`0.45s cubic-bezier(0.22, 1, 0.36, 1)`) při plném respektování `prefers-reduced-motion: reduce` (`transition: none !important`).

---

## 3. Architektura souladu s prezentačním runtime `html-docs` (`validate.js` + `sync-head.js`)

### 3.1 Identifikovaný technický konflikt a jeho čisté vyřešení
1. **Konflikt:** Výchozí pravidla `html-docs` (`design-system.md`) cílí na neutrální šedou škálu s jedním akcentem bez přechodů a validátor `html-docs/assets/validate.js` (řádky `42–47`, `102–145`, `337–343`) striktně testuje `getComputedStyle(document.documentElement)` na kanonické hodnoty `--accent` (`#00a4ef`/`#006da0`, `#f25022`/`#bc3a16`, `#7fba00`/`#4c7100`, `#ffb900`/`#805b00`) a tiskové `--bg === "#fafafa"`. Naopak uživatel výslovně požaduje maximální převzetí barev, přechodů a pozadí MS Ignite FY27, přičemž `html-docs` výslovně povoluje značkové profily (*brand profiles*) při dodání autorizovaných podkladů.
2. **Řešení bez obcházení validátoru:**
   - Hlavičkový bootstrap `<script data-doc-bootstrap>` (`appearance.js`) a `<style data-doc-tokens>` (`tokens.css`) na `:root` (`document.documentElement`) zůstávají **100 % nedotčené** (`sync-head.js --check` i všechny root-token kontroly `validate.js` procházejí bez úprav).
   - Celá vizuální identita MS Ignite FY27 je aplikována na prezentační scénu `.deck-stage` a `.slide` pomocí vlastních proměnných `--ig-*` a přemapování lokálních proměnných uvnitř `.deck-stage` podle `html[data-theme]` a `html[data-accent]`:
     - **`html[data-theme="dark"]` (výchozí projekční režim):** pozadí scény `#050721`, plátno obsahových snímků `#2A446F`, subtle kontejnery `rgba(5, 7, 33, 0.58)`, contrast kontejnery `#F4F3F5` (text `#050721`), titulní/akcentní text `#FFFFFF` + `#8DC8E8` / `#ADE5F1`, tmavá pozadí Pathways (`bg-dark-title.jpeg`, `bg-dark-demo.jpeg`, `bg-dark-section.jpeg`).
     - **`html[data-theme="light"]` (světlý projekční režim):** pozadí scény `#E8E6DF`, plátno obsahových snímků `#FFFFFF`, subtle kontejnery `rgba(5, 7, 33, 0.055)` (`#F4F3F5`), contrast kontejnery `#2A446F` (text `#FFFFFF`), text `#050721` + `#0078D4`, světlá pozadí Pathways (`bg-light-title.jpeg`, `bg-light-demo.jpeg`, `bg-light-section.jpeg`).
     - **Přepínač 4 akcentů (`blue`, `green`, `red`, `yellow`):** žádný přepínač nerozbije identitu Ignite — každý přepne na jednu z oficiálních barevných harmonií z `Slides 2–7`:
       - `blue` (výchozí): podpisový trojpřechod **Magenta–Blue–Green** (`#DA4494 → #0078D4 → #4BA647`), primární akcent `#8DC8E8` (dark) / `#0064B5` (light).
       - `green`: oficiální **Blue–Green** (`#0078D4 → #1981B3 → #31937D → #4BA647`), primární akcent `#8DE971` (dark) / `#2B7A28` (light).
       - `red`: oficiální **Magenta–Blue** (`#DA4494 → #6D59BF → #0078D4`), primární akcent `#F48FB1` / `#DA4494` (dark) / `#A82468` (light).
       - `yellow`: akcentní varianta se zlatou `#FFB900` (ze `Slides 2–7`) + přechodem `#0078D4 → #4BA647`.
     - **`@media print`:** plnoplošné rastrové fotopozadí Pathways se při tisku čistě potlačí ve prospěch bílého papíru `#FFFFFF` s plným zachováním vektorových log, ikon, ohraničení kontejnerů a gradientních pilulek (`print-color-adjust: exact`), bez vertikálního či horizontálního přetečení na všech 17 stranách.
3. **Offline zabalení CSS `url(...)` v `bundle_standalone_html()`:**
   - Rozšíříme `bundle_standalone_html()` v `build_deck.py`, aby kromě HTML atributů `href`/`src`/`poster` převáděl na `data:image/...;base64,...` také lokální odkazy `url("assets/...")` uvnitř vložených `<style>` bloků. Každé ze 6 pozadí Pathways tak bude v samonosném HTML uloženo pouze **jednou** (nulová duplicita, 0 síťových požadavků při `context.setOffline(true)`).

---

## 4. Seznam extrahovaných podkladů z `Ignite 2026 - Design Guide and Resources.pptx`

Do `presentations/microsoft-iq-demo/assets/ignite/` extrahujeme pouze skutečně využité oficiální zdroje (celkem ~`1,08 MB`, žádný balast z 260 médií v `.pptx`):

| Cílový soubor v `assets/ignite/` | Zdroj v Ignite 2026 `.pptx` | Typ a rozměr | Kde a proč je v prezentaci využit |
|---|---|---|---|
| `bg-dark-title.jpeg` | `ppt/media/image35.jpeg` (`slideLayout53.xml` — *Title Slide* Dark) | JPEG, `1920 × 1080` (`179 KB`) | `S01` (Titulní snímek v Dark režimu) — autentické tmavé pozadí s neonovými liniemi Pathways v pravém pásu `x > 940 px` |
| `bg-light-title.jpeg` | `ppt/media/image6.jpeg` (`slideLayout3.xml` — *Title Slide* Light) | JPEG, `1920 × 1080` (`117 KB`) | `S01` (Titulní snímek v Light režimu) — párové světlé titulní pozadí Pathways |
| `bg-dark-section.jpeg` | `ppt/media/image37.jpeg` (`slideLayout94.xml` — *Section Title* Dark) | JPEG, `1920 × 1080` (`184 KB`) | `S04` (otevření případu Karel) a `S16` (shrnutí případu Karel) v Dark režimu s ochranným přechodem pro 100% kontrast textu |
| `bg-light-section.jpeg` | `ppt/media/image31.jpeg` (`slideLayout44.xml` — *Section Title* Light) | JPEG, `1920 × 1080` (`136 KB`) | `S04` a `S16` v Light režimu |
| `bg-dark-demo.jpeg` | `ppt/media/image36.jpeg` (`slideLayout92.xml` — *Demo slide* Dark) | JPEG, `1920 × 1080` (`189 KB`) | Jemný ambientní podklad snímků s živým přechodem do dema (`S06`, `S07`, `S14`) a platformního závěru (`S17`) s kontrolovaným překryvem `rgba(42,68,111,0.82)` |
| `bg-light-demo.jpeg` | `ppt/media/image30.jpeg` (`slideLayout42.xml` — *Demo slide* Light) | JPEG, `1920 × 1080` (`147 KB`) | Párový podklad pro `S06`, `S07`, `S14`, `S17` v Light režimu |
| `icon-fabric-iq-ignite.png` | `ppt/media/image89.png` (`Slide 9`, `Picture 116`, `descr="Fabric IQ"`) | PNG, optimalizováno na `256 × 256` (~`28 KB` bezeztrátově z `512 × 512`) | Oficiální nová produktová ikona **Fabric IQ** z Ignite FY27 (nahrazuje dřívější obecný symbol `Fabric` z L200 na `S01`, `S02`, `S03`, `S06`, `S15`; původní `assets/icon-fabric-iq.svg` zůstane v repozitáři pro historickou stopu) |
| `icon-foundry-iq-ignite.svg` | `ppt/media/image156.svg` (`Slide 10`, `Graphic 29`, `descr="Foundry IQ"`, použito i na `Slide 15/26`) | Vektorové SVG (`4,6 KB`) | Oficiální vektorová produktová ikona **Foundry IQ** z Ignite FY27 (`S01`, `S02`, `S03`, `S06`, `S15`) |
| `icon-agent-365.svg` | `ppt/media/image69.svg` (`Slide 9`, `Graphic 19`, `descr="Agent 365"`) | Vektorové SVG (`3,9 KB`) | Oficiální produktová ikona **Microsoft Agent 365** v záhlaví `S17` |
| `icon-foundry.svg` | `ppt/media/image150.svg` (`Slide 10`, `Graphic 15`, `descr="Azure AI Foundry"`) | Vektorové SVG (`2,4 KB`) | Oficiální ikona **Microsoft Foundry** v architektonických diagramech `S06` a `S15` |
| `icon-entra-id.svg` | `ppt/media/image133.svg` (`Slide 9`, `Graphic 216`, `descr="Entra ID"`) | Vektorové SVG (`1,6 KB`) | Oficiální ikona **Microsoft Entra ID** u identity Jany Králové na `S15` |
| `icon-observability-mono.svg` | `ppt/media/image167.svg` (`Slide 10`, `Graphic 59`, `descr="Observability"`) | Vektorové SVG (`1,6 KB`, přebarveno na `#FFFFFF`) | Pilíř **Dohled / Observe** na `S17` a lišta `Foundry Traces` na `S15` |
| `icon-control-plane-mono.svg` | `ppt/media/image153.svg` (`Slide 10`, `Graphic 23`, `descr="Control Plane"`) | Vektorové SVG (`1,9 KB`, přebarveno na `#FFFFFF`) | Pilíř **Správa / Govern** na `S17` |
| `icon-defender-mono.svg` | `ppt/media/image130.svg` (`Slide 9`, `Graphic 214`, `descr="Defender"`) | Vektorové SVG (`1,5 KB`, přebarveno na `#FFFFFF`) | Pilíř **Zabezpečení / Secure** na `S17` |
| `icon-teams.svg`, `icon-outlook.svg`, `icon-sharepoint.svg`, `icon-onelake.svg` | `ppt/media/image125.svg`, `image117.svg`, `image123.svg`, `image90.svg` (`Slide 9`) | Vektorové SVG (`3–11 KB`) | Využito v přepracované scéně M365 signálů `assets/scene-s09-m365-signals.svg` (`S12`) a v kontextových kartách |

**Pravidlo pro ikony čtyř pilířů IQ:**
- **`Work IQ`** (`assets/icon-work-iq.png`) a **`Web IQ`** (`assets/icon-web-iq.svg`) zůstávají z L200 Customer Pitch Decku, protože Ignite 2026 guide jejich produktové ikony na `Slides 9–10` neuvádí.
- **`Fabric IQ`** (`assets/ignite/icon-fabric-iq-ignite.png`) a **`Foundry IQ`** (`assets/ignite/icon-foundry-iq-ignite.svg`) přecházejí na oficiální produktové ikony přímo z `Ignite 2026 - Design Guide and Resources.pptx` (`Slides 9, 10, 15, 26`).

---

## 5. Mapování vizuální proměny po jednotlivých snímcích (`S01`–`S17`)

| Snímek | Layout / pozadí Ignite FY27 | Konkrétní kompoziční a grafické přepracování (nepouhé přebarvení) | Slovní rozpočet (`≤ 65`) |
|---|---|---|---|
| **`S01` Titulní** | `Title Slide` (`bg-dark-title.jpeg` / `bg-light-title.jpeg`, plný jas Pathways vpravo `x > 940 px`) | Kompozice přesně podle `slideLayout53.xml` / `Slide 1`: vlevo nahoře autentické logo Microsoft (`ms-logo`), pod ním pilulka `Frontier Transformation day · 26. 11. 2026` ve stylu Ignite *Secondary announcing bug* (`Slide 11`), v levé bezpečné zóně (`max-width: 760px`) velký dvouřádkový titul v barvě `#ADE5F1`/`#FFFFFF` (Dark) resp. `#050721`/`#0078D4` (Light) s podtitulem `(Work IQ, Fabric IQ, Foundry IQ a Web IQ)` a dole vlevo čtveřice 4 oficiálních ikon IQ v Ignite kontejnerech. Pravý pás neonových křivek Pathways zůstává zcela volný. | `22` slov (beze změny) |
| **`S02` Co je Microsoft IQ** | Breakout Content (`#2A446F` Dark / `#FFFFFF` Light) + **Multi-container wrapper** (`Slide 26`) | Architektura přestavěna podle vzoru **`Slide 15 / Slide 26` (*Microsoft Foundry*)**: vnější zaoblený `1pt` **Multi-container wrapper**, nahoře *Subtle container* (`Vaši lidé · Interaktivní kopiloti ↔ Autonomní agenti`), uprostřed výrazný **Highlight gradient container** (`#DA4494 → #0078D4 → #4BA647`) pro páteř **Microsoft IQ** se 4 ikonami pilířů, pod ním trojice domén s `1pt` děliči a dole *Contrast/Subtle* pás důvěry. Spojnice používají pevný ekvivalent `#AAB5C6` / `#666666` bez překryvů průhlednosti. | `37` slov |
| **`S03` Čtyři pilíře IQ** | Breakout Content (`#2A446F` / `#FFFFFF`) | 2×2 matice přetvořena na Ignite **Subtle containers** (`rgba(5,7,33,0.58)` / `#F4F3F5`) s horním krokovým akcentem (`#DA4494`, `#4960CD`, `#0078D4`, `#4BA647`), novými oficiálními ikonami `Fabric IQ` a `Foundry IQ` z Ignite guide (+ zachovanými `Work IQ` a `Web IQ`) a stavovými štítky (`GA`, `GA základ · Ontologie Preview`, `Preview`, `Vybraní zákazníci`) vysázenými jako **Ignite Secondary Announcing Bugs** (`Slide 11`, přechodová pilulka s bílým tučným textem). | `53` slov |
| **`S04` Úvod případu Karel** | `Section Title` (`bg-dark-section.jpeg` / `bg-light-section.jpeg` s ochranným gradientním závojem) | Otevírací snímek případové studie ve stylu sekčního předělu Ignite: vlevo eyebrow bug, hero nadpis a kanonický dotaz ve zvýrazněném **Inset/Highlight** rámečku s `1.5pt` přechodovým obrysem; vpravo přepracovaná autorská ilustrace `scene-s01-zlin-halt.svg` (přeladěná do palety Ignite `#050721`, `#2A446F`, `#DA4494`, `#0078D4`, `#FFB900`) v zaobleném rámu `20px` dle `Corner guides`. | `49` slov |
| **`S05` Požár K-200** | Breakout Split (`#2A446F` / `#FFFFFF`) | Levý sloupec s 3 číslovanými kroky v kruhových medailonech z barevné škály Ignite (`#DA4494`, `#0078D4`, `#4BA647` po vzoru `Slide 24`); vpravo zaoblený rám (`20px`) s přepracovanou izometrickou ilustrací `scene-s02-k200-chain.svg` v barvách Ignite FY27. | `48` slov |
| **`S06` Žebřík `v0`–`v4`** | Demo-transition plátno (`bg-dark-demo.jpeg` / `bg-light-demo.jpeg` s jemným závojem) + **Multi-container wrapper** | Pětistupňový diagram `karel-v0` až `karel-v4` zasazen do Ignite **Multi-container wrapperu** s horní lištou `Microsoft Foundry` (s oficiální ikonou `icon-foundry.svg`), 5 stupňů odstupňovaných podle 5krokové škály Ignite (`#050721` subtle → `#9152B0` → `#0078D4` → `#258A98` → plný Highlight přechod u `karel-v4`), s aktualizovanými ikonami `Fabric IQ` a `Foundry IQ`. Spodní `DEMO:` výzva stylovaná jako výrazný Ignite **Announcement pill** (`Slide 11`). | `47` slov |
| **`S07` `karel-v0` Slepý model** | Demo-transition Split (`bg-dark-demo.jpeg` / `bg-light-demo.jpeg` s jemným závojem) | Citace z Run 12 v Ignite **Subtle containeru**, odrážky se šipkami v kruhu po vzoru **`Slide 19`** (*circle-arrow bullets*), vpravo přepracovaná ilustrace `scene-s04-blind-cockpit.svg` v paletě `#050721`/`#2A446F`/`#8DC8E8`/`#DA4494` se zaoblením `20px`. | `45` slov |
| **`S08` `karel-v1` Fabric IQ** | Breakout Data (`#2A446F` / `#FFFFFF`) | Horizontální graf 6 ohrožených zakázek uzavřen v Ignite **Subtle containeru**; sloupce využívají 6krokovou škálu Ignite (`Slide 2/5`) se zvýrazněním `#4711 (8,90M)` lineárním přechodem `#DA4494 → #0078D4` a světlým kontrastním popisem. Dvě karty `.frag` vpravo jako Ignite **Inset containers** + `DEMO` pilulka. | `53` slov (`2` `.frag`) |
| **`S09` `karel-v2` Lhůty 1/2** | Breakout Diagram (`#2A446F` / `#FFFFFF`) | Časová osa `24 h / 48 h` uzavřena v Ignite **Subtle containeru** s přechodovou osou `#DA4494 → #0078D4 → #4BA647`, pevnými barvami uzlů (žádné překryvy poloprůhledných čar) a dvěma spodními kartami s `1.5pt` přechodovou horní hranou. | `56` slov |
| **`S10` `karel-v2` Dávka & CFO 2/2** | Demo-transition Diagram (`bg-dark-demo.jpeg` / `bg-light-demo.jpeg` s jemným závojem) | Skládaný pruh `9 600 + 400 = 10 000 ks` v Ignite **Highlight gradientu** (`#0078D4 → #4BA647`) s `1pt` děličem v barvě pozadí (`Slide 26`), 2 spodní karty a `DEMO` pilulka. | `49` slov |
| **`S11` `karel-v3` Web IQ** | Demo-transition Data (`bg-dark-demo.jpeg` / `bg-light-demo.jpeg` s jemným závojem) | Prahové měřidlo `92 000 EUR` vs. `2M Kč` v Ignite **Subtle containeru** s kontrastním ukazatelem kurzu ČNB (`24,380 Kč/EUR`), vpravo karta důkazní kázně s `1.5pt` lineárním přechodovým obrysem (`Diagram outline highlight` ze `Slides 2–7`) + `DEMO` pilulka. | `58` slov |
| **`S12` `karel-v4` Work IQ signály** | Breakout Split (`#2A446F` / `#FFFFFF`) | Tři signály (1 okamžitý + `2` `.frag`) jako Ignite karty s barevným levým proužkem škály (`#0078D4`, `#DA4494`, `#4BA647`); vpravo přepracovaná scéna `scene-s09-m365-signals.svg` obohacená o autentické vektorové tvary ikon **Teams**, **Outlook** a kalendáře z Ignite guide a sjednocená do palety `#050721`/`#2A446F`. | `57` slov (`2` `.frag`) |
| **`S13` `karel-v4` Ekonomika** | Breakout Data (`#2A446F` / `#FFFFFF`) | Dvojice měřítkově čistých grafů (`Kapacita (ks)` a `Náklady (EUR)`) v Ignite **Subtle containeru**: `Tailwind` v `#0078D4`, `Litware` split v `#4BA647` s bílým textem s vysokým kontrastem (`≥ 4.6:1`), `v3` srovnávací pruh v tlumeném `#1A2B4C` / `#DCE4F0` s čárkovaným obrysem `#AAB5C6`. Pod grafem 2 karty `.frag`. | `55` slov (`2` `.frag`) |
| **`S14` `karel-v4` Bezpečná exekutiva** | Demo-transition Diagram (`bg-dark-demo.jpeg` / `bg-light-demo.jpeg` s jemným závojem) | Třístupňový tok `karel-v4 (do_action: 0×)` → centrální **Highlight gradient brána** `SCHVÁLENÍ: Jana Králová` → 3 výstupní *Subtle* karty a spodní **Contrast container** (`#F4F3F5` v Dark / `#2A446F` v Light) pro 4krokový `Plán 14:00:`. Rozvětvené spojnice v pevném odstínu `#AAB5C6` / `#666666`. | `56` slov |
| **`S15` Foundry architektura & Traces** | Breakout Architecture (`#2A446F` / `#FFFFFF`) + **Multi-container wrapper** (`Slide 26 / 29`) | Osmiblokové schéma přetvořeno přímo do jazyka **`Slide 26` (*Microsoft Foundry*)** a **`Slide 29` (*Azure Migrate*)**: vlevo uzel `Jana Králová · Entra ID` s oficiální ikonou `icon-entra-id.svg`, uprostřed **Highlight/Multi-container** uzel `karel-v0..v4 · GPT 6.1 Sol` s ikonou `icon-foundry.svg`, vpravo 4 řízené konektory s aktualizovanými oficiálními ikonami (`icon-fabric-iq-ignite.png`, `icon-foundry-iq-ignite.svg`, `icon-web-iq.svg`, `icon-work-iq.png`) a dole pás `Foundry Traces` s ikonou `icon-observability-mono.svg`. | `48` slov |
| **`S16` Shrnutí případu Karel** | `Section Title` (`bg-dark-section.jpeg` / `bg-light-section.jpeg` s ochranným gradientním závojem) | Párové sekční shrnutí k `S04`: vlevo zaoblený rám (`20px`) s přepracovanou scénou `scene-s13-boardroom-ready.svg` v paletě Ignite FY27, vpravo shrnutí se šipkovými odrážkami dle `Slide 19`. | `47` slov |
| **`S17` Agent 365 závěr** | Demo/Closing plátno (`bg-dark-demo.jpeg` / `bg-light-demo.jpeg` s kontrolovaným závojem) | Přímo inspirováno vzorem **`Slide 13` / `Slide 24`** (*vícesloupcový Subtle container + spodní plnošířková Highlight gradient pilulka*): v záhlaví oficiální ikona **`icon-agent-365.svg`** vedle nadtitulu `Cílová řídicí rovina` a přesného 1řádkového nadpisu `Agent 365 - od jednoho agenta k řízenému prostředí`; pod ním sjednocený 3sloupcový **Subtle container** dělený `1pt` svislými linkami se 3 kruhovými medailony v barvách `#DA4494`, `#0078D4`, `#4BA647` a oficiálními monochromatickými piktogramy Ignite (`Observability`, `Control Plane`, `Defender`); dole plnošířková **Highlight gradient pilulka** (`#DA4494 → #0078D4 → #4BA647`) se závěrečným trojvětným poselstvím důvěry. | `63` slov (`≤ 65`, beze změny textů) |

---

## 6. Dopad na doprovodné soubory a ověřovací plán

1. **Řečnický pult (`presenter-console.html`):** převezme tmavou barevnou paletu MS Ignite FY27 (`#050721` pozadí, `#132342` / `#2A446F` panely, `#8DC8E8` a `#0078D4 → #4BA647` akcenty) při zachování 1řádkových tlačítek všech 17 snímků na `1440 × 820`.
2. **Dokumentace (`ASSETS.md`, `README.md`, `presenter-guide.md`):**
   - `ASSETS.md` zaeviduje SHA-256 originálního souboru `Ignite 2026 - Design Guide and Resources.pptx`, kompletní tabulku extrahovaných souborů v `assets/ignite/` s jejich SHA-256, licenční výhradu Microsoft Corporation mimo MIT licenci a přesné vymezení písem (`Segoe UI` na Windows vs. systémový fallback na macOS).
   - `README.md` a `presenter-guide.md` stručně zaznamenají vizuální profil MS Ignite FY27 a zachování akce `Frontier Transformation day`.
3. **Ověření před odevzdáním:**
   - `sync-head.js --check` + `validate.js` v izolovaném offline adresáři (`1440 × 900` i `1920 × 1080`, všech 8 kombinací témat/akcentů + `@media print` 17 stran).
   - Kompletní krokový průchod celou prezentací v Playwrightu (`S01` → `S17`, všech 23 stavů včetně `.frag`, `document.fonts` + kontrola české diakritiky, kontrola `--fit === 1`, přetečení `0 px`).
   - Vygenerování přehledového archu (**contact sheet**) všech 17 snímků (Dark i Light přehled) a jeho uložení do session files pro přímou vizuální kontrolu uživatelem.
   - Nezávislá vizuální kontrola snímků subagentem (`Gemini 4 Carbon` / `high`) + oprava případných nálezů + dvouosá `code-review` (`Standards` + `Spec`) + `unittest` a `miq_demo.validate`.
