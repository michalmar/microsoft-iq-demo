# Prezentace dema — Microsoft IQ: Karel a dodávka, která nedorazí

Vizuální projekční prezentace (`16:9`, 13 snímků `S01`–`S13`) a řečnický pult pro 35minutové živé vystoupení **„Microsoft IQ: Karel a dodávka, která nedorazí“** (`Contoso Moravia a.s.`, příběhové datum `26. 11. 2026`).

Všechna čísla, termíny a citace v prezentaci jsou programově odvozeny z kanonického modelu scénáře (`src/miq_demo/scenario.toml`) a sladěny s `docs/demo-runbook.md`.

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

Soubor `karel-microsoft-iq-prezentace.html` je **100 % samonosný**: obsahuje vložené styly, skripty i všech 5 scénických SVG ilustrací a 8 datových diagramů/grafů. Funguje přes `file://` bez přístupu k internetu.

- **Klávesnice při prezentaci:**
  - `→` nebo `Mezerník` — další krok (postupné odhalení `.frag` na snímcích `S05`, `S09`, `S10`) nebo další snímek
  - `←` — předchozí krok / snímek
  - `PageDown` / `PageUp` — přeskok o celý snímek · `Home` / `End` — první / poslední snímek
  - `O` — přehled všech 13 snímků (`Slides`)
  - `A` — přepnutí mezi krokováním bodů a zobrazením celých snímků najednou (`Animations`)
  - `F` — režim celé obrazovky (`Full screen`)
  - Horní lišta (zobrazí se při pohybu myší u horního okraje): `Dark/Light` motiv podle osvětlení sálu, `Accent`, `PDF`

### 2. Řečnický pult pro notebook prezentujícího (volitelná druhá obrazovka)
```bash
open presentations/microsoft-iq-demo/presenter-console.html
```
Nabízí odpočet celkové stopáže **35:00**, jedním kliknutím zkopíruje kanonickou otázku pro `karel-v0` až `karel-v4`, zobrazuje poznámky a hranice kontextu pro `S01`–`S13` i nouzovou oporu s povinnou větou pro záložní běhy. Stejný obsah v čistém Markdownu najdete v [`presenter-guide.md`](presenter-guide.md).

### 3. Tisk / uložení do PDF (`16:9`, 13 stran)
Potřebujete-li prezentaci vytisknout nebo uložit jako statické PDF (13 stran `16:9` ve světlém tiskovém motivu se všemi kroky `.frag` rozbalenými), klikněte v horní liště prezentace na tlačítko **`PDF`** (nebo stiskněte `Cmd+P` / `Ctrl+P` → *Uložit jako PDF*).

---

## Struktura složky

| Cesta | Účel |
|---|---|
| `karel-microsoft-iq-prezentace.html` | **Hlavní samonosná prezentace** (offline single-file HTML5 deck) |
| `karel-microsoft-iq-prezentace.source.html` | Čitelný zdrojový HTML soubor s oddělenými odkazy na `assets/` |
| `build_deck.py` | Zdrojový generátor v Pythonu 3.11+ (stdlib) napojený na `src/miq_demo/scenario.toml` (`--date` / `DEMO_DATE`) |
| `presenter-guide.md` | Řečnické poznámky, 35minutový harmonogram, rozložení 7 záložek Jany Králové a záložní věta |
| `presenter-console.html` | Offline řečnický pult do druhého okna na notebooku prezentujícího |
| `ASSETS.md` + `LICENSE` | Původ a licence všech scénických SVG ilustrací, písem a prezentačního runtime (`Copyright (c) 2026 Tomáš Kubica`, MIT) |
| `assets/` | 5 autorských SVG scén (`scene-s01..s13.svg`) + nemodifikovaný prezentační runtime `html-docs` |
| `process/01-storyboard-v1.md` | Zachovaný první návrh storyboardu před kritickou revizí |
| `process/02-critical-review.md` | Samostatná nezávislá kritická revize prvního storyboardu (`CR-01`–`CR-14`) |
| `process/03-storyboard-v2-and-dispositions.md` | Upravený storyboard (`v2`), vypořádání všech 14 připomínek a zdůvodnění formátu |
| `process/04-presentation-mode-verification.md` | Záznam koncového ověření celé prezentace ve skutečném prezentačním režimu |

---

## Úprava a znovuzkompilování ze zdroje

Chcete-li upravit data, texty, grafy nebo posunout datum příběhu (`DEMO_DATE`), upravte `presentations/microsoft-iq-demo/build_deck.py` (případně scénické ilustrace `assets/scene-*.svg`) a spusťte z kořene repozitáře:

```bash
PYTHONPATH=src python3 presentations/microsoft-iq-demo/build_deck.py
# volitelně pro jiné datum příběhu:
# PYTHONPATH=src python3 presentations/microsoft-iq-demo/build_deck.py --date 2026-12-03
PYTHONPATH=src python3 -m unittest tests.test_presentation_deck
```

Příkaz v čistém Pythonu 3.11+ (bez nutnosti instalovat balíčky) přegeneruje `karel-microsoft-iq-prezentace.source.html`, samonosný `karel-microsoft-iq-prezentace.html`, `presenter-guide.md` i `presenter-console.html`.
