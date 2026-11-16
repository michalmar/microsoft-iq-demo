# Prezentace dema — Microsoft IQ: Karel a dodávka, která nedorazí

Vizuální projekční prezentace (`16:9`, 16 snímků `S01`–`S16`: `2` úvodní snímky k platformě Microsoft IQ a jejím 4 pilířům s originálními ikonami z L200 decku + `13` snímků příběhu Karel + `1` platformní závěrečný snímek **Microsoft Agent 365** pro governance a security) a řečnický pult pro 35minutové živé vystoupení **„Microsoft IQ: Karel a dodávka, která nedorazí“** (`Contoso Moravia a.s.`, příběhové datum `26. 11. 2026`).

Úvodní část (`S01`–`S02`) srozumitelně představuje posluchačům vizi Microsoft IQ a účel pilířů `Work IQ`, `Fabric IQ`, `Foundry IQ` a `Web IQ` podle `Microsoft IQ - Customer Pitch Deck (L200).PPTX` a závěrečný snímek (`S16`) přirozeně uzavírá oblouk cílovou řídicí rovinou **Microsoft Agent 365** (`Observe` / `Govern` / `Secure`) pro odpovědný provoz flotily agentů, zatímco řečnický průvodce přesně odlišuje plnou produktovou šíři platformy od schopností skutečně nasazených v našem demu. Všechna čísla, termíny a citace příběhu Karel (`S03`–`S15`) jsou programově odvozeny z kanonického modelu scénáře (`src/miq_demo/scenario.toml`) a sladěny s 35minutovým harmonogramem `docs/demo-runbook.md`.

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

Soubor `karel-microsoft-iq-prezentace.html` je **100 % samonosný**: obsahuje vložené styly, skripty, 4 originální ikony pilířů Microsoft IQ, 5 autorských scénických SVG ilustrací i všechny datové diagramy a grafy. Funguje přes `file://` bez přístupu k internetu.

- **Klávesnice při prezentaci:**
  - `→` nebo `Mezerník` — další krok (postupné odhalení `.frag` na snímcích `S07`, `S11`, `S12`) nebo další snímek
  - `←` — předchozí krok / snímek
  - `PageDown` / `PageUp` — přeskok o celý snímek · `Home` / `End` — první / poslední snímek
  - `O` — přehled všech 16 snímků (`Slides`)
  - `A` — přepnutí mezi krokováním bodů a zobrazením celých snímků najednou (`Animations`)
  - `F` — režim celé obrazovky (`Full screen`)
  - Horní lišta (zobrazí se při pohybu myší u horního okraje): `Dark/Light` motiv podle osvětlení sálu, `Accent`, `PDF`

### 2. Řečnický pult pro notebook prezentujícího (volitelná druhá obrazovka)
```bash
open presentations/microsoft-iq-demo/presenter-console.html
```
Nabízí odpočet celkové stopáže **35:00**, jedním kliknutím zkopíruje kanonickou otázku pro `karel-v0` až `karel-v4`, zobrazuje poznámky a hranice kontextu pro `S01`–`S16` i nouzovou oporu s povinnou větou pro záložní běhy. Stejný obsah v čistém Markdownu včetně srovnávací tabulky **L200 vs. demo Karel** najdete v [`presenter-guide.md`](presenter-guide.md).

### 3. Tisk / uložení do PDF (`16:9`, 16 stran)
Potřebujete-li prezentaci vytisknout nebo uložit jako statické PDF (16 stran `16:9` ve světlém tiskovém motivu se všemi kroky `.frag` rozbalenými a zachovaným kontrastním podkladem ikon), klikněte v horní liště prezentace na tlačítko **`PDF`** (nebo stiskněte `Cmd+P` / `Ctrl+P` → *Uložit jako PDF*).

---

## Struktura složky

| Cesta | Účel |
|---|---|
| `karel-microsoft-iq-prezentace.html` | **Hlavní samonosná prezentace** (offline single-file HTML5 deck, 16 snímků `S01`–`S16`) |
| `karel-microsoft-iq-prezentace.source.html` | Čitelný zdrojový HTML soubor s oddělenými odkazy na `assets/` |
| `build_deck.py` | Zdrojový generátor v Pythonu 3.11+ (stdlib) napojený na `src/miq_demo/scenario.toml` (`--date` / `DEMO_DATE`) |
| `presenter-guide.md` | Řečnické poznámky `S01`–`S16`, srovnání L200 vs. demo Karel, 35min harmonogram, 7 záložek Jany a záložní věta |
| `presenter-console.html` | Offline řečnický pult do druhého okna na notebooku prezentujícího (`S01`–`S16`) |
| `ASSETS.md` + `LICENSE` | Původ všech podkladů: MIT pro autorský kód/SVG a runtime `html-docs` (`Copyright (c) 2026 Tomáš Kubica`) + známkoprávní výhrada `Microsoft Corporation` pro 4 extrahované ikony IQ |
| `assets/` | 4 extrahované ikony pilířů (`icon-*-iq.*`), 5 autorských SVG scén (`scene-s01..s13.svg`) + nemodifikovaný prezentační runtime `html-docs` |
| `process/01-storyboard-v1.md` .. `04-presentation-mode-verification.md` | Původní zamražené procesní artefakty první verze prezentace (`13` snímků) |
| `process/05-intro-storyboard-v1.md` .. `08-extended-presentation-verification.md` | Zamražené procesní artefakty rozšíření o úvod Microsoft IQ (`15` snímků `S01`–`S15`) |
| `process/09-agent365-storyboard-v1.md` | Zachovaný první dílčí storyboard pro závěrečný snímek Microsoft Agent 365 (`S16`) |
| `process/10-agent365-critical-review.md` | Samostatná nezávislá kritická revize návrhu Agent 365 (`ACR-01`–`ACR-09`) |
| `process/11-agent365-storyboard-v4-and-dispositions.md` | Revidovaný storyboard `v4` (`16` snímků `S01`–`S16`) a vypořádání všech 9 zjištění |
| `process/12-agent365-presentation-verification.md` | Záznam koncového ověření 16snímkové prezentace včetně snímku `S16` (Agent 365) |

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
