# Revize 25 — Cílené úpravy snímků S02–S05, S10 a záložních záznamů v0–v4

- **Výchozí stav:** větev `michalmar-prezentace-microsoft-iq`, revize `b72ca38b21dd7954308b71bde481fb894e97ac32` (12 snímků `S01`–`S12`, Ignite FY27 identita, LIVE-first 30:00 + 5 historických záznamů `Run 12` `v0`–`v3` a `Run 11` `v4` `BACKUP`).
- **Historické procesní artefakty `01`–`24`:** ponechány beze změny.

## Přehled 8 zapracovaných úprav

1. **S02 — nový nadpis snímku:**
   - Nadpis `S02` upraven přesně na `„AI agent je tak spolehlivý, jak dobrý má firemní kontext“` (promítnuto i do řečnického pultu a průvodce).
2. **S03 — odstranění stavových štítků:**
   - Z projekce snímku `S03` i stylopisu odstraněny stavové štítky `GA`, `Preview` a `Vybraní zákazníci` (`.iq-status-pill`); kontext šíře platformy L200 vs. demo Karel zůstává v řečnickém pultu a průvodci.
3. **S03 — čtyřkrokové postupné odhalování pilířů:**
   - Karty `.iq-pillar-card` opatřeny třídou `.frag` a vykresleny v přesném pořadí **Foundry IQ → Fabric IQ → Work IQ → Web IQ** (4 kroky klávesou `→` / `Space`, návrat klávesou `←`).
   - Při zapnutém `prefers-reduced-motion: reduce` i při přepnutí tlačítka `Animations` (režim celých snímků `[data-deck="reveal"]`) jsou okamžitě viditelné všechny 4 pilíře.
   - Samotný demo žebřík `v0 → v1 (Fabric IQ) → v2 (Foundry IQ) → v3 (Web IQ) → v4 (Work IQ)` na `S05`–`S10` zůstává beze změny.
4. **S04 — označení `Karel (AI)`:**
   - V textovém přehledu rolí i ve vztahovém diagramu `DODAVATEL → NAŠE VÝROBA → ZÁKAZNÍK` na `S04` doplněno označení `Karel (AI)` (promítnuto i do pultu a průvodce).
5. **S05 — zvýraznění rozdílů velikostí v žebříku kontextu a využití výšky snímku:**
   - Rámeček `.ig-ladder-fieldset` roztažen jako flex sloupec až na bezpečný spodní okraj stage (`bottomStageY = 658 px` ze `720 px`, nulový překryv s dokem `Záznamy v0–v4 (B)` i čítačem `5 / 12`).
   - Pět sloupců žebříku `v0`–`v4` (`width="204"`, `viewBox="0 0 1120 356"`) přestavěno se strmou výškovou progresí `84 px → 138 px → 192 px → 246 px → 296 px` (poměr `v4 / v0 = 3,52×`) a vizuálními kumulativními vrstvami kontextu.
6. **S10 (`v4 + Work IQ`) — dva rovnocenné přínosy Work IQ:**
   - Horní BDM karta rozdělena na dvě rovnocenné části (`.ig-dual-findings`):
     1. **Dělený nákup:** `„Jeden dodavatel nestačí: 6 000 + 4 000.“` (`94 400 EUR · souhlas pro Litware`).
     2. **Změna schvalování:** `CFO nedostupná → rozhoduje zástupce.` (`Dovolená → Zástup financí`, `Nadlimitní nákup`).
   - Projekční text pracuje s rolemi a drží rozpočet `<= 65` slov; konkrétní jména z důkazů (`Lukáš Novák`, `Martina Horáková` do `4. 12. 2026` v Teams bez e-mailu, zástupce `Pavel Dvořák`, `Klaus Weber`) jsou uvedena v řečnickém pultu, průvodci, souhrnu záznamu `v4` a zvýrazněna přímo v doslovné odpovědi `karel-v4:12`.
7. **Záznamy `v0`–`v4` — rozbalovací boxy s výchozím otevřením pouze odpovědi agenta:**
   - V obou čtečkách (`dialog#ig-backup-dialog` v prezentaci i samostatný `zaznamy-vysledku.html`) zůstává mimo `<details>` trvale viditelný horní banner `.ig-rec-banner` (`ZÁZNAM VÝSLEDKU – není živý běh`, `BACKUP – primárně živé demo` u `v4`, datum pořízení `12. 11. 2026`, povinná věta pro publikum a upozornění na historický kurz ČNB z `11. 11. 2026` u `v3`/`v4`).
   - Všech pět obsahových boxů každého záznamu (`answer`, `commentary`, `tools`, `provenance`, `raw-markdown`) je realizováno přístupným prvkem `<details class="ig-rec-box">`; ve výchozím stavu má atribut `open` **výhradně** box `data-rec-section="answer"` (doslovná odpověď agenta), ostatní čtyři boxy (i úvodní metodický box v `zaznamy-vysledku.html`) jsou sbalené a rozbalitelné myší nebo klávesnicí (`Enter`/`Space`).
8. **Záznamy `v0`–`v4` — grafické zvýraznění klíčových nálezů v doslovné odpovědi:**
   - Nad nezměněným textem uložených odpovědí `v0`–`v4` přidána čistě prezentační anotace `<mark class="ig-finding-mark">` pro klíčové nálezy každé verze (u `v4` jak dělený nákup `6 000 + 4 000` za `94 400 EUR`, tak dovolená Martiny Horákové a zastupování Pavlem Dvořákem).
   - Ověřena 100% textová invariance: odstranění značek `<mark>` dává na znak shodný HTML výstup, nezměněné pořadí, citace ani SHA-256 otisky zdrojových JSON souborů (`Run 12` / `Run 11`). Vlastní shrnutí zůstává oddělené v samostatném sbaleném boxu `commentary`.

## Souhrn ověření

- **Jednotkové a strukturální testy (`unittest`):** `594` testů `OK` (`PYTHONPATH=src python3 -m unittest discover -s tests -q`).
- **Doménová validace scénáře (`miq_demo.validate`):** `OK` (58 faktů + dokumenty).
- **Validátor `html-docs/assets/validate.js`:** `1235 / 1235` kontrol `OK` ve všech 4 bězích (`karel-microsoft-iq-prezentace.source.html` i izolovaný export `karel-microsoft-iq-prezentace.html` při `1440×900` a `1920×1080`, všech 8 kombinací Dark/Light × 4 akcenty, 12 tiskových stran, offline, reduced-motion, no-JS).
- **Offline E2E průchod v Playwrightu (`1440×900`, blokovaná síť):**
  - Všech 12 snímků `S01`–`S12` v Dark i Light režimu má `--fit == "1"`, nulové přetečení a načtená lokální aktiva (`0` síťových požadavků, `0` chyb v konzoli).
  - Ověřeno čtyřkrokové dopředné i zpětné odhalování `S03` (`Foundry IQ → Fabric IQ → Work IQ → Web IQ`), režim vypnutých animací i `prefers-reduced-motion: reduce`.
  - Ověřena geometrie `S05` (`bottomStageY = 658 px`, vykreslené výšky sloupců `94,7 → 155,5 → 216,4 → 277,3 → 333,6 px`, nulová kolize s ovládacími prvky) a čitelnost obou nálezů na `S10`.
  - Ověřeno všech 5 záznamů `v0`–`v4` v modalu i v `zaznamy-vysledku.html` v Dark i Light motivu: výchozí `open` pouze na `answer`, zachování ručně rozbaleného stavu při přepnutí verze, klávesové ovládání a kontrast zvýraznění `<mark class="ig-finding-mark">` min. `11,36 : 1` (WCAG AAA).
