# Kritická revize prvního storyboardu prezentace (`02-critical-review`)

- **Posuzovaný artefakt:** `presentations/microsoft-iq-demo/process/01-storyboard-v1.md`
- **Referenční zdroje pravdy:** `src/miq_demo/scenario.toml`, `src/miq_demo/scenario.py`, `src/miq_demo/validate.py`, `src/miq_demo/documents.py`, `src/miq_demo/identities.py`, `src/miq_demo/connections.py`, `src/miq_demo/karel_instructions.cs.md`, `README.md`, `docs/demo-runbook.md`, `docs/acceptance.md`, `docs/work-iq.md`, `docs/web-grounding.md`, `docs/evidence/issue-13-run11/README.md`, `docs/evidence/issue-13-run12/README.md`
- **Role posudku:** Nezávislá oponentní revize před uzamčením storyboardu `v2` a zahájením výroby prezentace (dle `#20`)

---

## 1. Shrnutí kritického posudku

### Hlavní silné stránky návrhu `v1`
- ** Funkční propojení s provozní realitou dema:** Storyboard správně chápe, že prezentace není samostatná 35minutová přednáška, ale vizuální doprovod pro vyplnění reálných čekacích oken (`~20 min 18 s` souhrnného běhu modelů a MCP nástrojů v kvalifikovaných API bězích) mezi zadáním stejné otázky do `karel-v0` až `karel-v4` ve Foundry Playgroundu.
- **Kázeň kumulativního žebříku a sémantické kódování vrstev:** Základní aritmetika scénáře (`6` zakázek = `21,62 mil. Kč`, `#4711` = `8,90 mil. Kč` do `12. 12. 2026`, sklad `3 000 ks` / `600 ks/den` = `5 dní`, schodek `9 600 ks`, požadavek `10 000 ks`, pokuta `44 500 Kč/den` se stropem `890 000 Kč` pro `#4711`, práh CFO `2 000 000 Kč`, single-source `92 000 EUR` vs. split `6 000 + 4 000 ks = 94 400 EUR`) odpovídá `scenario.toml` i `validate.py` a neprozrazuje kapacitní strop Tailwindu (`6 000 ks`) ani dovolenou Martiny před stupněm `v4`.
- **Poctivý přístup k citacím a bezpečnosti akcí:** Návrh výslovně zakazuje falešné screenshoty portálu, odděluje historický kurz ČNB od data příběhu `26. 11. 2026` a v závěru zdůrazňuje princip tří neodeslaných a neuložených návrhů v těle odpovědi.

### Klíčová rizika, která MUSÍ být vyřešena před výrobou (`ZÁVAŽNÉ` blokátory)
1. **Neověřená tvrzení o uzavření brány `#17`, neukotvená čísla mimo repozitář a nekonzistence kurzů (`CR-01`):** Storyboard označuje `#17` za uzavřenou bránu a na `S09` staví výpočet na kurzu `24,425 Kč/EUR` (`2 305 720 Kč`) ze `14. 11. 2026`, který v repozitářové evidenci vůbec neexistuje, zatímco `README.md` a `docs/demo-runbook.md` vedou `#17` (včetně viditelnosti portálových `Traces`) i `#19` (záložní nahrávky) jako otevřené/neověřené. Použití kurzu `24,380` na `S07` a `24,425` na `S09` navíc deformuje srovnání korunového rozdílu mezi `v3` a `v4`.
2. **Kolaps časování ve finále `v4` (`23:00–30:00`) a v bloku `Traces` (`30:00–32:00`) (`CR-02`):** Při pozorované délce běhu `karel-v4` `361,4 s` (`6 min 01 s`) a ~25 s na zadání v portálu dorazí odpověď až kolem `29:26` — na přečtení a kontrolu nejdelší odpovědi dema zbývá jen ~34 s před cutoffem `30:00`, přičemž průchod tří slidů (`S08`–`S10`) mezitím na `S10` vyzradí všechny 3 koncepty dříve, než je divák uvidí v Playgroundu. Navazujících `75 s` na živé klikání `Traces` napříč `v0–v4` v portálu je nereálných.
3. **Kritické informační přetížení slidu `S06` (`CR-03`):** `S06` kombinuje 4bodovou 48h časovou osu s odpočtem, srovnávací schéma `9 600 vs. 10 000 ks` a 4 detailní karty předpisů s více než 18 čísly a 5 kódy dokumentů, což při projekčním písmu `20–24 pt` nelze čitelně vykreslit.
4. **Chybějící vizualizace ekonomické návratnosti splitu a měřítkový rozpor grafu na `S09` (`CR-04`):** Hlavní obchodní argument pro vedení (že příplatek `+2 400 EUR` ≈ `58,5 tis. Kč` za letecký split u Litware odpovídá sotva `1,3 dne` penále `44 500 Kč/den` u `#4711` a chrání zakázku za `8,90 mil. Kč` před zastavením linky) na slidu `S09` vůbec není zobrazen; navržený skládaný graf navíc míchá `ks` (shodná výška `10 000 ks`) a `EUR` (různá výška `92 000 €` vs. `94 400 €`) do jedné dvojice sloupců.
5. **Nedotažená technická architektura Varianty A pro `file://`, editovatelnost a zrcadlený projektor (`CR-05`):** Bez explicitního zákazu `fetch()`/ES modulů, bez vložení lokálních fontů/SVG přímo do samonosného výstupu, bez čitelného neminifikovaného HTML generovaného čistě Python stdlib a bez odděleného okna pro řečnické poznámky (`window.open`) selže Varianta A při dvojkliku přes `file://`, znemožní rychlou ruční úpravu textu před vystoupením nebo promítne řečnické poznámky publiku.

---

## 2. Hodnocení podle 9+1 os

### 1. Narativní oblouk
Úvodní ukotvení krize (`S01`–`S02`), pravidlo neměnné otázky (`S03`) a eskalace přes čtyři kontextové vrstvy fungují přesvědčivě a tabulka v oddílu 6 správně hlídá neprozrazení stropu `6 000 ks` před `v4`. Slabiny jsou tři: (a) na `S08` se kontaktování Klause Webera prezentuje jako novinka z `Work IQ`, ačkoliv `Klaus Weber` je kontaktní osobou už v rámcové smlouvě `RS-FAB-2024/017` a `karel-v3` v `Run 12` jej již označuje za první kontakt — skutečným zvratem ve `v4` je Klausův urgentní e-mail z `25. 11. 16:35` (*„December is critical“*, hrozba zastavení linky a požadavek **okamžitě zavolat před rozhodnutím**); (b) slide `S10` prozrazuje 3 výstupní koncepty dříve, než prezentující ukáže živou odpověď `karel-v4`; (c) vložení hluboce technického schématu `S11` mezi příběhové finále `S10` a manažerské rozhodnutí `S12` trhá dramatický závěr (`CR-02`, `CR-07`).

### 2. Obchodní srozumitelnost
Rozdíl mezi ohroženou hodnotou zakázek (`21,62 mil. Kč`) a prokázanou ztrátou je na `S05` správně pojmenován, avšak chybí srozumitelné obchodní vysvětlení tří momentů, na které se manažerské publikum okamžitě zeptá: proč nákupní požadavek `NP-2026/118` zní na `10 000 ks` místo čistého schodku `9 600 ks` (a proč proto eurový propočet mezi `v1` a `v2`/`v3` poskočí z `88 320 EUR` na `92 000 EUR`), proč je ohroženo všech 6 zakázek včetně prosincových termínů, když 5denní sklad dojde `1. 12.` a první splatnost má `#4712` už `8. 12.`, a především vizuální srovnání vícenákladu `+2 400 EUR` oproti denní smluvní pokutě `44 500 Kč/den` (strop `890 000 Kč`) a hrozbě zastavení linky u `#4711` přímo na ploše `S09` (`CR-04`, `CR-13`). Příběhové slidy jsou navíc znečištěny nízkoúrovňovými IT detaily jako `stránka bez JS`, `mailboxSettings API` či `karel-v0:8` (`CR-11`).

### 3. Faktická a provozní správnost
Základní tabulková a smluvní čísla sedí se `scenario.toml` i `validate.py`, avšak provozní a evidenční ukotvení obsahuje závažné rozpory vůči repozitáři: nepodložené prohlášení `#17` za uzavřenou bránu, použití v repozitáři nedoloženého kurzu `24,425 Kč/EUR` (`2 305 720 Kč`) na `S09` vedle `24,380 Kč/EUR` na `S07`, opomenutí neexistence hotových záložních nahrávek `#19` v tabulce cutoffů (`CR-01`, `CR-08`), opomenutí faktu, že `identities.py` zapisuje do Entra ID odlišné `jobTitle` u Martiny Horákové (`Vedoucí plánování výroby`) a Pavla Dvořáka (`Obchodní ředitel`) oproti `scenario.toml` (`CFO` / `Zástupce CFO`), a zjednodušené tvrzení, že Work IQ je jen ke čtení, ačkoliv v `Traces` je vidět povolený nástroj `do_action` chráněný schvalovací bránou `require_approval: always` (`CR-06`, `CR-14`).

### 4. Vizuální pestrost a soudržnost
Návrh pokrývá všechny požadované druhy vizuálů (ilustrované pozadí `S01`/`S08`, příběhové schéma `S02`, schodiště `S03`, datové grafy `S05`/`S09`, architekturu `S11`), ale v druhé polovině trpí rušivým střídáním světlého a tmavého pozadí ob jeden slide (`S07` světlý → `S08` tmavý → `S09` světlý → `S10` neurčeno → `S11` světlý → `S12` tmavý) a nadužíváním tří- až čtyřkartových mřížek (`S02`, `S06`, `S07`, `S08`, `S10`). Na `S09` je navíc v popisu skládaného grafu skrytá chyba míchání měřítek `ks` a `EUR` (`CR-04`, `CR-09`).

### 5. Informační hustota
Nejvážněji přeplněný je slide **`S06`** (`> 18` čísel, 5 kódů dokumentů, 48h časová osa + 4 karty + srovnání kusů — `CR-03`). Vysoké riziko zahlcení vykazují také **`S09`** (dva různé historické kurzy, dva prahové kurzy CFO, rozpad kusů i eur a tři schvalovací podmínky na úkor ekonomické pointy — `CR-04`), **`S11`** (12 uzlů a interní detaily fallbacků na pouhých `45 s` projekce — `CR-11`), **`S08`** (zbytečné technické vsuvky o `mailboxSettings` a `UserEntraToken` pod třemi citacemi zpráv — `CR-11`) a **`S12`** (opakování plných vět všech 5 stupňů vedle 4bodového akčního plánu a technické patičky — `CR-11`).

### 6. Čitelnost při projekci a česká typografie
Barevný kontrast základních ploch (`#0B1220` vs. `#F8FAFC` a `#F6F8FB` vs. `#0F172A`) i tabulkové číslice jsou navrženy správně, ale čitelnost a jednotu podkopávají: (a) systémová barevná emoji (`📊 📚 🌐 👥 ✅ ⚠️ ⚪`) s nejednotným vykreslením mezi macOS a Windows, (b) nekonzistentní zápis měn (`EUR` vs. `€`) mezi textem a grafy, (c) poznámky pod čarou na hraně čitelnosti (`15–16 pt`) na `S08`, `S09` a `S12`, a (d) chybějící pravidla pro české nezlomitelné mezery za jednoznakovými předložkami a v datech (`26. 11. 2026`), uvozovky `„…“` a typografický znak minus `−` (`CR-12`).

### 7. Účelnost animací a přechodů
Deset ze dvanácti slidů vyžaduje ruční krokování fragmentů (celkem ~26–28 stisků klávesy), což je při živém přepínání mezi prezentací a pěti konverzacemi ve Foundry Playgroundu kontraproduktivní. Zvláště na `S04` (během 45s běhu `v0`) a `S11` (3 kroky během 45 s před přepnutím do `Traces`) animace prezentujícího jen zdržují a při zpětném návratu v Q&A skrývají obsah (`CR-10`).

### 8. Časování v rámci 35 minut
Souhrnné časy oken odpovídají tabulce v `docs/demo-runbook.md`, avšak vnitřní rozpis slidů neodpovídá reálné latenci `gpt-6.1-sol`: u `v4` (`361,4 s` API běhu + ~25 s zadání v UI) zbývá v okně `23:00–30:00` jen ~34 s na přečtení a kontrolu výstupu v Playgroundu, u `v1` (`294,2 s`) a `v2` (`287,6 s`) jen ~40–47 s a u `S11` + `Traces` (`30:00–32:00`) je 75 s na průchod 5 stopami a 4 návratovými payloady neproveditelných (`CR-02`).

### 9. Přechody mezi prezentací a živým demem
Storyboard vynucuje až 13 přepnutí mezi prezentací a prohlížečem bez definované organizace záložek v profilu Jany, neobsahuje povinnou doslovnou větu z `docs/demo-runbook.md` pro přechod na zaznamenaný běh (*„Toto je zaznamenaný běh, ne právě dokončená živá odpověď.“*) a neřeší, co konkrétně prezentující promítne na plátno při selhání živého stupně v dnešním stavu před dokončením nahrávek `#19` (`CR-08`).

### 10. Posouzení otevřené volby prezentačního formátu
Volba **Varianty A (samostatná offline HTML prezentace v prohlížeči)** je pro toto demo koncepčně lepší než skriptovaný `.pptx` (Varianta B, kde `python-pptx` nezvládá deterministickou českou typografii ani stavové animace a vyžaduje přepínání aplikací mimo prohlížeč) i než Markdown-to-slides nástroje (Varianta C, vyžadující Node toolchain nebo omezující vlastní datové kompozice). V návrhu `v1` však Varianta A není domyslena do provozně bezpečné podoby: chybí ochrana proti `file://` CORS omezením, garance stdlib-only sestavení čitelného HTML bez minifikace, oddělené okno řečnických poznámek mimo zrcadlený projektor a pevné škálování plátna `1920×1080` při viditelné liště záložek (`CR-05`).

---

## 3. Katalog konkrétních nálezů (`CR-01` až `CR-14`)

### `CR-01` — Neověřené uzavření brány `#17`, v repozitáři nedoložený kurz `24,425 Kč/EUR` a míchání dvou kurzů mezi `S07` a `S09`
- **ID nálezu:** `CR-01`
- **Závažnost:** `ZÁVAŽNÝ (blokuje výrobu)`
- **Dotčené slidy / části:** Záhlaví dokumentu, oddíl 2, oddíl 4, `S04`, `S07`, `S08`, `S09`, `S11`
- **Kategorie:** 3. Faktická a provozní správnost
- **Popis problému a důkaz ze zdrojů:**
  1. Záhlaví `01-storyboard-v1.md` (ř. 9) prohlašuje `#17` za *„uzavřenou bránu“* a na `S09` (ř. 229–230) staví hlavní korunový výpočet na hodnotách `24,425 Kč/EUR` a `2 305 720 Kč` ze `14. 11. 2026`. V kanonických souborech repozitáře však žádný artefakt z `14. 11. 2026` neexistuje; naopak `README.md` (ř. 52, 161: *„Playground/Traces as Jana is still a separate #17 manual gate“*, *„Browser proof still pending #17“*) a `docs/demo-runbook.md` (ř. 7–9, 88: *„Traces: proposed click-by-click flow — Navigation and portal visibility unverified“*) výslovně vedou `#17` (zejména portálovou viditelnost `Traces`) jako neověřenou.
  2. Použitím kurzu `24,380 Kč/EUR` z `Run 12` na `S07` (`92 000 EUR = 2 242 960 Kč`) a jiného kurzu `24,425 Kč/EUR` na bezprostředně navazujícím `S09` (`94 400 EUR = 2 305 720 Kč`) vzniká optický rozdíl `+62 760 Kč`, ačkoliv skutečný rozdíl variant `v3` a `v4` při stejném kurzu `24,380 Kč/EUR` (`Run 12` vs. `Run 11`) činí `+58 512 Kč` (`2 242 960 Kč` vs. `2 301 472 Kč`).
  3. Na `S04` (ř. 92) a v tabulce oddílu 4 jsou natvrdo zapsána čísla verzí agentů (`karel-v0:8` atd.), přestože `docs/demo-runbook.md` (ř. 32) upozorňuje, že jde o evidenční baseline, nikoli o garanci po případném redeployi.
- **Navržená oprava pro storyboard `v2`:**
  1. Sjednotit ukázkové historické přepočty na `S07` i `S09` výhradně na zmrazenou repozitářovou evidenci `docs/evidence/issue-13-run12/` a `issue-13-run11/` (běh z `12. 11. 2026`, kurz ČNB `24,380 Kč/EUR` platný pro `11. 11. 2026`: `v3 = 2 242 960 Kč`, `v4 = 2 301 472 Kč`), s jasným štítkem, že při živém běhu Karel načte aktuálně vyhlášený fixing ČNB.
  2. Opravit formulaci o bráně `#17` (rozlišit případné uživatelské ověření Playgroundu od dosud neověřené portálové viditelnosti polí v `Traces` dle `docs/demo-runbook.md`) a nikde netvrdit hotové nahrávky `#19` ani živou akceptaci `#14` ze stopped kapacity do `GO`.
  3. Čísla verzí `:8 / :8 / :7 / :5 / :12` přesunout z viditelných nadpisů slidů do evidenční poznámky.

---

### `CR-02` — Kolize časování finále `v4` (`23:00–30:00`), prozrazení výstupů na `S10` před Playgroundem a nereálných 75 s na živé `Traces`
- **ID nálezu:** `CR-02`
- **Závažnost:** `ZÁVAŽNÝ (blokuje výrobu)`
- **Dotčené slidy / části:** Oddíl 4 (`Časování`), `S01`–`S03`, `S08`–`S10`, `S11`
- **Kategorie:** 8. Časování v rámci 35 minut
- **Popis problému a důkaz ze zdrojů:**
  - V kvalifikovaném běhu `Run 11` (`docs/evidence/issue-13-run11/README.md`, oddíl 1) trvalo dokončení `karel-v4:12` **361,4 s (`6 min 01,4 s`)** bez započtení portálové manipulace. Pokud prezentující v `23:00` přepne na `karel-v4`, založí novou konverzaci a odešle dotaz (~`25 s`), odpověď dorazí nejdříve v **`29:26`**. Na přečtení a kontrolu nejrozsáhlejší odpovědi celého dema (`61 674` tokenů, rozpad splitu, Pavel, Klaus a tři plné texty návrhů vč. kontroly `neodesláno/neuloženo`) zbývá v okně `23:00–30:00` pouhých **34 sekund**; jakékoli drobné zpomalení portálu shodí vrchol dema do cutoffu `30:00`.
  - Současně zařazení tří samostatných slidů (`S08`, `S09`, `S10`) před ukázku odpovědi v Playgroundu způsobí, že `S10` vyzradí všechny tři komunikační návrhy ještě předtím, než divák uvidí skutečný výstup Karla.
  - V okně `30:00–32:00` (`2 min`) připadá po `45 s` na slide `S11` jen **`75 s`** na živé `Traces`, kde ale `docs/demo-runbook.md` (kroky 4–6) předpokládá porovnání `v0–v4` a otevření návratových záznamů čtyř nástrojů.
- **Navržená oprava pro storyboard `v2`:**
  1. Zkrátit úvodní blok `S01–S03` z `04:00` na **`03:00`** (`S01` 35 s, `S02` 65 s, `S03` 80 s) a posunout start `v4` o minutu dříve (okno **8 minut**, např. `22:00–30:00`, případně ušetřit dalších 30 s u `v0`).
  2. Během čekání na `karel-v4` promítat pouze **dva slidy** (`S08` = 3 zprávy v M365 Jany; `S09` = přepočet splitu `94 400 EUR` a jeho ekonomická návratnost), poté přepnout přímo na živou odpověď `karel-v4` v Playgroundu a teprve po/při jejím zobrazení použít stručnou bezpečnostní kartu (`0× do_action · neodesláno · neuloženo`).
  3. V bloku `Traces` (`2,5–3 min`) nechat srovnání stupňů `v0–v4` vizuálně na slidu `S11` a v živém portálu otevřít **pouze stopu `v4` (kontrast s nulovou stopou `v0` + detail `work_iq fetch` a `0× do_action`)**.

---

### `CR-03` — Kritické informační a vizuální přetížení slidu `S06` (`v2` Foundry IQ)
- **ID nálezu:** `CR-03`
- **Závažnost:** `ZÁVAŽNÝ (blokuje výrobu)`
- **Dotčené slidy / části:** `S06`
- **Kategorie:** 5. Informační hustota
- **Popis problému a důkaz ze zdrojů:**
  - Slide `S06` (`01-storyboard-v1.md`, ř. 142–166) se pokouší na jedinou plochu 16:9 vměstnat: (1) štítek a nadpis, (2) 48hodinovou časovou osu se 4 časovými body, odpočtem `8 h 14 min` a citacemi dvou smluv, (3) vizuální porovnání `9 600 ks vs. 10 000 ks` a (4) čtyři samostatné karty plné čísel, jmen a článků (`RS-FAB-2024/017` Čl. II–IV, `RS-NWC-2023/044` Čl. III, `SM-NAK-07`, `NP-2026/118`, `Registr`, `0,5 %/den`, `44 500 Kč/den`, `10 %`, `890 000 Kč`, `8,9 mil. Kč`, `21,62 mil. Kč`, `9 600 ks`, `10 000 ks`, `9,20 €`, `92 000 €`, `2 000 000 Kč`).
  - Při dodržení minimální velikosti běžného písma `20–24 pt` ekvivalentu (oddíl 2, ř. 33) tento objem textu na jednom slidu buď přeteče mřížku, nebo donutí výrobní fázi zmenšit písmo na nečitelnou úroveň.
- **Navržená oprava pro storyboard `v2`:**
  - Využít toho, že běh `karel-v2` trvá v evidenci `287,6 s` (~`4 min 48 s`), a rozdělit `S06` na **dva čisté, tematicky oddělené slidy**:
    - **`S06` (Smluvní hodiny a penále):** 48hodinová osa uzávěrek (`26. 11. 22:14` Fabrikam `24 h`; `27. 11. 22:14` Northwind vyšší moc `48 h`) + vizuální karta smluvní pokuty pro `#4711` (`44 500 Kč/den`, strop `890 000 Kč` z `8,90 mil. Kč`).
    - **`S07` (Nákupní a schvalovací mantinely):** vizuální srovnání `9 600 ks čistý schodek (Fabric)` vs. `10 000 ks požadavek NP-2026/118` (`92 000 EUR` u Tailwindu) + pravidlo schváleného druhého zdroje (Tailwind ano / Litware jen se souhlasem Fabrikamu) + limit CFO `2 000 000 Kč` dle kurzu ČNB (`SM-NAK-07`), který plynule předá štafetu stupni `v3` (`Web IQ`).

---

### `CR-04` — Chybějící vizualizace ekonomického smyslu splitu (`+2 400 EUR` vs. penále), nejasný skok `9 600 → 10 000 ks` a měřítkový rozpor grafu na `S09`
- **ID nálezu:** `CR-04`
- **Závažnost:** `ZÁVAŽNÝ (blokuje výrobu)`
- **Dotčené slidy / části:** `S05`, `S06`, `S09`
- **Kategorie:** 2. Obchodní srozumitelnost
- **Popis problému a důkaz ze zdrojů:**
  1. **Chybějící ekonomická pointa na plátně `S09`:** Hlavní manažerský důvod, proč zaplatit u splitu `6 000 ks Tailwind + 4 000 ks Litware` o `2 400 EUR` více (`94 400 EUR` místo `92 000 EUR`), leží v `01-storyboard-v1.md` (ř. 242) pouze v řečnické poznámce. Na samotném slidu `S09` nevidí finanční ani provozní manažer srovnání: příplatek **`+2 400 EUR` (~`58,5 tis. Kč`)** za expresní leteckou dodávku Litware je menší než **1,5 dne smluvní pokuty u jediné zakázky `#4711` (`44 500 Kč/den`, strop `890 000 Kč`)** a chrání prioritní dodávku za **`8,90 mil. Kč`** před zastavením linky u zákazníka.
  2. **Geometrický rozpor skládaného grafu na `S09`:** Řádek 238 navrhuje v jedné dvojici skládaných sloupců zobrazit u `v3` šrafovaný blok `4 000 ks` a u `v4` eurové složky `55 200 € + 39 200 € = 94 400 €`. V kusech mají ale obě varianty shodný součet (`10 000 ks`), zatímco v eurech různý (`92 000 EUR` vs. `94 400 EUR`) a podíl `6 000 / 10 000` (`60,0 %`) neodpovídá podílu `55 200 / 94 400` (`58,5 %`). Jeden společný sloupcový graf by nutně zkreslil buď kusy, nebo eura.
  3. **Nevysvětlený přechod `9 600 ks` → `10 000 ks`:** V `Run 12` `v1` (`docs/evidence/issue-13-run12/README.md`, oddíl 1) počítá Karel varianty pro `9 600 ks` (`88 320 EUR` / `94 080 EUR`), kdežto od `v2`/`v3` počítá `10 000 ks` (`92 000 EUR` / `98 000 EUR`) dle `NP-2026/118`. Bez jasného obchodního vysvětlení (formálně vystavený nákupní požadavek s provozní rezervou `400 ks`, tj. méně než dvou třetin denní spotřeby `600 ks/den`) může publikum skok z `88 320 EUR` na `92 000 EUR` považovat za početní chybu asistenta.
- **Navržená oprava pro storyboard `v2`:**
  1. Na `S09` rozdělit grafiku na **dva samostatné, měřítkově čisté grafy**: (a) horizontální kapacitní pruh v **`ks`** (`6 000 ks strop Tailwindu` + `4 000 ks Litware` = `10 000 ks`), (b) nákladové srovnání v **`EUR`** (`92 000 EUR` neproveditelné vs. `94 400 EUR` proveditelný split).
  2. Přidat na `S09` výrazný **manažerský box ekonomického poměru**: `+2 400 EUR (~58,5 tis. Kč) příplatek za reálné dodání` oproti `44 500 Kč/den penále · až 890 000 Kč u #4711 · hrozba zastavení linky (zakázka 8,90 mil. Kč)`.
  3. Na slidu `Foundry IQ` výslovně vysvětlit obchodní logiku `9 600 ks` (čistý matematický schodek) vs. `10 000 ks` (již vystavený požadavek `NP-2026/118` se zaokrouhlením na výrobní dávku / rezervu `400 ks`).

---

### `CR-05` — Nedomyšlená rizika Varianty A (HTML prezentace) při `file://`, ruční editaci a zrcadlení projektoru
- **ID nálezu:** `CR-05`
- **Závažnost:** `ZÁVAŽNÝ (blokuje výrobu)`
- **Dotčené slidy / části:** Oddíl 2 (`Typografie`, `Vizuální assety`), oddíl 3 (`Volba formátu`)
- **Kategorie:** 10. Posouzení otevřené volby prezentačního formátu
- **Popis problému a důkaz ze zdrojů:**
  - Oddíl 3 (`01-storyboard-v1.md`, ř. 46–61) správně identifikuje výhody HTML prezentace vedle záložky Foundry Playgroundu oproti `.pptx` (kde `python-pptx` trpí rozpadáním českého zalamování, slabou podporou animací a nutností přepínat aplikace mimo prohlížeč) i oproti Marp/Slidev (závislost na Node toolchainu nebo omezená datová grafika). Současně ale přehlíží čtyři kritická úskalí:
    1. **Omezení protokolu `file://`:** Při otevření dvojklikem (`file:///...`) prohlížeče nastavují `origin: null` a blokují `fetch()`, `<script type="module" src="...">`, externí SVG `<use>` sprajty a v přísných konfiguracích i relativní `@font-face` WOFF2 načítání. Fallback stack `Segoe UI Variable Display, Inter, system-ui` (ř. 32) navíc na macOS padá až na `system-ui` (San Francisco), které má jinou šířku znaků než Segoe UI na Windows.
    2. **Bariéra editovatelnosti pro běžného uživatele:** Pokud je výsledný `.html` kompilovaným/minifikovaným artefaktem, netechnický prezentující v něm před vystoupením neopraví ani překlep bez vývojového prostředí; pokud by generátor vyžadoval Node/npm balíčky, poruší princip `Python runtime dependencies are stdlib-only` (`README.md`, ř. 61).
    3. **Únik řečnických poznámek na projektor:** Při zrcadlení obrazovky (běžném při ukazování záložek prohlížeče) zobrazí vestavěný panel poznámek uvnitř stránky (`N` / `S`) celý tahák včetně interních pokynů pro selhání přímo publiku v sále.
    4. **Ořez výšky při viditelné liště záložek:** Plynulé přepínání na `ai.azure.com` vyžaduje nechat viditelnou lištu záložek prohlížeče (nebo počítat se zmenšenou výškou viewportu); bez fixního plátna `1920×1080` škálovaného přes `transform: scale(...)` dojde k ořezu spodních karet či patiček.
- **Navržená oprava pro storyboard `v2`:**
  - Závazně uzamknout **Variantu A**, ale s těmito pevnými architektonickými požadavky ve storyboardu `v2`:
    1. **100% funkčnost pod `file://` bez serveru:** samonosný HTML výstup s inline `<svg>`, vloženým CSS/JS (klasický `<script>`, žádné ES module importy ani `fetch()`) a lokálně vloženým `latin-ext` WOFF2 fontem (data URI nebo ověřený lokální `@font-face` testovaný pod `file://`).
    2. **Dvouúrovňová upravitelnost (stdlib-only):** přehledný datový a textový zdroj slidů v repozitáři napojený na automatickou kontrolu faktů proti `scenario.toml` + deterministický sestavovací skript čistě v **Python 3.11+ stdlib**, který však generuje **čistě odsazené, komentované a přímo v textovém editoru upravitelné HTML** (přísný zákaz minifikace).
    3. **Oddělené okno řečnického pohledu (`P` → `window.open` se synchronizací přes `BroadcastChannel` / `localStorage`):** pro dvomonitorový režim (projektor = čistý slide 16:9, notebook = poznámky, časovač 35min runbooku a tlačítko pro zkopírování otázky); případný in-page panel (`N`) jasně označit výhradně pro nácvik.
    4. **Fixní virtuální plátno `1920×1080` s proporcionálním letterbox škálováním** (nulové scrollování uvnitř slidu i při otevřené liště záložek) a `@media print` styl pro export všech 12 plně rozbalených slidů do 16:9 PDF.

---

### `CR-06` — Rozpor pracovních pozic v `identities.py` oproti `scenario.toml` a nepřesný popis bezpečnosti Work IQ (`do_action`)
- **ID nálezu:** `CR-06`
- **Závažnost:** `STŘEDNÍ`
- **Dotčené slidy / části:** `S06`, `S08`, `S10`, `S11` + řečnické poznámky
- **Kategorie:** 3. Faktická a provozní správnost
- **Popis problému a důkaz ze zdrojů:**
  1. **Rozpor `jobTitle` v Entra ID vs. role v příběhu:** V `src/miq_demo/scenario.toml` (`[[people]]`) a ve směrnici `SM-NAK-07` (`src/miq_demo/documents.py`) má Martina Horáková roli **`CFO`** a Pavel Dvořák roli **`Zástupce CFO`**. Avšak provizní skript `src/miq_demo/identities.py` (ř. 60–61) zakládá v Entra ID uživatele s atributem `jobTitle`: Martina Horáková = **`"Vedoucí plánování výroby"`** a Pavel Dvořák = **`"Obchodní ředitel"`**. Protože prezentace nemění kód ani tenant, může se tento Entra `jobTitle` objevit v živém výstupu Work IQ nebo při rozkliknutí záznamu v `Traces`.
  2. **Zjednodušení „Work IQ pouze čtení“:** Slidy `S08` (ř. 194) a `S11` (ř. 277) označují konektor Work IQ za `(pouze čtení)`. Ve skutečnosti `src/miq_demo/connections.py` (ř. 48–49, 108–112) a `docs/work-iq.md` povolují v `allowed_tools` trojici `("do_action", "get_schema", "fetch")`, takže divák při živém pohledu do `Traces` na `S11` uvidí `do_action` ve výpisu `mcp_list_tools`! Bezpečnost je zajištěna tím, že `do_action` má nastaveno `require_approval: always`, instrukce Karla (pravidla 8, 10, 13) zakazují zápis a v akceptovaném běhu proběhlo `0×` volání `do_action` (a případná žádost o schválení na pódiu znamená zamítnutí a přechod na zálohu dle `docs/demo-runbook.md`, krok 7).
- **Navržená oprava pro storyboard `v2`:**
  1. Na slidech důsledně uvádět příběhové a směrnicové vymezení (`Martina Horáková, CFO`; `Pavel Dvořák, zástupce CFO pro schvalování dle SM-NAK-07`) a do řečnických poznámek `S08`/`S11` doplnit upozornění na katalogový `jobTitle` v Entra ID (`identities.py`), aby případný výskyt v Graph metadatech prezentující klidně vysvětlil.
  2. Na `S10` a `S11` zpřesnit popis Work IQ na: **„Čtení přes `fetch` / `get_schema`; zápisový `do_action` uzamčen povinným schválením (`require_approval: always`) · 0× voláno“**.

---

### `CR-07` — Nepřesné vymezení novinky o Klausovi na `S08`, nejasná hranice znalostí `v0` a rozbité pořadí závěru (`S11` vs. `S12`)
- **ID nálezu:** `CR-07`
- **Závažnost:** `STŘEDNÍ`
- **Dotčené slidy / části:** `S02`, `S03`, `S04`, `S08`, `S11`, `S12`
- **Kategorie:** 1. Narativní oblouk
- **Popis problému a důkaz ze zdrojů:**
  1. Na `S08` (ř. 204–205) se budí dojem, že Klaus Weber a kontakt s ním se objevují až díky `Work IQ` (`v4`). Ve smlouvě `RS-FAB-2024/017` (`src/miq_demo/documents.py`, ř. 80: `kontaktní osoba: Klaus Weber`) je však Klaus uveden už od stupně `v2`, a v kvalifikovaném běhu `Run 12` (`docs/evidence/issue-13-run12/README.md`, oddíl 2: `Contact: Klaus Weber first`) již `karel-v3` navrhuje kontaktovat Klause a píše mu neodeslaný e-mail. Skutečný posun mezi `v3` a `v4` spočívá v Klausově **e-mailu z 25. 11. 16:35** (*„December is critical“*, hrozba zastavení linky u `#4711` po `12. 12.` a výslovný požadavek **zavolat mu telefonicky jako prvnímu ještě před jakýmkoli rozhodnutím**) a v nalezení konkrétní existující schůzky *Porada vedení* v kalendáři Jany.
  2. Na `S02` vidí publikum fakta ze zákulisí (`22:14`, `CM-100`, `Fabrikam Auto`), která ale nejsou obsažena v kanonické otázce na `S03`. Pokud `S03`/`S04` tento rozdíl výslovně nepojmenuje, může publikum nechápat, proč `karel-v0` nezmiňuje Fabrikam ani `CM-100`.
  3. Přechod `S10` (příběhové finále Jany) → `S11` (technická architektura a `Traces`) → `S12` (návrat zpět k Janině poradě ve 14:00) zbytečně přeskakuje mezi příběhovou a inženýrskou rovinou.
- **Navržená oprava pro storyboard `v2`:**
  1. Na `S08` přesně formulovat 3. zprávu jako **změnu urgence a prvního kroku** (nikoli objevení jména Klause): místo pouhého písemného oznámení do `22:14` musí Jana **okamžitě telefonovat Klausovi ještě před rozhodnutím**, protože u `#4711` (`12. 12.`) hrozí zastavení linky.
  2. Na `S03`/`S04` přidat jednovětý kontrast: *„Publikum zná kontext ze S02, ale Karel v promptu dostává jen holou dvouvětou otázku.“*
  3. Seřadit závěr logicky: nejprve uzavřít příběhové rozhodnutí Jany pro poradu ve 14:00 bezprostředně po kontrole `karel-v4`, poté ukázat `Architekturu a pohled pod kapotu v Traces` a skončit čistou syntetickou obrazovkou `Hodnota kontextu v0–v4 & Q&A`.

---

### `CR-08` — Chybějící ergonomie přepínání záložek, chybějící povinná věta pro zálohu z runbooku a nepokrytý stav před `#19`
- **ID nálezu:** `CR-08`
- **Závažnost:** `STŘEDNÍ`
- **Dotčené slidy / části:** Oddíl 4, `S03`–`S11`, řečnické poznámky
- **Kategorie:** 9. Přechody mezi prezentací a živým demem
- **Popis problému a důkaz ze zdrojů:**
  - Průchod vyžaduje opakované přepínání mezi slidy a šesti pohledy ve Foundry (`karel-v0` až `karel-v4` + `Traces`). U `v0` (`44,9 s`) je přepnutí `S03 → Playground → S04 (2 kliky) → Playground → S05` zbytečně roztěkané.
  - `docs/demo-runbook.md` (Playground krok 5) předepisuje při chybě nebo vypršení časového okna říct doslovně: **„Toto je zaznamenaný běh, ne právě dokončená živá odpověď.“** Ve storyboardu `v1` tato povinná formulace zcela chybí (zatímco úvodní věta ze Stage card na `S03` citována je).
  - Tabulka oddílu 4 odkazuje u každého stupně na *„označenou zálohu `v0`–`v4`“*, avšak dle `docs/demo-runbook.md` (ř. 207–210) soubory `.mp4`/`.png` z `#19` **zatím neexistují** (`planned files, not existing assets`) a jediným existujícím záložním podkladem v repozitáři jsou zmrazené API výstupy `Run 12` a `Run 11`.
- **Navržená oprava pro storyboard `v2`:**
  1. Předepsat pevnou lištu předotevřených záložek v dedikovaném profilu Jany (`1: Prezentace`, `2–6: karel-v0..v4 s čistou novou konverzací`, `7: Traces`) ovládanou klávesovými zkratkami `Cmd+1..7` / `Ctrl+1..7` a tlačítko pro zkopírování kanonické otázky do schránky.
  2. Zklidnit přechod u `v0`: bezkrokový slide `S04` zobrazit okamžitě na ~30 s během běhu `karel-v0` a vrátit se rovnou na hotovou odpověď.
  3. Vložit do řečnických poznámek doslovnou větu **„Toto je zaznamenaný běh, ne právě dokončená živá odpověď.“** a navrhnout v HTML prezentaci volitelný **nouzový záložní překryv / appendix karty pro `v0`–`v4`** s ověřenými úryvky z `Run 12` / `Run 11` a výrazným červeno-jantarovým pruhem **`HISTORICKÝ ZÁZNAM API BĚHU (12. 11. 2026) — NIKOLI ŽIVÁ ODPOVĚĎ`**, aby byla prezentace plně provozuschopná i před dokončením `#19`.

---

### `CR-09` — Světelný „zebra efekt“ mezi `S07` a `S12` a opakování tří- až čtyřkartových rozvržení
- **ID nálezu:** `CR-09`
- **Závažnost:** `STŘEDNÍ`
- **Dotčené slidy / části:** Oddíl 2, `S02`, `S03`, `S06`–`S12`
- **Kategorie:** 4. Vizuální pestrost a soudržnost
- **Popis problému a důkaz ze zdrojů:**
  - V závěrečné třetině prezentace dochází k prudkému střídání tmavé a světlé plochy ob jeden slide: `S07` (světlý) → `S08` (**tmavý**) → `S09` (**světlý**) → `S10` (polarita neurčena) → `S11` (**světlý**) → `S12` (**tmavý**), prokládanému ještě přepínáním do rozhraní prohlížeče. U `S02`, `S03` a `S10` navíc storyboard polaritu pozadí vůbec nespecifikuje.
  - Přes proklamovaný zákaz monotónní šablony stojí polovina slidů (`S02`, `S06`, `S07`, `S08`, `S10`) na rozvržení tří nebo čtyř obdélníkových karet vedle sebe; zejména `S08` (3 karty zpráv s ikonou kanálu) a `S10` (3 karty návrhů s ikonou kanálu) působí kompozičně téměř zaměnitelně.
- **Navržená oprava pro storyboard `v2`:**
  1. Uzamknout u **každého** slidu explicitní světlou nebo tmavou polaritu bez blikání ob jeden slide — doporučeně **tmavý rámec pouze na začátku (`S01`–`S02`), v jediném dramatickém předělu otevření `v4` (`S08`) a na závěrečné syntéze**, přičemž analytické a verifikační slidy tvoří souvislé světlé bloky.
  2. Odlišit kompozici opakujících se trojic: `S02` postavit jako souvislou horizontální scénu s vazebním tokem dodavatelského řetězce (`Northwind → Contoso → Fabrikam`), `S08` jako autenticky vrstvené komunikační vlákno Jany s výrazným razítkem dopadu a kartu bezpečnosti návrhů pojmout jako horizontální kontrolní tabulku se zámkem `0× do_action`.

---

### `CR-10` — Přemíra ručně klikaných animačních kroků (~26–28 fragmentů) během živého dema
- **ID nálezu:** `CR-10`
- **Závažnost:** `STŘEDNÍ`
- **Dotčené slidy / části:** `S02`–`S11`
- **Kategorie:** 7. Účelnost animací a přechodů
- **Popis problému a důkaz ze zdrojů:**
  - Ruční krokování fragmentů na stisk klávesy je v `01-storyboard-v1.md` předepsáno na 10 z 12 slidů (`S02`: 3, `S03`: 5+1, `S04`: 2, `S05`: 3, `S06`: 3, `S07`: 2, `S08`: 3, `S09`: 3, `S10`: 2, `S11`: 3). Při živém vystoupení, kde prezentující neustále přepíná fokus klávesnice mezi Foundry Playgroundem a prezentací, představuje téměř 30 dílčích kliků vysoké riziko zapomenutého kroku, zdržení (zejména u `S04` a `S11` s 45s oknem) a nečitelných poloprázdných slidů při zpětném skoku během Q&A.
- **Navržená oprava pro storyboard `v2`:**
  - Omezit ruční krokování (`fragment step`) na **nejvýše 3–4 slidy s jasnou pointou odhalení** (celkem max. **6–8 stisků v celé prezentaci**: např. `S05` odhalení zakázek po skladu, `S08` postupné zobrazení 3 zpráv v M365 a `S09` přechod od zablokovaného plánu `v3` ke splitu `v4`).
  - Všechny ostatní slidy otevírat okamžitě kompletní s klidným automatickým CSS náběhem (`≤ 350 ms`, vypnutým při `prefers-reduced-motion`) a doplnit klávesovou zkratku pro okamžité zobrazení všech kroků při Q&A.

---

### `CR-11` — Technický a interní žargon na manažerských slidech a přehlcené schéma `S11`
- **ID nálezu:** `CR-11`
- **Závažnost:** `STŘEDNÍ`
- **Dotčené slidy / části:** `S04`, `S07`, `S08`, `S11`, `S12`
- **Kategorie:** 5. Informační hustota
- **Popis problému a důkaz ze zdrojů:**
  - Do hlavního textu obchodních a příběhových slidů pronikají nízkoúrovňové detaily testovacího rámce: na `S07` (ř. 183) *„Když stránka bez JS nevrátí aktuální výstrahy“*, na příběhovém vrcholu `S08` (ř. 203, 206) *„čtení OOO `mailboxSettings` API odepřelo“* a `UserEntraToken`, na `S04` `karel-v0:8` a v patičce `S12` interní identifikátor `hybrid-v1`.
  - Na `S11` (ř. 270–279) je navrženo **12 uzlů** včetně detailů jako `(fallback: pushed Search index stejných dokumentů, ne blob)` a `(liveCrawl: fallback/none)`, na jejichž výklad má prezentující podle vlastní poznámky (ř. 283) pouhých **45 sekund**.
  - Na `S12` (ř. 295–299) obsahuje levý sloupec příliš dlouhé věty opakující detaily předchozích slidů vedle 4bodového akčního plánu vpravo.
- **Navržená oprava pro storyboard `v2`:**
  1. Přesunout veškeré API a konfigurační detaily (`bez JS`, `mailboxSettings 400`, `UserEntraToken`, `liveCrawl: fallback/none`, `pushed Search index`, `hybrid-v1`) z příběhových slidů do řečnických poznámek (a u identit čistě na architektonický slide).
  2. Zjednodušit schéma `S11` na **max. 7–8 velkých, okamžitě čitelných bloků** (`Jana → Karel v Microsoft Foundry → 4 IQ konektory s barevným odznakem typu oprávnění → Traces`).
  3. Na závěrečném slidu zkrátit řádky kumulativního žebříku `v0–v4` na kompaktní manažerská hesla (max. 6–8 slov na stupeň).

---

### `CR-12` — Nespolehlivá systémová emoji napříč OS, nejednotný zápis měn a nedotažená česká typografie
- **ID nálezu:** `CR-12`
- **Závažnost:** `STŘEDNÍ`
- **Dotčené slidy / části:** Oddíl 2 (`Barevná paleta`, `Typografie`) a všechny slidy `S01`–`S12`
- **Kategorie:** 6. Čitelnost při projekci a česká typografie
- **Popis problému a důkaz ze zdrojů:**
  - Storyboard staví vizuální značení vrstev a stavů na znakových emoji (`📊`, `📚`, `🌐`, `👥`, `✅`, `⚠️`, `⚪`). Ta se však na macOS a Windows vykreslují odlišnou kresebnou stylizací (lesklé 3D Apple Color Emoji vs. ploché Segoe UI Emoji), což popírá požadavek identického vzhledu i estetiku *„Industrial Precision“*.
  - Zápis měn kolísá napříč storyboardem i uvnitř téhož slidu: na `S09` se v textu píše `94 400 EUR` (ř. 226), ale v popisu grafu `55 200 € + 39 200 € = 94 400 €` (ř. 238); `S06` a `S12` píší `92 000 €`, zatímco `S07` `92 000 EUR`.
  - Spodní hranice písma `15–16 pt` pro poznámky pod čarou (`S08`, `S09`, `S12`) je pro projekci ze zadních řad příliš drobná. V typografických pravidlech navíc chybí ošetření jednoznakových českých předložek (`v`, `s`, `k`, `z`, `o`, `u`, `i`, `a`), pevných mezer v českých datech a článcích (`26.\u00a011.\u00a02026`, `Čl.\u00a0II`, `č.\u00a04711` — jak je správně generuje `src/miq_demo/documents.py`), českých uvozovek `„…“` a znaku minus `−` (`U+2212`).
- **Navržená oprava pro storyboard `v2`:**
  1. Nahradit systémová emoji v UI prezentace **autorskými vektorovými SVG ikonami** ve 4 sémantických barvách (znaková emoji ponechat jen v doslovných citacích textu Karla).
  2. Sjednotit zápis měn v celé prezentaci (doporučeně `Kč` a `EUR` v textech i grafech, s českou desetinnou čárkou `9,20\u00a0EUR/ks` a kurzem `24,380\u00a0Kč/EUR`).
  3. Zvýšit minimální velikost veškerého textu na plátně na ekvivalent **`≥ 18 pt` (`≥ 24 px` při `1920×1080`)**, poznámky pod čarou ze slidů odstranit do řečnického pohledu a zařadit automatickou typografickou normalizaci českých pevných mezer, uvozovek `„…“`, pomlček `–` a minusu `−`.

---

### `CR-13` — Nevysvětlená časová posloupnost ohrožených zakázek na `S05` (`#4712` splatná dříve než `#4711`)
- **ID nálezu:** `CR-13`
- **Závažnost:** `DROBNÝ`
- **Dotčené slidy / části:** `S05`
- **Kategorie:** 2. Obchodní srozumitelnost
- **Popis problému a důkaz ze zdrojů:**
  - Graf na `S05` řadí 6 otevřených zakázek sestupně podle hodnoty v Kč, takže nahoře je `#4711` (`8,90 mil. Kč`, termín `12. 12. 2026`) a pod ní `#4712` (`4,10 mil. Kč`, termín **`8. 12. 2026`** — tedy o 4 dny dříve), zatímco poslední `#4723` má termín až `29. 12. 2026` (`scenario.toml`, `[[orders]]`). Pozorný divák se zeptá, která zakázka narazí po vyčerpání 5denního skladu (`~1. 12.`) jako první a proč je v ohrožení i zakázka z `29. 12.`.
- **Navržená oprava pro storyboard `v2`:**
  - Ponechat řazení podle hodnoty v Kč (kvůli dominanci `#4711`), ale u `#4712` doplnit stručný štítek *„nejbližší termín dodání (8. 12.)“* a u skladové bilance jasně uvést logiku datového modelu Fabricu: zásoba K-200 dojde za `5 dní` a `21denní` výpadek dodávek narušuje výrobní plán všech `6` otevřených zakázek v portfoliu.

---

### `CR-14` — Upřesnění slibu „Živé demo“ na `S01` a provozních hranic `#14` v doprovodných pokynech
- **ID nálezu:** `CR-14`
- **Závažnost:** `DROBNÝ`
- **Dotčené slidy / části:** `S01`, oddíl 4 (`Synchronizace s runbookem`)
- **Kategorie:** 3. Faktická a provozní správnost
- **Popis problému a důkaz ze zdrojů:**
  - Metadatový štítek na `S01` (ř. 74: `Živé demo v češtině (35 min)`) bez výhrady slibuje živé provedení, ačkoliv `docs/demo-runbook.md` (ř. 49–50) výslovně uvádí: *„If rehearsed portal latency cannot fit this schedule, present recorded rungs explicitly instead of promising all five live.“*
  - V provozním rámování oddílu 4 zároveň chybí varování z `README.md` a `docs/demo-runbook.md`, že příkaz `miq_demo.demo_day` (`#14`) nemá živou akceptaci ze zastavené kapacity do stavu `GO` (končí na `NEEDS-REVIEW` do ručního posouzení webových zdrojů) a v `T-10` se nesmí spouštět reset/reseed (který by mimo jiné rušil/rozesílal pozvánky na schůzku Pavlovi a Lukášovi).
- **Navržená oprava pro storyboard `v2`:**
  - Upravit štítek na `S01` na věcnější `Praktická ukázka v češtině · 35 min` (nebo v řečnické poznámce `S01` výslovně uvést pravidlo přiznaného kombinovaného režimu, pokud některý stupeň nahradí označený záznam) a v provozní tabulce storyboardu `v2` uvést přesné hranice `#14`, `#17` a `#19`.

---

## 4. Závěrečný verdikt před výrobou

**Verdikt: Storyboard `v1` NEUVOLŇOVAT k přímé výrobě slidů; vyžadována revize do `03-storyboard-v2.md`.**

Výroba samotné prezentace může začít teprve tehdy, až upravený storyboard `v2` průkazně zapracuje:
1. **Všech 5 závažných blokujících nálezů (`CR-01` až `CR-05`):**
   - sjednocení všech historických kurzových příkladů na repozitářovou evidenci `Run 12` / `Run 11` (`24,380 Kč/EUR` z `11. 11. 2026`), odstranění neověřených tvrzení o uzavření `#17` / existenci `#19` a odstranění čísel verzí `:8/:7/:5/:12` z nadpisů slidů (`CR-01`),
   - reálnou úpravu časování pro `v4` (`361,4 s` běhu) a `Traces`, odstranění spoileru 3 konceptů před ukázkou živé odpovědi `karel-v4` a zúžení živého průchodu `Traces` na realistický rozsah (`CR-02`),
   - rozdělení nebo radikální odlehčení přetíženého slidu `S06` (`CR-03`),
   - doplnění vizuálního srovnání příplatku `+2 400 EUR` oproti sankcím (`44 500 Kč/den`, strop `890 000 Kč`) a zastavení linky u `#4711`, oddělení měřítek `ks` a `EUR` na `S09` a obchodní vysvětlení `9 600 ks vs. 10 000 ks` (`CR-04`),
   - uzamčení technické specifikace Varianty A: 100% funkčnost pod `file://` bez `fetch()`/ES modulů/CDN, stdlib-only generování čistě čitelného a přímo editovatelného HTML bez minifikace, oddělené okno řečnických poznámek (`window.open`) a fixní škálované plátno `1920×1080` s podporou tisku do PDF (`CR-05`).
2. **Všech 7 středních nálezů (`CR-06` až `CR-12`):**
   - ošetření rozporu `jobTitle` v `identities.py` vs. `scenario.toml` a přesný popis brány `do_action` (`CR-06`),
   - zpřesnění novinky u Klause Webera na `S08`, vyjasnění vstupního kontextu `v0` a seřazení závěrečných slidů (`CR-07`),
   - ergonomii záložek v profilu Jany, doplnění povinné doslovné věty pro přechod na zaznamenaný běh z `docs/demo-runbook.md` a nouzové historické karty pro stav před `#19` (`CR-08`),
   - uklidnění střídání tmavých/světlých pozadí a rozbití opakujících se tříkartových rozvržení (`CR-09`),
   - redukci ručního krokování animací z ~28 kroků na max. 6–8 účelných odhalení (`CR-10`),
   - vyčištění manažerských slidů od nízkoúrovňového API žargonu a zjednodušení schématu `S11` na 7–8 bloků (`CR-11`),
   - náhradu systémových emoji vlastními SVG ikonami, sjednocení zápisu měn (`EUR` / `Kč`), zvýšení spodní hranice písma na `≥ 18 pt` ekvivalentu a vynucení české typografie (`CR-12`).
3. Zapracování drobných zpřesnění `CR-13` a `CR-14` je doporučeno v rámci téže revize `v2`, protože nevyžaduje navýšení rozsahu práce a zvyšuje důvěryhodnost vystoupení.