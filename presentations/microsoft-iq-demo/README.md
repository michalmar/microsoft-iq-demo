# Prezentace dema — Od jednoho agenta k řízenému prostředí (Work IQ, Fabric IQ, Foundry IQ a Web IQ)

Vizuální projekční prezentace ve vizuální identitě **MS Ignite FY27 (2026 Breakout Design Guide)** (`16:9`, 17 snímků `S01`–`S17`: `1` titulní snímek s originálním pozadím Pathways pro akci **Frontier Transformation day** (`26. 11. 2026`) a autentickým vektorovým logem Microsoft + `2` úvodní snímky k platformě Microsoft IQ a jejím 4 pilířům s oficiálními produktovými ikonami + `13` snímků příběhu Karel + `1` platformní závěrečný snímek **Microsoft Agent 365**) a řečnický pult pro 35minutové živé vystoupení **„Od jednoho agenta k řízenému prostředí (Work IQ, Fabric IQ, Foundry IQ a Web IQ)“** (`Contoso Moravia a.s.`, příběhové datum `26. 11. 2026`).

Titulní snímek (`S01`) otevírá vystoupení v rámci `Frontier Transformation day`, navazující úvod (`S02`–`S03`) srozumitelně představuje posluchačům vizi Microsoft IQ a účel pilířů `Work IQ`, `Fabric IQ`, `Foundry IQ` a `Web IQ` (kombinace oficiálních ikon z `Ignite 2026 - Design Guide and Resources.pptx` a `Microsoft IQ - Customer Pitch Deck (L200).PPTX`) a závěrečný snímek (`S17`: *„Agent 365 - od jednoho agenta k řízenému prostředí“*) přirozeně uzavírá oblouk cílovou řídicí rovinou **Microsoft Agent 365** (`Observe` / `Govern` / `Secure` s oficiálními ikonami `Agent 365`, `Foundry Observability`, `Foundry Control Plane` a `Microsoft Defender`), zatímco řečnický průvodce přesně odlišuje plnou produktovou šíři platformy od schopností skutečně nasazených v našem demu. Všechna čísla, termíny a citace příběhu Karel (`S04`–`S16`) jsou programově odvozeny z kanonického modelu scénáře (`src/miq_demo/scenario.toml`) a sladěny s 35minutovým harmonogramem `docs/demo-runbook.md`.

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

Soubor `karel-microsoft-iq-prezentace.html` je **100 % samonosný**: obsahuje vložené styly, skripty, 4 oficiální rastrová pozadí Pathways z MS Ignite FY27 (`Title` + `Demo` pro `Dark` i `Light`), 12 oficiálních produktových a koncepčních ikon z `Ignite 2026 - Design Guide and Resources.pptx`, autentické vektorové logo Microsoft a ikony `Work IQ` / `Web IQ` z L200 decku, 5 autorských scénických SVG ilustrací v paletě MS Ignite i všechny datové diagramy a grafy. Funguje přes `file://` bez přístupu k internetu.

- **Klávesnice při prezentaci:**
  - `→` nebo `Mezerník` — další krok (postupné odhalení `.frag` na snímcích `S08`, `S12`, `S13`) nebo další snímek
  - `←` — předchozí krok / snímek
  - `PageDown` / `PageUp` — přeskok o celý snímek · `Home` / `End` — první / poslední snímek
  - `O` — přehled všech 17 snímků (`Slides`)
  - `A` — přepnutí mezi krokováním bodů a zobrazením celých snímků najednou (`Animations`)
  - `F` — režim celé obrazovky (`Full screen`)
  - Horní lišta (zobrazí se při pohybu myší u horního okraje): `Dark/Light` motiv podle osvětlení sálu, `Accent`, `PDF`

### 2. Řečnický pult pro notebook prezentujícího (volitelná druhá obrazovka)
```bash
open presentations/microsoft-iq-demo/presenter-console.html
```
Nabízí odpočet celkové stopáže **35:00**, jedním kliknutím zkopíruje kanonickou otázku pro `karel-v0` až `karel-v4`, zobrazuje poznámky a hranice kontextu pro `S01`–`S17` i nouzovou oporu s povinnou větou pro záložní běhy. Stejný obsah v čistém Markdownu včetně srovnávací tabulky **L200 vs. demo Karel** najdete v [`presenter-guide.md`](presenter-guide.md).

### 3. Tisk / uložení do PDF (`16:9`, 17 stran)
Potřebujete-li prezentaci vytisknout nebo uložit jako statické PDF (17 stran `16:9` ve světlém tiskovém motivu se všemi kroky `.frag` rozbalenými a zachovaným kontrastním podkladem ikon), klikněte v horní liště prezentace na tlačítko **`PDF`** (nebo stiskněte `Cmd+P` / `Ctrl+P` → *Uložit jako PDF*).

---

## Struktura složky

| Cesta | Účel |
|---|---|
| `karel-microsoft-iq-prezentace.html` | **Hlavní samonosná prezentace** (offline single-file HTML5 deck, 17 snímků `S01`–`S17`) |
| `karel-microsoft-iq-prezentace.source.html` | Čitelný zdrojový HTML soubor s oddělenými odkazy na `assets/` |
| `build_deck.py` | Zdrojový generátor v Pythonu 3.11+ (stdlib) napojený na `src/miq_demo/scenario.toml` (`--date` / `DEMO_DATE`) |
| `presenter-guide.md` | Řečnické poznámky `S01`–`S17`, srovnání L200 vs. demo Karel, 35min harmonogram, 7 záložek Jany a záložní věta |
| `presenter-console.html` | Offline řečnický pult do druhého okna na notebooku prezentujícího (`S01`–`S17`) |
| `ASSETS.md` + `LICENSE` | Původ všech podkladů: MIT pro autorský kód/SVG a runtime `html-docs` (`Copyright (c) 2026 Tomáš Kubica`) + známkoprávní výhrada `Microsoft Corporation` pro pozadí a ikony z `Ignite 2026 - Design Guide and Resources.pptx` a L200 `.PPTX` |
| `assets/` + `assets/ignite/` | 4 pozadí Pathways a 12 oficiálních ikon z MS Ignite FY27 (`assets/ignite/*`), vektorové logo Microsoft (`logo-microsoft.svg`), ikony `Work IQ` a `Web IQ`, 5 autorských SVG scén (`scene-s01..s13.svg`) + nemodifikovaný prezentační runtime `html-docs` |
| `process/01-storyboard-v1.md` .. `04-presentation-mode-verification.md` | Původní zamražené procesní artefakty první verze prezentace (`13` snímků) |
| `process/05-intro-storyboard-v1.md` .. `08-extended-presentation-verification.md` | Zamražené procesní artefakty rozšíření o úvod Microsoft IQ (`15` snímků `S01`–`S15`) |
| `process/09-agent365-storyboard-v1.md` .. `12-agent365-presentation-verification.md` | Zamražené procesní artefakty doplnění závěru Microsoft Agent 365 (`16` snímků `S01`–`S16`) |
| `process/13-title-and-closing-storyboard-v1.md` .. `16-title-and-closing-verification.md` | Zamražené procesní artefakty doplnění titulky `S01` a závěru `S17` (`17` snímků) |
| `process/17-ignite-fy27-visual-plan-v1.md` | Zdrojovaný vizuální plán `v1` pro aplikaci MS Ignite FY27 Design Guide na `S01`–`S17` |
| `process/18-ignite-fy27-critical-review.md` | Samostatná nezávislá kritická revize vizuálního plánu Ignite FY27 (`IG-CRIT-01`–`IG-CRIT-11`) |
| `process/19-ignite-fy27-visual-plan-v2-and-dispositions.md` | Revidovaný vizuální plán `v2` a explicitní vypořádání všech 11 zjištění |
| `process/20-ignite-fy27-verification.md` | Záznam koncového renderovaného průchodu, nezávislé vizuální QA, kontrastu a typografie |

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
