# Koncové ověření rozšířené 15snímkové prezentace (`08-extended-presentation-verification.md`)

- **Ověřovaný výstup:** `presentations/microsoft-iq-demo/karel-microsoft-iq-prezentace.html` (samonosný single-file HTML5 deck `S01`–`S15`), `karel-microsoft-iq-prezentace.source.html` (zdroj s oddělenými `assets/`), `presenter-guide.md` a `presenter-console.html` (řečnický pult `S01`–`S15`)
- **Referenční podklad:** upravený storyboard [`07-storyboard-v3-and-dispositions.md`](07-storyboard-v3-and-dispositions.md) + primární zdroj `/Users/mimarusa/Downloads/Microsoft IQ - Customer Pitch Deck (L200).PPTX` (`SHA-256: 1e5fbc0c6fba9cb0fa04f580be820c91034aea1bddb55f98343970d3aca01965`, beze změny) + kanonický model `src/miq_demo/scenario.toml` + `docs/demo-runbook.md`
- **Prostředí ověření:** lokální prohlížeč Chromium (`Playwright Chromium 1248`, macOS arm64) přes protokol `file://` v plně offline režimu (`context.setOffline(true)`)

---

## 1. Shrnutí automatizovaných a vizuálních kontrol

1. **Izolovaný test samonosnosti (`single-file offline`):**
   Soubor `karel-microsoft-iq-prezentace.html` (`1505,2 KB`, včetně inline base64 originálních ikon Microsoft IQ) byl zkopírován do izolovaného adresáře `/tmp/miq-isolated/` **bez** složky `assets/` a otevřen v offline režimu přes `file://`.
   - Výsledek `html-docs/assets/validate.js` na izolovaném `karel-microsoft-iq-prezentace.html` i zdrojovém `karel-microsoft-iq-prezentace.source.html` (+ `sync-head.js --check`): **`1438 / 1438` kontrol `PASS`** (0 síťových požadavků, 0 chyb a varování v konzoli, všech 8 kombinací `light/dark × blue/red/green/yellow`, zpětná kompatibilita `orange`, `prefers-reduced-motion: reduce`, čitelnost bez JavaScriptu, tiskových 15 stran `@media print`).
2. **Kontrola rozlišení `1920 × 1080`, `1440 × 900` a `1440 × 820` v obou motivech (`Dark` i `Light`):**
   - Všech 15 snímků `S01`–`S15` prošlo kontrolou rozměrů v 6 kombinacích (`3 rozlišení × 2 motivy` = `90` kontrol snímků): **0 horizontálních i vertikálních přeteků** (`scrollHeight <= clientHeight + 1`, `scrollWidth <= clientWidth + 1`), na všech 15 snímcích v `1920×1080` platí `--fit = 1`, žádná rozbitá `<img>` ani `<svg><image>` ikona (`0` chybných obrázků) a počet slov každého snímku leží pod stropem `<= 65` slov (`44` až `65` slov).
3. **Interakce, navigace, animace a tisk v prezentačním režimu:**
   - Ověřen kompletní průchod klávesou `→` od `S01` do `S15` (**21 kroků**: 15 snímků + 6 postupných odhalení `.frag` na `S07`, `S11`, `S12`; `S01`–`S06` mají `0` `.frag` kroků), návrat klávesou `Home` na `S01`, přepínač `Animations` (`klávesa A`), mřížka přehledu klávesou `O` (`15` položek), přepnutí `Dark` / `Light` a `@media print` (`15/15` viditelných stran, zachování světlého pozadí odznaků ikon `rgb(220, 230, 242)` = `#DCE6F2` díky `print-color-adjust: exact`).
   - Ověřen doprovodný `presenter-console.html` (`file://` offline): `15` tlačítek `S01 · Co je IQ (00:00–00:50)` až `S15 · Závěr / Q&A (32:00–35:00)`, 35minutový časovač (`00:00 / 35:00`), kopírování kanonické otázky a čitelná šířka řádku poznámek (`max-width: 66ch`).
4. **Cílená kontrola zdrojových tvrzení z L200 PPTX a hranic dema (`tests/test_presentation_deck.py`):**
   - Ověřen otisk nezměněného souboru `/Users/mimarusa/Downloads/Microsoft IQ - Customer Pitch Deck (L200).PPTX` (`SHA-256: 1e5fbc0c6fba9cb0fa04f580be820c91034aea1bddb55f98343970d3aca01965`).
   - Ověřen přesný původ všech 4 ikon ze `Slide 12` (`ppt/slides/slide12.xml` + `ppt/slides/_rels/slide12.xml.rels`):
     - `icon-work-iq.png` ← `ppt/media/image79.png` (`rId5`, `500 × 550 px`, poměr `10:11` zachován na `S01`, `S02`, `S05`, `S14`),
     - `icon-fabric-iq.svg` ← `ppt/media/image78.svg` (`rId4`, `viewBox="0 0 247.302 247.333"`),
     - `icon-foundry-iq.png` ← `ppt/media/image77.png` (`rId3`, `500 × 500 px`),
     - `icon-web-iq.svg` ← nativní vektor DrawingML `Graphic 7` (`<a:custGeom>`, `#0078D4`) přímo v `ppt/slides/slide12.xml` (`lines 193–226`; `image76.png` v téže složce je odlišná kruhová síť ze `Slide 11`, proto nebyla zaměněna).
   - Ověřena shoda stavů zralosti s L200 deckem: `Work IQ` = `GA` (`Slide 15, 18, 23`), `Fabric IQ` = `GA základ · Ontologie Preview` (`Slide 28–30, 34` — GA jsou základy OneLake a sémantické modely, ontologie je v *Public preview*, žádné přehnané plošné „Fabric IQ GA“), `Foundry IQ` = `Preview` (`Slide 40–45`), `Web IQ` = `Vybraní zákazníci` (*Available for select Azure Customers*, `Slide 51–52`), bez neověřených marketingových procent ze zákaznických citací a s jasným rozlišením šíře L200 platformy (vč. Microsoft Agent 365) od toho, co reálně běží v demu Karel (`presenter-guide.md`, sekce 2, a sbalitelná karta v `presenter-console.html`).

---

## 2. Kusovní průchod všech 15 snímků (`S01`–`S15`) proti storyboardu `v3` a 35min plánu (`docs/demo-runbook.md`)

| ID | Časové okno (`runbook`) | Rozvržení a vizuální prvek | Kroky `.frag` | Slov | Přechod / akce | Vizuální kontrola (`1920×1080` Dark + Light) |
|---|---|---|---:|---:|---|---|
| `S01` | `00:00–00:50` | Konceptuální schéma vrstvy Microsoft IQ (`Vaši lidé · Interaktivní kopiloti ↔ Autonomní agenti` → `Microsoft IQ` se 4 originálními ikonami v `#DCE6F2` odznacích → 3 domény → pás `Důvěra`) | 0 | 55 | Úvodní obrazovka před příchodem publika (`Tab 1`) | Čistá vertikální hierarchie s propojovacími linkami, ostré ikony v Dark i Light motivu |
| `S02` | `00:50–01:50` | Mřížka `2 × 2` pilířů `Work IQ`, `Fabric IQ`, `Foundry IQ`, `Web IQ` s originálními ikonami ze `Slide 12` L200 decku a přesnými štítky dostupnosti (`GA základ · Ontologie Preview`) | 0 | 56 | Přehled 4 pilířů, přechod z platformy do příběhu | Vyvážená optická velikost všech 4 ikon, rovnoměrné 2řádkové popisky karet, kontrastní štítky stavů |
| `S03` | `01:50–02:35` | `composition--hero` + `scene-s01-zlin-halt.svg` + kanonický dotaz v `.callout--verdict` | 0 | 48 | Otevření případové studie Karel (`Contoso Moravia`) | Čárkovaný obrys chybějícího konektoru K-200 čistě vpravo mimo měděné piny patice, čisté zalomení nadpisu |
| `S04` | `02:35–03:15` | `composition--split` + 3 kroky závislosti + `scene-s02-k200-chain.svg` (`K-200 → CM-100 → Fabrikam`) | 0 | 50 | Vysvětlení výpadku `21 dní` a porady `14:00` | Nulový únik čísel skladu/smluv, čisté okraje ilustrace |
| `S05` | `03:15–04:00` | Lišta identity Jany Králové + stupňovitý SVG žebřík `karel-v0` až `karel-v4` s originálními ikonami v rozích sloupců `v1`–`v4` | 0 | 57 | Kopírování dotazu → **Tab 2 (`karel-v0`)** přesně v `04:00` | Rohové odznaky `#DCE6F2` sedí čistě uvnitř karet v Dark i Light motivu |
| `S06` | `04:00–06:00` | `composition--split` + citace poctivé slepoty z `Run 12` + `scene-s04-blind-cockpit.svg` | 0 | 44 | Po `v0` (`~44,9 s`) přepnutí na **Tab 3 (`karel-v1`)** | Citace i odrážky čitelné bez přeteku |
| `S07` | `06:00–12:00` | Horizontální sloupcový SVG graf 6 ohrožených zakázek (`21,62M Kč`, `#4711 = 8,90M`) + 2 karty v `EUR` | 2 | 65 | Po `v1` (`~294,2 s`) → **Tab 4 (`karel-v2`)** | Rozlišeno *ohrožené zakázky (nikoli ztráta)* a manko `9 600 ks` |
| `S08` | `12:00–15:00` | `v2` (1/2): SVG časová osa lhůt `25.11. 22:14 → 26.11. 22:14 (24h) → 27.11. 22:14 (48h)` + pokuta `#4711` | 0 | 62 | První polovina čekání na `karel-v2` | Penále výhradně pro `#4711` (`44 500 Kč/den`, strop `890 000 Kč`) |
| `S09` | `15:00–18:00` | `v2` (2/2): SVG rozklad dávky `9 600 + 400 = 10 000 ks` (`92 000 EUR`) + práh CFO `> 2M Kč` + souhlas Fabrikamu pro Litware | 0 | 57 | Po `v2` (`~287,6 s`) → **Tab 5 (`karel-v3`)** | Čisté odlišení manka `9 600` od ceníkové dávky `10 000 ks` |
| `S10` | `18:00–23:00` | `v3` (Web IQ): SVG prahové měřidlo `92 000 EUR` vs. `2M Kč` (ČNB `11. 11. 2026: 24,380 Kč/EUR` → `2 242 960 Kč`) + `D55` + neověřené počasí | 0 | 63 | Po `v3` (`~229,7 s`) → **Tab 6 (`karel-v4`)** | Historické datum kurzu i neověřené počasí poctivě uvedeny |
| `S11` | `23:00–25:30` | `v4` (1/2): `composition--split` + 3 karty signálů z M365 + `scene-s09-m365-signals.svg` | 2 | 59 | První část 7min okna `karel-v4` (`Cutoff 30:00`) | Strop `6 000 ks`, dovolená Martiny (`do 4. 12. 2026`, Pavel) a Klausův e-mail gradují přes `.frag` |
| `S12` | `25:30–29:15` | `v4` (2/2): Oddělené SVG grafy `Kapacita (ks)` a `Náklady (EUR)` (`94 400 EUR`, ČNB `24,380 Kč/EUR` → `2 301 472 Kč`, ROI `+58 512 Kč` = `1,3 dne`) | 2 | 64 | Ukázka živé odpovědi `karel-v4` v **Tab 6** | Žádné míchání jednotek v jedné ose, čitelné v obou motivech |
| `S13` | `29:15–30:00` | SVG schéma brány `karel-v4 (do_action: 0×) → Schválení Jana Králová → 3 návrhy textů` + 4krokový plán na `14:00` | 0 | 61 | Přepnutí na **Tab 7 (`Traces`)** | Jasně uvedeno `0× zápis do M365` a `3 neodeslané návrhy` |
| `S14` | `30:00–32:00` | 8uzlové architektonické schéma (`Jana Králová` → `karel-v0..v4` → 4 konektory s originálními ikonami a modely identit + `Foundry Traces`) | 0 | 60 | 75s kontrast `v0` vs. `v4` v **Tab 7 (`Traces`)** | Štědrá mezera mezi sloupci `Nástroj` a `Identita`, ikony v `#DCE6F2` odznacích |
| `S15` | `32:00–35:00` | `composition--hero` + `scene-s13-boardroom-ready.svg` + shrnutí oblouku `v0 → v1–v2 → v3–v4` | 0 | 47 | Závěr a 3min rezerva na dotazy (`32:00–35:00`) | Silné vizuální uzavření prezentace v obou motivech |

**Kontrola rozpočtu 35 minut:** Úvodní trojice `S01` (`50 s`) + `S02` (`60 s`) + `S03`–`S05` (`2 min 10 s`) přesně vyplňuje úvodní blok **`00:00–04:00`** v `docs/demo-runbook.md`, takže živé spuštění `karel-v0` startuje beze změny v `04:00` a celý 35minutový harmonogram včetně čekání na API a 3minutové rezervy zůstává nedotčen.

---

## 3. Závady odhalené při nezávislé vizuální kontrole (`fresh-eyes QA`) a jejich oprava

Po prvním vygenerování snímků `S01`–`S15` provedl nezávislý subagent (`explore`, `gemini-4-carbon`, `high`) kritickou vizuální revizi vyrenderovaných PNG snímků v `1920×1080` (`Dark` i `Light`) a řečnického pultu. Nalezené nedostatky byly opraveny a znovu vizuálně ověřeny:

1. **Optické vyvážení 4 originálních ikon a kontrast odznaků:** `icon-foundry-iq.png` (`500×500`) má uvnitř plátna průhledný okraj, zatímco `icon-web-iq.svg` vyplňuje `viewBox` až k hraně; původní pozadí odznaků `#E9EFF7` mělo navíc v režimu `Light` slabší oddělení od světlé karty a od mátové špičky Fabric IQ (`#25FFD4`). Pozadí odznaků bylo sjednoceno na `#DCE6F2` s rámečkem `1.5px solid #94A3B8` a rozměry ikon byly opticky zkalibrovány (`46×51`, `50×50`, `58×58`, `40×40` na `S02`; úměrně na `S01`, `S05`, `S14`) při zachování poměru `10:11` u Work IQ.
2. **Vertikální rytmus na `S01`, `S02` a `S14` a rozestup sloupců na `S14`:** Na `S01` byly doplněny svislé architektonické propojky mezi vrstvami, na `S02` sjednoceno zalomení popisků všech 4 karet na 2 řádky a zvýšen kontrast `.iq-status-pill`, na `S14` rozšířeny boxy konektorů a mezera mezi `web (web-iq)` a `Keyed MCP` z `~4 px` na `~60 px`.
3. **Překryv čárkovaného obrysu na `S03` (`scene-s01-zlin-halt.svg`):** Žlutý čárkovaný rovnoběžník chybějícího konektoru zasahoval přes pravé měděné piny patice K-200; posunut na `translate(212,68)` čistě vpravo mimo patici a upraveno nedělitelné zalomení nadpisové linky na `S03`.
4. **Šířka řádku a zarovnání v `presenter-console.html`:** Doplněny stručné štítky snímků v levé navigaci (`S01 · Co je IQ`, `S02 · 4 pilíře IQ`, …), sjednocena šířka `header` i `.layout` (`max-width: 1120px; margin: 0 auto`) a omezena délka řádku poznámek třídou `.measure` (`max-width: 66ch`). Opakovaná kontrola vyrenderovaných PNG potvrdila stav **`PASS`** bez regresí.

---

## 4. Hranice ověření a známá provozní omezení mimo tento úkol

- **Co bylo skutečně ověřeno:** Vykreslení a interaktivita celé 15snímkové prezentace a řečnického pultu ve skutečném prohlížeči Chromium (`1920×1080`, `1440×900` a `1440×820`, Dark/Light motivy, offline `file://` režim z izolované složky, krokování `.frag`, přehled `O`, 15stránkový `@media print` rozvrh), neměnnost zdrojového L200 PPTX i zamražených artefaktů `01`–`06` a programová shoda dat s `src/miq_demo/scenario.toml`.
- **Co ověřeno nebylo / navazující provozní kroky mimo `#20`:**
  - Nebyla prováděna fyzická projekce na sálovém projektoru v konferenční místnosti (pro světlé sály je připraven a otestován kontrastní motiv `Light`).
  - Nebyla spouštěna žádná živá volání cloudových modelů ani změny v tenantu Microsoft 365 / Foundry / Fabric.
  - Živé ověření přípravného příkazu `PYTHONPATH=src python3 -m miq_demo.demo_day --date 2026-11-26 --execute --scale F8 --background` proti tenantu (`#14`, kód je na `main`) a pořízení záložních video nahrávek + plná generálka (`#19`) zůstávají samostatnými navazujícími kroky před ostrým vystoupením.
