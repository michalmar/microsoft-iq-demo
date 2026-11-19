# Verifikace vizuální revize MS Ignite FY27 (`S01`–`S17`)

- **Datum ověření:** 2026-04-20
- **Předmět revize:** Přepracování vizuální identity celé 17snímkové prezentace (`presentations/microsoft-iq-demo/karel-microsoft-iq-prezentace.html` a souvisejících výstupů) podle oficiálního dokumentu `/Users/mimarusa/Downloads/Ignite 2026 - Design Guide and Resources.pptx` (`SHA-256: 0e9fb4adaa11692c16b47f9f9a4ab8762a590cb6e4ae06a3f8f958c8c9b44323`, ponechán beze změny).
- **Sekvenční procesní artefakty:** `17-ignite-fy27-visual-plan-v1.md` → nezávislá kritika `18-ignite-fy27-critical-review.md` (`IG-CRIT-01` až `IG-CRIT-11`) → vypořádání a finální plán `19-ignite-fy27-visual-plan-v2-and-dispositions.md` → implementace a verifikace (`20-ignite-fy27-verification.md`). Historické artefakty `01`–`16` zůstaly zmrazené.

---

## 1. Využité originální podklady a pravidla z `Ignite 2026 - Design Guide and Resources.pptx`

1. **Oficiální pozadí Pathways (`slideLayout53.xml`, `slideLayout3.xml`, `slideLayout92.xml`, `slideLayout42.xml` + ukázkové snímky `Slides 17, 28`):**
   - `assets/ignite/bg-dark-title.jpeg` (`ppt/media/image35.jpeg`) a `assets/ignite/bg-light-title.jpeg` (`ppt/media/image6.jpeg`) na titulním snímku `S01` se zachovanou pravou grafickou zónou Pathways (`46,7 %` šířky viewportu zcela mimo text a logo).
   - `assets/ignite/bg-dark-demo.jpeg` (`ppt/media/image36.jpeg`) a `assets/ignite/bg-light-demo.jpeg` (`ppt/media/image30.jpeg`) na zlomových snímcích případu Karel (`S04` a `S16`) se zúženou dvousloupcovou sazbou (`max-width: 944px`), která nechává pravý svislý pruh Pathways odshora dolů nezakrytý.
   - Kontinuální gradient plátna MS Ignite FY27 (`#2A446F → #182B52 → #091330` v režimu `Dark`, `#FFFFFF → #F8F8FA` v režimu `Light`) na obsahových snímcích `S02`–`S03`, `S05`–`S15` a `S17`.
2. **Kompletní hierarchie kontejnerů, rohy, animace a pilulky (`Slides 2–8, 11`):**
   - **Multi-Container obálky (`Slides 3–7`)** (`<fieldset class="ig-multi-wrap">` s přerušenou obrysovou linkou a rohovým štítkem `<legend class="ig-multi-legend">`) na snímcích `S02` (`VRSTVY IQ`), `S06` (`ŽEBŘÍK V0–V4`), `S14` (`ŘÍZENÝ VÝSTUP`), `S15` (`RUNTIME A STOPY`) a `S17` (`TŘI PILÍŘE`).
   - **Subtle / Inset / Contrast / Highlight kontejnery (`Slides 2–7`):** karty `Subtle` jsou v souladu s guide bez obrysové linky (`border: 0; background: var(--ig-subtle-bg)`); vnořené bloky uvnitř `Multi-Container` obálek používají `Inset` (`--ig-inset-bg` / `--ig-inset-border`); spodní pás důvěry na `S02`, akční lišta `Plán 14:00` na `S14`, pás `Foundry Traces` na `S15` i medailony na `S17` používají plný `Contrast` kontejner (`--ig-contrast-bg` / `--ig-on-contrast`); spínací vrstva na `S02`, vrchol `karel-v4` na `S06`, kurzový box ČNB na `S11`, schvalovací brána na `S14`, uzel `work_iq` na `S15` a uzávěr na `S17` používají `Highlight` kontejner s gradientním rámečkem MS Ignite (`--ig-stop-1..3`).
   - **Stupňovaná vstupní animace (`Slide 8`):** karty a kroky se v prezentačním režimu při zapnutých animacích (`Animations`) odhalují jemným fadem se zpožděním `0.06s` po položkách a trváním `0.45s` (automaticky vypnuto při `prefers-reduced-motion: reduce`, vypnutém přepínači `A` i v `@media print`).
   - **Announcement / Demo pilulky (`Slide 11`):** všech 6 přechodových návěstí na živou ukázku (`DEMO: ...` na `S06`, `S07`, `S08`, `S10`, `S11`, `S14`) používá pilulku s plným gradientem MS Ignite přizpůsobenou všem 4 akcentům s kontrastem WCAG AA (`>= 4.5:1`).
3. **Oficiální produktové a konceptuální ikony z Guide (`Slides 9–10`, celkem 12 ikon + 4 pozadí = 16 souborů v `assets/ignite/`, `0` nepoužitých souborů):**
   - `icon-fabric-iq-ignite.png` (`ppt/media/image89.png`, beze změny `512 × 512 px`) a `icon-foundry-iq-ignite.svg` (`ppt/media/image156.svg`) na `S01`, `S02`, `S03`, `S06`, `S15`.
   - `icon-teams.svg` (`image125.svg`), `icon-onelake.svg` (`image90.svg`, doplněn `viewBox="0 0 48 48"`) a `icon-sharepoint.svg` (`image123.svg`) u tří vstupních domén na `S02`.
   - `icon-foundry.svg` (`image150.svg`) a `icon-entra-id.svg` (`image133.svg`) v architektonických diagramech na `S06` a `S15` (spolu s `icon-observability.svg` u pásu Foundry Traces na `S15`).
   - `icon-teams.svg` a `icon-outlook.svg` (`image117.svg`) u živých M365 signálů na `S12`.
   - `icon-agent-365.svg` (`image69.svg`), `icon-observability.svg` (`image168.svg`, `Dohled / Observe`), `icon-control-plane.svg` (`image154.svg`, `Správa / Govern`) a `icon-defender.svg` (`image129.svg`, `Zabezpečení / Secure`) na `S17`.
4. **Sjednocení autorských SVG ilustrací a datových grafů (`Slides 2, 5`):**
   - Všech 5 autorských scénických ilustrací (`scene-s01-zlin-halt.svg`, `scene-s02-k200-chain.svg`, `scene-s04-blind-cockpit.svg`, `scene-s09-m365-signals.svg`, `scene-s13-boardroom-ready.svg`) bylo převedeno do palety MS Ignite FY27 (`#050721`, `#132246`, `#2A446F`, `#ADE5F1`, `#8CE082`, Pathways akcenty) a zobrazeno v nativním poměru `16:9` bez ořezu.
   - Datové grafy (`S08`, `S09`, `S10`, `S11`, `S13`) používají odstupňovanou paletu MS Ignite (`--ig-step-1..5`, `--ig-bar-fill`, `--ig-bar-split`, `--ig-bar-muted`, `--ig-bar-over`, `--ig-line-solid`) bez kolize barev při přepnutí akcentu (`blue`, `green`, `red`, `yellow`) a s ověřenou čitelností v `Dark`, `Light` i `@media print`.

---

## 2. Výsledky automatizované a prezentační kontroly

| Kontrola | Příkaz / metoda | Výsledek |
|---|---|---|
| Jednotkové testy sady a bundlování CSS/aktiv | `PYTHONPATH=src python3 -m unittest` | **PASS** (včetně kontroly počtu slov `<= 65`, offline datových URI pro CSS `url(...)`, integritních hashů a neměnnosti faktu ze `scenario.toml`) |
| Kanonická validace faktů a dokumentů | `PYTHONPATH=src python3 -m miq_demo.validate` | **PASS** (`58 story facts + documents verified for DEMO_DATE=2026-11-26`) |
| Kanonické `<head>` assety `html-docs` | `node .../sync-head.js --check karel-microsoft-iq-prezentace.source.html` | **PASS** |
| Matice `html-docs` (`1440×900`, izolovaná kopie bez `assets/`) | `node .../validate.js /tmp/ignite2026/isolated_deck/karel-microsoft-iq-prezentace.html --viewport 1440x900` | **PASS — `1584/1584` kontrol** (`light/dark` × `blue/red/green/yellow`, `print slides: 17 page(s)`, offline, reduced motion, no-JS) |
| Matice `html-docs` (`1920×1080`, izolovaná kopie bez `assets/`) | `node .../validate.js /tmp/ignite2026/isolated_deck/karel-microsoft-iq-prezentace.html --viewport 1920x1080` | **PASS — `1584/1584` kontrol** |
| Průchod celou prezentací v prezentačním režimu (`1920×1080`, `offline: true`) | Playwright `walkthrough_and_shots.mjs` (`S01` → `S17` přes `ArrowRight` včetně 6 `.frag` kroků = `23` stavů) | **PASS** — `uniqueSlidesVisited = 17`, `--fit = 1` na všech 17 snímcích v `Dark` i `Light`, `0 px` horizontální/vertikální přetečení, `0` síťových požadavků, `0` chyb v konzoli, přehled `O` = `17` položek, `presenter-console.html` = `17` jednořádkových tlačítek v barvách MS Ignite (`rgb(5, 7, 33)`) |
| Nezávislá vizuální revize (Visual QA sub-agent + cyklus oprav a re-renderu) | Kontrola vyrenderovaných PNG `S01`–`S17` (`Dark` + `Light`) v samostatném kontextu, následná oprava a opětovné přerenderování | **PASS** — opraveno oříznutí pravé závorky na `S10`, zvýšen kontrast vedlejších sloupců grafů v `Dark` režimu (`S08`, `S11`, `S13`), uvolněn pravý svislý pruh Pathways na `S04` a `S16`, doplněno pilulkové pozadí počítadla `1 / 17`, sjednocena výška karet na `S09`/`S10`, vycentrovány krajní uzly osy na `S09` a sjednoceno pořadí ikon a kanálů na `S12` |

---

## 3. Transparentně přiznané odchylky, licenční hranice a provozní omezení

1. **Typografie na macOS (`Segoe UI` → systémový fallback `-apple-system` / `SF Pro`):**
   - `Ignite 2026 - Design Guide and Resources.pptx` předepisuje rodinu `Segoe UI` (`Segoe UI Semibold` pro nadpisy, `Segoe UI` pro text), avšak samotný `.pptx` žádné soubory písem neobsahuje (`ppt/fonts/` v archivu neexistuje) a na hostitelském macOS není `Segoe UI` nainstalováno. Licence Microsoft nedovoluje stahovat a vkládat proprietární `.woff2`/`.ttf` soubory `Segoe UI` z neautorizovaných zdrojů.
   - Zásobník `--font-sans` proto na prvních místech uvádí `"Segoe UI Variable Display", "Segoe UI Semibold", "Segoe UI"` (na Windows se vykreslí nativně v předepsaném písmu) a na macOS čistě přechází na `-apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif`. Empirický audit přes `canvas.measureText()` nad českou sadou `ěščřžýáíéúůďťň ĚŠČŘŽÝÁÍÉÚŮĎŤŇ` potvrdil `0` nulových šířek a plnou čitelnost diakritiky.
2. **Produktové ikony `Work IQ` a `Web IQ`:**
   - Katalog ikon v `Ignite 2026 - Design Guide and Resources.pptx` (`Slides 9–10`) obsahuje oficiální ikony `Fabric IQ` a `Foundry IQ`, ale neobsahuje ikony `Work IQ` ani `Web IQ`. V souladu se zadáním byly pro `Work IQ` a `Web IQ` zachovány autentické ikony extrahované z oficiálního `Microsoft IQ - Customer Pitch Deck (L200).PPTX` (`icon-work-iq.png`, `icon-web-iq.svg`) místo jejich nahrazování nesouvisejícími dekoracemi.
3. **Sladění paletového přepínače `html-docs` s identitou MS Ignite FY27:**
   - Runtime `html-docs` vyžaduje na `:root` zachování osmi palet (`light/dark` × `blue/red/green/yellow`). Proměnné MS Ignite FY27 jsou proto aplikovány na `.deck-stage`, čímž projekce vždy drží autentickou tmavou či světlou identitu MS Ignite FY27 (a při ruční změně akcentu se mění pouze doplňková proměnná `--accent` s kontrastem WCAG AA), přičemž validátor `validate.js` prochází na `1584/1584` kontrol.
4. **Licenční oddělení duševního vlastnictví Microsoftu (`ASSETS.md`):**
   - Všech 16 extrahovaných souborů v `assets/ignite/` i přebrané ikony/logo z L200 PPTX jsou v `ASSETS.md` explicitně vyňaty z repozitářové licence MIT a označeny jako materiály společnosti Microsoft určené výhradně pro doprovodnou prezentaci k Microsoft IQ / Agent 365. Zdrojový soubor z `~/Downloads` nebyl do repozitáře zkopírován.
5. **Mimo rozsah této vizuální revize:**
   - Snímek `S17` prezentuje **Microsoft Agent 365** výhradně jako navazující platformní vrstvu pro správu a zabezpečení agentního prostředí, nikoli jako součást nasazenou v demo tenantovi.
   - Živé ověření přípravného příkazu v cloudu (`#14`) a pořízení záložních nahrávek / generálky (`#19`) zůstávají samostatnými provozními úkoly mimo tuto prezentaci.
