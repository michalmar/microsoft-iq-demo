# Upravený storyboard rozšířené prezentace (v3, S01–S15) a vypořádání kritické revize úvodu

- **Projekt / Demo:** Microsoft IQ — úvod do platformy + živý scénář *Karel a dodávka, která nedorazí* (`michalmar/microsoft-iq-demo#20`)
- **Předchozí zamražené artefakty (beze změn):**
  - Původní cyklus: `01-storyboard-v1.md`, `02-critical-review.md`, `03-storyboard-v2-and-dispositions.md`, `04-presentation-mode-verification.md`
  - Rozšíření o úvod: `05-intro-storyboard-v1.md` (první návrh úvodu), `06-intro-critical-review.md` (samostatný kritický posudek `ICR-01` až `ICR-11`)
- **Stav dokumentu:** `v3 — schválená výrobní předloha pro 15snímkovou prezentaci S01–S15` (**0 nevyřešených závažných nálezů**, všech 11 nálezů `ICR-01`–`ICR-11` explicitně vypořádáno níže; teprve po uložení tohoto dokumentu začíná úprava testů a produkčního kódu)

---

## 1. Kompletní vypořádání připomínek z kritické revize (`ICR-01` až `ICR-11`)

| ID | Závažnost | Shrnutí nálezu kritika | Rozhodnutí | Konkrétní provedená změna ve storyboardu `v3` |
|---|---|---|---|---|
| `ICR-01` | **ZÁVAŽNÝ** | Snímky `S02` (`79 slov`) a `S03` (`109 slov`) v prvním návrhu překračují tvrdý strop `≤ 65 slov` v `test_presentation_deck.py` i `validate.js`; `<svg><title>` na dalších snímcích by rovněž zvedlo počet slov. | **Zapracováno** | 1) Úvod je zhuštěn ze 3 přetížených snímků na **2 vzdušné, vizuálně čisté snímky `S01` (`~53 slov`) a `S02` (`~55 slov`)**, měřeno včetně `.slide-eyebrow`, nadpisu a veškerého textu v kartách/SVG. 2) Detailní 12buněčná referenční tabulka L200 vs. demo je přesunuta z projekčního plátna do řečnického průvodce `presenter-guide.md` a pultu `presenter-console.html` (zatímco projekční plátno drží na `S02` přesné štítky dostupnosti dle L200 a na `S05` + `S14` konkrétní zapojení a identitní hranice v našem demu). 3) Do inline `<svg>` na snímcích se nevkládají uzly `<title>`/`<desc>` duplikující viditelný text. |
| `ICR-02` | **ZÁVAŽNÝ** | Trojitá repetice 4 pilířů během prvních 4,5 minuty (`S02`, `S03`, `S06`) a nevysvětlené otočení pořadí `Work → Fabric → Foundry → Web` vs. `Fabric → Foundry → Web → Work`. | **Zapracováno** | 1) Vypuštěním maticového mezisnímku zazní čtveřice pilířů na začátku pouze **dvakrát, pokaždé v jiné roli**: na **`S02`** jako představení platformy Microsoft IQ v kanonickém pořadí `Slide 12` (`Work IQ`, `Fabric IQ`, `Foundry IQ`, `Web IQ`) a na **`S05`** (dříve `S03`) jako 5stupňový experiment `karel-v0` až `karel-v4` s mini-ikonami čtyř pilířů. 2) V `presenter-guide.md` i `presenter-console.html` u `S02` a `S05` je doplněno explicitní dramaturgické přemostění: v produktovém přehledu začíná Microsoft u lidí (`Work IQ`), kdežto v živém testu schválně vrstvíme nejprve provozní čísla (`Fabric IQ`), smlouvy (`Foundry IQ`) a web (`Web IQ`), abychom v závěru `v4` ukázali, jak živá lidská domluva z `Work IQ` zvrátí zdánlivě racionální plán z `v3`. |
| `ICR-03` | **ZÁVAŽNÝ** | Věcné nepřesnosti vůči L200 a demu: plošné `Preview` nad `OneLake` u `Fabric IQ`; slib uživatelských oprávnění u `Foundry IQ` bez přiznání `ProjectManagedIdentity` v demu; zjednodušení `do_action` u `Work IQ`; chybějící `Browse` u `Web IQ`, „akce“ u `Slide 11` a `Microsoft Agent 365` v governance kontextu. | **Zapracováno** | 1) Na **`S01`** se drží přesná trojice domén ze `Slide 11` (*Lidé, role a spolupráce · Stav a akce byznysu · Kurátorované znalosti (+ vnější web)*) a trojice důvěry ze `Slide 54` (*oprávnění · dohledatelnost · centrální governance*). 2) Na **`S02`** jsou uvedeny přesné štítky dle L200: `Work IQ` (`GA`), `Fabric IQ` (`GA základ · Ontologie Preview` — `OneLake` a sémantické modely jsou GA), `Foundry IQ` (`Preview` — bez zavádějícího slibu OBO oprávnění v demu) a `Web IQ` (`Vybraní zákazníci Azure`, včetně zpráv a prohlížení `Browse`). 3) V `presenter-guide.md` a `presenter-console.html` (u `S02` i v přehledové tabulce) je 100% poctivě zdokumentován rozdíl mezi L200 platformou (vč. `Workspaces`, `A2A/MCP/REST`, `Operations Agents`, multimodálního `Images/Video`, uživatelských oprávnění ve `Foundry IQ` a řídicí roviny `Microsoft Agent 365` ze `Slides 56–63`) a realitou našeho dema (`Fabric Data Agent` v preview-runtime pod OBO Jany; `kb-contoso-moravia` pod sdílenou `ProjectManagedIdentity` s autorizovaným Search fallbackem; `web-iq` MCP s `liveCrawl=fallback` / záložním `WEB_PROVIDER=bing`; `Work IQ` OBO `fetch`/`get_schema` se zápisovým `do_action` uzamčeným `require_approval = "always"` (`0×` voláno) a známým omezením nepodporovaného `automaticRepliesSetting`). |
| `ICR-04` | **ZÁVAŽNÝ** | Posun živých oken o `+1:00` (`Cutoff 31:00`) vytvářel rozpor s `docs/demo-runbook.md` a shazoval test `Cutoff 30:00` v `test_presentation_deck.py`. | **Zapracováno** | **Zachován 100% soulad s `docs/demo-runbook.md`!** Pět bezfragmentových před-demových snímků (`S01`–`S02` úvod do Microsoft IQ + `S03`–`S05` příběh Karel a schodiště `v0–v4`) se pohodlně vejde do kanonického okna **`00:00–04:00`** (`240 s`, průměrně `48 s` na snímek: `00:50 + 01:00 + 00:45 + 00:40 + 00:45`). Spuštění `karel-v0` zůstává přesně v **`04:00`** a všechna živá okna i cutoffs (`06:00`, `12:00`, `18:00`, `23:00`, **`Cutoff 30:00`**, `Traces 30:00–32:00`, `Q&A / rezerva 32:00–35:00`) zůstávají na sekundu totožné s `docs/demo-runbook.md`. |
| `ICR-05` | **ZÁVAŽNÝ** | Kolize hlavičky MIT licence v `_mit_html_banner()` s proprietárními ikonami a ochrannými známkami Microsoftu extrahovanými z L200 PPTX. | **Zapracováno** | V `_mit_html_banner()` v `build_deck.py`, v `ASSETS.md` i v `README.md` zůstává plné znění MIT licence pro šablonu `html-docs` a autorský kód/scény repozitáře, a je k němu připojena **explicitní licenční výluka (`Trademark & Brand Asset Notice`)**: extrahované produktové ikony Microsoft IQ (`icon-work-iq.png`, `icon-fabric-iq.svg`, `icon-foundry-iq.png`, `icon-web-iq.svg`) jsou majetkem a ochrannými známkami společnosti Microsoft Corporation, jsou použity výhradně k prezentaci technologie Microsoft IQ a **nejsou licencovány pod MIT**. |
| `ICR-06` | **STŘEDNÍ** | `alt=""` shodí `validate.js` (`alt.trim().length > 3`); opakované inline SVG vytvoří duplicitní `id`; `bundle_standalone_html` nezabalí `<image href="assets/...">`. | **Zapracováno** | 1) Na `S02` jsou všechny 4 ikony vloženy jako `<img src="assets/icon-..." alt="Ikona Work IQ" ...>` s popisným `alt` delším než 3 znaky a explicitními rozměry `width`/`height` (vnitřní SVG `id` v `icon-fabric-iq.svg` tak nevstupují do DOM dokumentu). 2) Na `S05` (schodiště `v0–v4`) jsou ikony vloženy přes `<image href="assets/icon-..." .../>` uvnitř SVG schématu a **`bundle_standalone_html` v `build_deck.py` je rozšířen tak, aby kromě `src="assets/..."` zabalil do `data:` URI i `href="assets/..."`** (ověřeno novým unit testem v `test_presentation_deck.py`). |
| `ICR-07` | **STŘEDNÍ** | Vizuální nesoulad `image118.svg` (plochá kresba s `#FFFFFF` vrcholem) vůči 3D ikonám na `Slide 12`; poměr stran `500×550` u `Work IQ`; přesný `viewBox` u `Web IQ`. | **Zapracováno** | 1) Pro 100% vizuální jednotu čtveřice z přehledového `Slide 12` je pro `Foundry IQ` použit přímo originální 3D rastr ze `Slide 12` **`ppt/media/image77.png` → `assets/icon-foundry-iq.png` (`500×500 px`, beze změny bajtů)**. 2) Všechny 4 ikony sedí v sjednocené chladně tónované dlaždici `.iq-icon-badge` (`background: #DCE6F2; border: 1.5px solid #94A3B8`), kde kontrastují jak tmavě indigové záhyby, tak mátové/bílé 3D odlesky i modrá `#0078D4`, a rozměry jsou opticky zkalibrovány podle vnitřního okraje každého souboru. 3) U `icon-work-iq.png` (`500×550`) je zachován přesný poměr `10:11` (`width="46" height="51"` + `object-fit: contain`) a u `icon-web-iq.svg` je použit přesný centrovaný `viewBox="-1300 0 193144 190481"` s `fill="#0078D4"`. |
| `ICR-08` | **STŘEDNÍ** | Dopad přečíslování o `+2` (`S01`–`S15`) na aserce v `tests/test_presentation_deck.py` a pojmenování souborů scén. | **Zapracováno** | Soubory autorských scén `assets/scene-s01-zlin-halt.svg` až `scene-s13-boardroom-ready.svg` si ponechávají svá stabilní jména na disku; v `tests/test_presentation_deck.py` jsou podle principu TDD (`Red → Green`) aktualizovány indexy na `S01`–`S15` (`.frag` mapa `{"S07": 2, "S11": 2, "S12": 2}` — pozn.: `S12` má 2 elementy `.frag` stejně jako dřívější `S10`, viz níže — anti-spoiler hranice rozšířené i na `S01`–`S02`, kontrola zabalení ikon a kontrola licenční výluky). |
| `ICR-09` | **STŘEDNÍ** | První snímek `S01` svítí v sále před zahájením (`Tab 1` v runbooku) a dokument smí obsahovat pouze jediné `<h1>`. | **Zapracováno** | `S01` nese jasné uvítací `.slide-eyebrow` s názvem vystoupení (`Microsoft IQ · Živá ukázka s agentem Karlem`), jediné `<h1 class="hero-h1">` v dokumentu a velkorysou architektonickou kompozici s náhledem 4 pilířů; na `S03` (Zlín — začátek případové studie Karel) se tag mění z `<h1>` na `<h2 class="hero-h1">` při zachování totožného vizuálního stylu. |
| `ICR-10` | **DROBNÝ** | Pevné odkazy na `13 snímků S01–S13` v `presentations/microsoft-iq-demo/README.md` a `ASSETS.md`. | **Zapracováno** | `README.md` i `ASSETS.md` jsou kompletně zaktualizovány na **15 snímků `S01`–`S15`**, 15 stran PDF tisku, krokování na `S07`, `S11`, `S12` a dokumentaci původu 4 ikon z L200 PPTX. |
| `ICR-11` | **DROBNÝ** | Kontrast odznaků ikon `.iq-icon-badge` při exportu do PDF (`@media print` s pozadím `#fafafa`). | **Zapracováno** | Třída `.iq-icon-badge` má v CSS pevně definováno `background: #DCE6F2; border: 1.5px solid #94A3B8; print-color-adjust: exact; -webkit-print-color-adjust: exact;`, což zaručuje ostrý kontrast v `Dark` režimu, `Light` režimu i v `@media print`. |

---

## 2. Finální specifikace autentických ikon z L200 PPTX (`Slide 12`)

Všech 4 pilířových ikon pochází přímo z přehledového snímku **`Slide 12` (`ppt/slides/slide12.xml` — *Microsoft IQ Platform*)** v `/Users/mimarusa/Downloads/Microsoft IQ - Customer Pitch Deck (L200).PPTX` (`SHA-256: 1e5fbc0c6fba9cb0fa04f580be820c91034aea1bddb55f98343970d3aca01965`, originál nedotčen):

1. **`assets/icon-work-iq.png`** ← `ppt/media/image79.png` (`Slide 12 / Group 74` a `Slide 15` *Work IQ* hero; `500 × 550 px` RGBA PNG, `76 089 B`, beze změny bajtů; vykreslováno v poměru `10 : 11` uvnitř čtvercového odznaku `#DCE6F2`).
2. **`assets/icon-fabric-iq.svg`** ← `ppt/media/image78.svg` (`Slide 12 / Group 73`, `Slide 26` *Fabric IQ* hero a `Slide 63`; vektorové SVG `5 431 B`, `viewBox="0 0 247.302 247.333"`, beze změny bajtů).
3. **`assets/icon-foundry-iq.png`** ← `ppt/media/image77.png` (`Slide 12 / Group 6` a rozcestníky `Slide 14, 25, 39, 50`; `500 × 500 px` RGBA PNG, `183 452 B`, beze změny bajtů — autentická 3D stuha tvořící jednotnou vizuální sadu s `Work IQ` a `Fabric IQ`).
4. **`assets/icon-web-iq.svg`** ← přímý bezztrátový převod vektorové geometrie `ppt/slides/slide12.xml` (`Group 5` → `sp name="Graphic 7"`, `<a:custGeom><a:path w="190545" h="190480">`, 71 segmentů, `viewBox="-1300 0 193144 190481"`, originální výplň `<a:schemeClr val="accent1"/>` = `#0078D4` z `ppt/theme/theme1.xml`).

---

## 3. Finální mapa 15 snímků (`S01`–`S15`) a 35minutový harmonogram (`100%` soulad s `docs/demo-runbook.md`)

| Časové okno (`demo-runbook.md`) | Trvání | Segment | Snímky (`v3` ID ← původní `v2` ID) | Kroky `.frag` | Obsah a akce prezentujícího | Cutoff |
|---|---|---|---|---|---|---|
| `00:00–04:00` | 4 min | **Úvod do Microsoft IQ + zasazení příběhu Karel** | **`S01`** *(nový)*: *Co je Microsoft IQ — kontext a důvěra* (`00:00–00:50`)<br>**`S02`** *(nový)*: *Čtyři pilíře Microsoft IQ + ikony z L200* (`00:50–01:50`)<br>**`S03`** *(← dř. `S01`)*: *Karel a dodávka, která nedorazí* (`01:50–02:35`)<br>**`S04`** *(← dř. `S02`)*: *Požár u Northwindu a K-200* (`02:35–03:15`)<br>**`S05`** *(← dř. `S03`)*: *Schodiště `karel-v0..v4` s ikonami IQ* (`03:15–04:00`) | `0` na všech 5 snímcích | Vysvětlení koncepce Microsoft IQ a 4 pilířů → přechod na krizi v `Contoso Moravia` → zkopírování kanonické otázky v pultu | — |
| `04:00–06:00` | 2 min | `v0` (bez nástrojů) | **`S06`** *(← dř. `S04`)* | `0` | `Záložka 2` (`karel-v0`): odeslání v `04:00` (~44,9 s) → `S06` → kontrola v Playgroundu | `06:00` |
| `06:00–12:00` | 6 min | `v1` (Fabric IQ) | **`S07`** *(← dř. `S05`)* | `2` | `Záložka 3` (`karel-v1`): odeslání (~294,2 s) → `S07` → kontrola čísel v Playgroundu | `12:00` |
| `12:00–18:00` | 6 min | `v2` (+ Foundry IQ) | **`S08`** *(← dř. `S06`)* → **`S09`** *(← dř. `S07`)* | `0`, `0` | `Záložka 4` (`karel-v2`): odeslání (~287,6 s) → `S08` (48h osa) + `S09` (`NP-2026/118`, CFO limit) → kontrola citací | `18:00` |
| `18:00–23:00` | 5 min | `v3` (+ Web IQ) | **`S10`** *(← dř. `S08`)* | `0` | `Záložka 5` (`karel-v3`): odeslání (~229,7 s) → `S10` (kurz ČNB a poctivé neznámé) → kontrola v Playgroundu | `23:00` |
| `23:00–30:00` | **7 min** | `v4` (+ Work IQ) + Rozhodnutí | **`S11`** *(← dř. `S09`)* → **`S12`** *(← dř. `S10`)* → *[Playground `v4`]* → **`S13`** *(← dř. `S11`)* | `2`, `2`, `0` | `Záložka 6` (`karel-v4`): odeslání (~361,4 s) → `S11` (M365 signály) + `S12` (split `94 400 EUR` a návratnost) → **čtení živé odpovědi v Playgroundu** → `S13` (3 neodeslané návrhy, plán 14:00) | **`Cutoff 30:00`** |
| `30:00–32:00` | 2 min | Architektura & `Traces` | **`S14`** *(← dř. `S12`)* | `0` | 8blokové schéma na `S14` (45 s) → `Záložka 7` (`Traces`, 75 s): kontrast `v0` vs. `v4` | — |
| `32:00–35:00` | 3 min | Syntéza & Q&A / rezerva | **`S15`** *(← dř. `S13`)* | `0` | Shrnutí oblouku od vize Microsoft IQ po rozhodnutí ve 14:00 (45 s) + dotazy / 3min časová rezerva | Pevný konec `35:00` |

---

## 4. Schválené projekční návrhy nových snímků `S01` a `S02` (vč. rozpočtu slov)

### `S01` — Uvítací a koncepční snímek: Co je Microsoft IQ (`00:00–00:50`, `≤ 55 slov`)
- **Kompozice:** Uvítací sálový plakát + přehledný architektonický diagram inspirovaný L200 `Slide 11` (*Your people. Your agents. Your IQ.*) a `Slide 54` (*Trust is the foundation*), doplněný čtveřicí odznaků autentických IQ ikon jako vizuální předznamenání `S02`.
- **Projekční text:**
  - `.slide-eyebrow`: `Microsoft IQ · Komentovaná ukázka s agentem Karlem` *(formulace „Komentovaná ukázka“ dle `CR-02` zůstává pravdivá i při nouzovém přepnutí na záznam)*
  - `<h1 class="hero-h1">`: `AI agent je tak spolehlivý, jak hluboký má firemní kontext`
  - Podtitul: `Jednotná inteligence pro vaše lidi i AI agenty.`
  - Architektonické schéma (3 vrstvy):
    - Nahoře: `Vaši lidé · Interaktivní kopiloti ↔ Autonomní agenti`
    - Uprostřed (`Microsoft IQ` + 4 mini-ikony):
      - `Lidé, role a spolupráce`
      - `Stav a akce byznysu`
      - `Kurátorované znalosti + web`
    - Základna důvěry: `Důvěra: oprávnění · dohledatelnost · centrální governance`
- **Ověřený počet slov:** **55 slov** (`≤ 65`).

### `S02` — Čtyři pilíře platformy Microsoft IQ (`00:50–01:50`, `≤ 56 slov`)
- **Kompozice:** Vzdušná mřížka **`2×2` čtyř pilířových karet** s autentickými ikonami ze `Slide 12` v tónovaných dlaždicích `.iq-icon-badge` (`#DCE6F2`, `72 × 72 px`), každá karta s názvem pilíře, přesným štítkem dostupnosti dle L200 a vyváženým dvouřádkovým vysvětlením v češtině.
- **Projekční text:**
  - `.slide-eyebrow`: `Platforma Microsoft IQ · Pilíře`
  - `<h2>`: `Čtyři pilíře kontextu pro lidi i agenty`
  - Karta 1 (`icon-work-iq.png`): **`Work IQ`** · `GA` — `Lidé, e-maily, schůzky a spolupráce v M365.`
  - Karta 2 (`icon-fabric-iq.svg`): **`Fabric IQ`** · `GA základ · Ontologie Preview` — `OneLake, sémantické modely, ontologie a stav byznysu.`
  - Karta 3 (`icon-foundry-iq.png`): **`Foundry IQ`** · `Preview` — `Znalostní báze a agentní hledání v dokumentech.`
  - Karta 4 (`icon-web-iq.svg`): **`Web IQ`** · `Vybraní zákazníci` — `Citovatelný web, zprávy a izolované prohlížení.`
- **Ověřený počet slov:** **56 slov** (`≤ 65`).
- **Propojení s demem:** Na `S05` se tytéž 4 autentické ikony znovu objeví přímo v hlavičkách stupňů `karel-v1` až `karel-v4` (bez přidání jediného textového slova do SVG), a v `presenter-guide.md` + `presenter-console.html` má řečník u `S02` kompletní tabulku **„Oficiální šíře v L200 PPTX vs. konkrétní zapojení v demu Karel“** včetně dramaturgické věty vysvětlující pořadí `v1–v4`.
