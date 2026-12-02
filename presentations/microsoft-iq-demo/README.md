# Historical presentation sources

> **Not the final presentation.** The only final deck is
> [`docs/presentation/microsof-iq-frontier-day-final.html`](../../docs/presentation/microsof-iq-frontier-day-final.html).
> Its [one-slide PowerPoint link and QR code](../../docs/presentation/microsof-iq-frontier-day-final.pptx)
> are stored alongside it. Architecture exports are in [`docs/architecture/`](../../docs/architecture/).
> This directory retains the older generator, supporting assets and process history for provenance.
> The historical instructions below describe earlier outputs, some of which are no longer retained.
> Running `build_deck.py` does not rebuild or replace the final HTML.

## Prezentace dema — Od jednoho agenta k řízenému prostředí (Work IQ, Fabric IQ, Foundry IQ a Web IQ)

Vizuální projekční prezentace ve vizuální identitě **MS Ignite FY27 (2026 Breakout Design Guide)** (`16:9`, 12 snímků `S01`–`S12`: `1` titulní snímek s originálním pozadím Pathways pro akci **Frontier Transformation day** (`26. 11. 2026`) a autentickým vektorovým logem Microsoft + `2` úvodní snímky k platformě Microsoft IQ a jejím 4 pilířům s oficiálními produktovými ikonami + `8` snímků zjednodušeného příběhu **5 odhalení** s dvojúrovňovým čtením BDM/TDM + `1` platformní závěrečný snímek **Microsoft Agent 365**), offline řečnický pult a balík **5 označených historických záznamů výsledků (`v0`–`v3` + `BACKUP v4`)** pro **30minutové živé vystoupení (LIVE-first)** (`Contoso Moravia a.s.`, příběhové datum `26. 11. 2026`).

Titulní snímek (`S01`) otevírá vystoupení v rámci `Frontier Transformation day`, navazující úvod (`S02`–`S03`) srozumitelně představuje vizi Microsoft IQ a účel pilířů `Work IQ`, `Fabric IQ`, `Foundry IQ` a `Web IQ`. Příběh Karel (`S04`–`S11`) nestaví na memorování tabulek zakázek a smluvních pokut, ale na jednoduchém 3větém úvodu se schématem `DODAVATEL → NAŠE VÝROBA → ZÁKAZNÍK` (`S04`), jediné neměnné otázce (`S05`) a **pěti jasných odhaleních (`S06`–`S10`)** ukazujících, jak další kontext mění rozhodnutí Jany (nahoře obchodní dopad pro BDM, dole jeden ověřitelný důkaz z běhu pro TDM). Závěrečný snímek (`S12`: *„Agent 365 - od jednoho agenta k řízenému prostředí“*) uzavírá oblouk cílovou řídicí rovinou **Microsoft Agent 365** (`Observe` / `Govern` / `Secure`).

Prezentace je postavena jako **primárně živé demo v Microsoft Foundry Playground pod identitou Jany Králové**, nikoli předtočené video. Protože dřívější ověřené API běhy všech 5 verzí zabraly v součtu `20 m 18 s`, hlídá 30minutový plán realistické časové cut-offy a přímo v prezentaci (`#ig-backup-dialog`, klávesa `B`), v řečnickém pultu (`presenter-console.html`) i v samostatné čtečce (`zaznamy-vysledku.html`) zpřístupňuje offline záznamy skutečných historických odpovědí a sanitizovaných MCP stop (`docs/evidence/issue-13-run12/` pro `v0`–`v3` a `docs/evidence/issue-13-run11/` pro `v4` `BACKUP`) s povinným štítkem **`ZÁZNAM VÝSLEDKU – není živý běh`**.

---

## Rychlé spuštění (offline, bez instalace a bez serveru)

### 1. Projekční plátno (hlavní prezentace — Tab 1 v prohlížeči Jany Králové)
Otevřete přímo v libovolném moderním prohlížeči (Chromium / Edge / Chrome / Safari / Firefox) dvojklikem nebo příkazem:

```bash
# macOS
open presentations/microsoft-iq-demo/karel-microsoft-iq-prezentace.html

# Windows (PowerShell)
Start-Process presentations\microsoft-iq-demo\karel-microsoft-iq-prezentace.html
```

Soubor `karel-microsoft-iq-prezentace.html` je **100 % samonosný**: obsahuje vložené styly, skripty (`deck.js` + `backup-records.js`), pozadí Pathways z MS Ignite FY27, oficiální produktové ikony, vektorové logo Microsoft, scénickou SVG ilustraci `S06`, datové diagramy a grafy i všech 5 redigovaných historických záznamů v modálním okně `#ig-backup-dialog`. Funguje přes `file://` bez přístupu k internetu.

- **Klávesnice při prezentaci:**
  - `→` nebo `Mezerník` — další krok (postupné odhalení `.frag` na snímcích `S07`, `S09`, `S10`) nebo další snímek
  - `←` — předchozí krok / snímek
  - `B` — na snímcích `S06`–`S10` okamžitě otevře / zavře označený záložní záznam výsledku dané verze (`v0`–`v3` nebo `BACKUP: Záznam v4`); `Esc` záznam zavře a vrátí fokus zpět do živé prezentace
  - `PageDown` / `PageUp` — přeskok o celý snímek · `Home` / `End` — první / poslední snímek
  - `O` — přehled všech 12 snímků (`Slides`)
  - `A` — přepnutí mezi krokováním bodů a zobrazením celých snímků najednou (`Animations`)
  - `F` — režim celé obrazovky (`Full screen`)
  - Horní lišta (zobrazí se při pohybu myší u horního okraje): `Dark/Light` motiv podle osvětlení sálu, `Accent`, `PDF`

### 2. Řečnický pult pro notebook prezentujícího (volitelná druhá obrazovka)
```bash
open presentations/microsoft-iq-demo/presenter-console.html
```
Nabízí odpočet celkové stopáže **30:00**, jedním kliknutím zkopíruje kanonickou otázku pro `karel-v0` až `karel-v4`, zobrazuje poznámky, časové cut-offy a volitelný bonusový detail pro `S01`–`S12` a umožňuje jedním tlačítkem promítnout označený záznam (`v0`–`v3` nebo `BACKUP v4`) přímo do otevřeného projekčního okna prezentace (`BroadcastChannel` / `postMessage`) nebo si jej otevřít lokálně na pultu. Stejný obsah v čistém Markdownu najdete v [`presenter-guide.md`](presenter-guide.md).

### 3. Samostatná offline čtečka všech 5 historických záznamů (`v0`–`v3` + `BACKUP v4`)
```bash
open presentations/microsoft-iq-demo/zaznamy-vysledku.html
```
Přehledný offline balík všech 5 skutečných historických odpovědí a sanitizovaných stop volání nástrojů ve světlém modrém designu sjednoceném s webovou aplikací `Contoso Moravia ERP + Karel` (stejný vzhled má i vestavěný modal `#ig-backup-dialog` v hlavní prezentaci), s trvalým označením `ZÁZNAM VÝSLEDKU – není živý běh`, výchozím rozbalením pouze odpovědi agenta, zvýrazněnými klíčovými nálezy a jasným odlišením autorského shrnutí od doslovné odpovědi modelu i surové vs. manuální adjudikace (`FAIL` → `PASS`).

### 4. Tisk / uložení do PDF (`16:9`, 12 stran)
Potřebujete-li prezentaci vytisknout nebo uložit jako statické PDF (12 stran `16:9` ve světlém tiskovém motivu se všemi kroky `.frag` rozbalenými a se skrytým interaktivním dokem záznamů), klikněte v horní liště prezentace na tlačítko **`PDF`** (nebo stiskněte `Cmd+P` / `Ctrl+P` → *Uložit jako PDF*).

---

## Struktura složky

| Cesta | Účel |
|---|---|
| `karel-microsoft-iq-prezentace.html` | **Hlavní samonosná prezentace** (offline single-file HTML5 deck, 12 snímků `S01`–`S12` + integrovaný `#ig-backup-dialog` pro `v0`–`v4`) |
| [`karel-microsoft-iq-rich-v2.html`](karel-microsoft-iq-rich-v2.html) | Samostatná offline varianta 12 snímků v šabloně `rich-html-presentation` s poznámkami (`N`), původními obrázky a pěti zabudovanými záznamy. Na snímcích S06–S10 otevře `B`, `⌘B` nebo tlačítko příslušný záznam; `Esc` vrátí prezentaci. Bez napojení na řečnický pult; generátor hlavní prezentace ji nepřepisuje. |
| `karel-microsoft-iq-prezentace.source.html` | Čitelný zdrojový HTML soubor s oddělenými odkazy na `assets/` |
| `zaznamy-vysledku.html` | **Samostatná offline čtečka 5 záznamů výsledků** (`run12` pro `v0`–`v3`, `run11` pro `BACKUP v4`) se štítkem `ZÁZNAM VÝSLEDKU – není živý běh` |
| `build_deck.py` | Zdrojový generátor v Pythonu 3.11+ (stdlib) napojený na `src/miq_demo/scenario.toml` a kanonickou evidenci `docs/evidence/issue-13-run11..12/` (`--date` / `DEMO_DATE`) |
| `presenter-guide.md` | Řečnické poznámky `S01`–`S12`, 30min LIVE-first rozpočet s cut-offy, srovnání L200 vs. demo Karel, volitelný detail zakázek/penále a pravidla pro záznamy |
| `presenter-console.html` | Offline řečnický pult do druhého okna (`30:00` časovač, ovládání `#ig-backup-dialog` na projektoru přes `BroadcastChannel` / `postMessage`, lokální náhled záznamů) |
| `ASSETS.md` + `LICENSE` | Původ podkladů a záznamů výsledků: MIT pro autorský kód/SVG a runtime `html-docs` (`Copyright (c) 2026 Tomáš Kubica`), výhrada `Microsoft Corporation` pro Ignite/L200 podklady a `SHA-256` součty historických běhů |
| `assets/` + `assets/ignite/` | Pozadí Pathways a oficiální ikony z MS Ignite FY27 (`assets/ignite/*`), logo Microsoft (`logo-microsoft.svg`), ikony `Work IQ` / `Web IQ`, scénické SVG ilustrace, `backup-records.js` + nemodifikovaný runtime `html-docs` |
| `process/01-storyboard-v1.md` .. `20-ignite-fy27-verification.md` | Zamražené historické procesní artefakty předchozích revizí (`01`–`20`, zpětně neměněny) |
| `process/21-simplified-live-first-storyboard-v1.md` | Návrh zjednodušeného storyboardu `v1` (5 odhalení, 30min LIVE-first, záznamy `v0`–`v3` + `BACKUP v4`) |
| `process/22-simplified-live-first-critical-review.md` | Samostatná nezávislá kritická revize zjednodušeného návrhu (`CR6-01`–`CR6-10`) |
| `process/23-simplified-live-first-storyboard-v2-and-dispositions.md` | Schválený revidovaný storyboard `v2` a explicitní vypořádání všech 10 zjištění |
| `process/24-simplified-live-first-verification.md` | Záznam koncového renderovaného průchodu 12 snímků i všech 5 záznamů, přepínání LIVE/záznam a offline kontroly |
| `process/25-targeted-ui-and-records-refinements.md` | Cílené úpravy snímků `S02`–`S05`, `S10` a rozbalovacích boxů se zvýrazněním nálezů v záznamech `v0`–`v4` |
| `process/26-webapp-styled-records-viewer.md` | Sjednocení vizuální podoby statických záznamů `v0`–`v4` (vestavěný modal i `zaznamy-vysledku.html`) se světlou modrou webovou aplikací `Contoso Moravia ERP + Karel` |

---

## Úprava a znovuzkompilování ze zdroje

Chcete-li upravit data, texty, grafy nebo posunout datum příběhu (`DEMO_DATE`), upravte `presentations/microsoft-iq-demo/build_deck.py` (případně `assets/backup-records.js` či `assets/scene-*.svg`) a spusťte z kořene repozitáře:

```bash
PYTHONPATH=src python3 presentations/microsoft-iq-demo/build_deck.py
# volitelně pro jiné datum příběhu:
# PYTHONPATH=src python3 presentations/microsoft-iq-demo/build_deck.py --date 2026-12-03
PYTHONPATH=src python3 -m unittest tests.test_presentation_deck
```

Příkaz v čistém Pythonu 3.11+ (bez nutnosti instalovat balíčky) ověří `SHA-256` součty kanonických běhů a přegeneruje `karel-microsoft-iq-prezentace.source.html`, samonosný `karel-microsoft-iq-prezentace.html`, `zaznamy-vysledku.html`, `presenter-guide.md` i `presenter-console.html`.
