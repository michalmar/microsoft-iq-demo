# Schválený storyboard `v5` a vypořádání kritiky `MIQ-20-CRITIQUE-TITLE-V1` (17 snímků `S01`–`S17`)

- **ID artefaktu:** `MIQ-20-STORYBOARD-V5`
- **Stav:** Schválená předloha pro produkční implementaci `S01`–`S17` (všech 8 zjištění `TCR-01` až `TCR-08` plně zapracováno; nula otevřených závažných zjištění; předchozí artefakty `01`–`14` zůstávají beze změny)

---

## 1. Explicitní vypořádání všech zjištění nezávislé kritiky (`TCR-01` až `TCR-08`)

| ID | Závažnost | Stav | Konkrétní zapracování do produkčního generátoru `build_deck.py`, testů a dokumentace |
|---|---|---|---|
| `TCR-01` | **Závažné** | **Přijato** | Referenční `assets/logo-microsoft.svg` používá čisté vektorové `<rect>`/`<path>` bez XML prologu a s `fill="var(--text, #737373)"` pro nápis `Microsoft`. Na `S01` se v `render_source_html()` vkládá jako **inline `<svg class="ms-logo" role="img" aria-label="Microsoft">`** přímo do DOMu snímku (nikoli přes `<img>`), takže dědí `var(--text)` na tmavém (`#131314`), světlém (`#f8f9fb`) i tiskovém (`#fafafa`) plátně, a čtyři čtverce symbolu mají `print-color-adjust: exact; -webkit-print-color-adjust: exact;`. |
| `TCR-02` | **Závažné** | **Přijato** | Na `S01` je potlačen automatický pruh `.slide--title#S01::before { content: none; }`, specificita nadpisu je nastavena na `.slide--title h1.cover-h1` (`font-size: 62px; line-height: 1.08; font-weight: 720; letter-spacing: -0.028em; margin: 0`), podtitul `.cover-iq-sub` má explicitní `display: block; margin-top: 18px; font-size: 27px; font-weight: 500; line-height: 1.3; letter-spacing: -0.01em; color: var(--text-muted)`, řádek `.cover-event` má `font-size: 20px` (`>= 18px`, bez `text-transform: uppercase`) a obsah snímku sedí v `.slide-body.cover-layout` (`display: flex; flex-direction: column; justify-content: space-between`). |
| `TCR-03` | **Závažné** | **Přijato** | Na `S17` se `.slide-eyebrow` zkracuje z `Cílová řídicí rovina Agent 365` na **`Cílová řídicí rovina`** (`3` slova místo `5`), čímž odpadá zdvojení nad `<h2>Agent 365 - od jednoho agenta k řízenému prostředí</h2>` a počet slov na `S17` klesá na bezpečných **`63 / 65`**. Velikost písma `<h2>` na `S17` je stanovena na pevných **`37px`**, takže 50znakový nadpis zůstává na **1 řádku** ve všech 8 paletách i v `@media print` (`--fit: 1`). |
| `TCR-04` | **Závažné** | **Přijato** | V `build_deck.py` jsou aktualizovány všechny interní odkazy v `_slide_presenter_notes()`, `_l200_vs_demo_rows()` (`S16` → `S17`), `render_presenter_guide()` (`17 snímků: S01 titulní snímek + S02–S03 úvod do Microsoft IQ + S04–S16 příběh Karel + S17 závěrečná platformní rovina Microsoft Agent 365`, `.frag` na `S08, S12, S13`), `_mit_html_banner()` (nový název + výluka pro `assets/logo-microsoft.svg`), `<title>`, `<meta name="description">`, `presenter-console.html`, `README.md` i `ASSETS.md`. |
| `TCR-05` | **Závažné** | **Přijato** | V `tests/test_presentation_deck.py` se posouvají anti-leak meze o `+1` (`S01`–`S07`, `S01`–`S08`, `S01`–`S10`, `S01`–`S11`), kontrola zastaralých počtů nově blokuje i odkazy na `16 snímků` / `16 stran` / `S01–S16` / `snímku S16` / `na S16`, a `test_rendered_slides_shift_dates_with_demo_date` ověřuje posun `26. 11. 2026` → `Frontier Transformation day · 3. 12. 2026`. |
| `TCR-06` | **Střední** | **Přijato** | Hlavní část `<h1>` na `S01` je vyvážena na dva řádky (`Od jednoho agenta` / `k řízenému prostředí`) s explicitní mezerou v HTML zdroji před `<br>` i před `<span class="cover-iq-sub">`, takže `h1.textContent`, `slideLabel(S01)` i `SlideExtractor` vracejí doslovně `Od jednoho agenta k řízenému prostředí (Work IQ, Fabric IQ, Foundry IQ a Web IQ)`. |
| `TCR-07` | **Střední** | **Přijato** | Spodní lišta `.cover-iq-strip` na `S01` nese `aria-hidden="true"` (aby odečítač po `<h1>` neopakoval čtveřici IQ) a 4 kompaktní odznaky (`52 × 52 px`) s `<img src="assets/icon-..." alt="Originální ikona Microsoft ... IQ">` v přesném pořadí `Work IQ` → `Fabric IQ` → `Foundry IQ` → `Web IQ` (žádné kolize SVG ID s `S02`/`S03` a plná shoda s kontrolou `img.alt.trim().length > 3` ve `validate.js`). Opraven počet tokenů na `S01`: **`22 slov`** (`7 + 15`). |
| `TCR-08` | **Drobné** | **Přijato** | Individuální okna před živým demem jsou stanovena na `S01` (`00:00–00:20`, uvítání na `Frontier Transformation day`), `S02` (`00:20–01:05`, koncepční snímek se zachovaným `<h2 class="slide-title hero-h1">`), `S03` (`01:05–02:00`), `S04` (`02:00–02:40`), `S05` (`02:40–03:20`) a `S06` (`03:20–04:00` → přechod na Tab 2 `karel-v0` v `04:00`). |

---

## 2. Finální specifikace `S01`, přečíslování `S02`–`S16` a závěru `S17`

### `S01` — Titulní snímek (`00:00–00:20`)
- **Značka:** inline vektorové `<svg class="ms-logo" viewBox="0 0 1576 336" role="img" aria-label="Microsoft">` (`height: 38px; width: auto`), bezeztrátově převedené z `ppt/media/image16.emf` (`SHA-256: 4cfc66fccd828c8771e9bc24673299c91934ba42c47497b32720cf79165a568c`).
- **Událost a datum:** `<p class="cover-event"><span class="cover-event-name">Frontier Transformation day</span> <span aria-hidden="true">·</span> <span>{facts.demo_date_cs}</span></p>` (`20 px`, při `DEMO_DATE=2026-11-26` vykreslí `Frontier Transformation day · 26. 11. 2026`).
- **Jediné `<h1>` v dokumentu:**
  ```html
  <h1 class="slide-title cover-h1">
    Od jednoho agenta <br>k&nbsp;řízenému prostředí
    <span class="cover-iq-sub">(Work IQ, Fabric IQ, Foundry IQ a&nbsp;Web IQ)</span>
  </h1>
  ```
- **Spodní vizuální akcent (`.cover-iq-strip`, `aria-hidden="true"`):** jemná horizontální linka a čtyři autentické ikony `icon-work-iq.png`, `icon-fabric-iq.svg`, `icon-foundry-iq.png`, `icon-web-iq.svg` v 52px odznacích.
- **Počet slov:** **`22 / 65`**.

### Harmonogram všech 17 snímků (`35:00` celkem)
- **`00:00–04:00` — Titul, úvod do Microsoft IQ a rámec případu (`S01`–`S06`, 0 volání cloudu):**
  - `S01` (`00:00–00:20`): Titulní snímek — *Od jednoho agenta k řízenému prostředí (Work IQ, Fabric IQ, Foundry IQ a Web IQ)* · *Frontier Transformation day* · *26. 11. 2026* · Microsoft
  - `S02` (`00:20–01:05`): Koncepce Microsoft IQ (`<h2 class="slide-title hero-h1">`)
  - `S03` (`01:05–02:00`): Čtyři pilíře Microsoft IQ
  - `S04` (`02:00–02:40`): Karel a dodávka, která nedorazí
  - `S05` (`02:40–03:20`): Požár u Northwindu (`K-200`, výpadek `21 dní`, `CM-100`)
  - `S06` (`03:20–04:00`): Žebřík `v0`–`v4` → v `04:00` přechod na Tab 2 (`karel-v0`)
- **`04:00–32:00` — Živé demo `v0`–`v4` a `Foundry Traces` (`S07`–`S15`, časy dle `docs/demo-runbook.md`):**
  - `S07` (`04:00–06:00`), `S08` (`06:00–12:00`, `2` `.frag`), `S09` (`12:00–15:00`), `S10` (`15:00–18:00`), `S11` (`18:00–23:00`), `S12` (`23:00–25:30`, `2` `.frag`), `S13` (`25:30–29:15`, `2` `.frag`), `S14` (`29:15–30:00`), `S15` (`30:00–32:00`)
- **`32:00–35:00` — Shrnutí a platformní závěr (`S16`–`S17`):**
  - `S16` (`32:00–32:45`): Shrnutí případu Karel
  - `S17` (`32:45–35:00`): **`Agent 365 - od jednoho agenta k řízenému prostředí`** (`37px`, 1 řádek; eyebrow `Cílová řídicí rovina`; lead `Od pilota Karel k flotile: IQ dodává kontext, Agent 365 provozní model.`; `63 / 65` slov).
