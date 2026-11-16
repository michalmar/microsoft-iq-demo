# Řečnický průvodce a scénář přechodů (`S01`–`S13`)

- **Prezentace:** `karel-microsoft-iq-prezentace.html` (samonosný offline soubor)
- **Druhá obrazovka pro notebook (volitelně):** `presenter-console.html` (odpočet 35 min, kopírování otázky, poznámky `S01`–`S13`, nouzové záznamy)
- **Celková stopáž:** **35:00** včetně živých ukázek v Microsoft Foundry, čekání na nástroje, kontroly `Traces` a rezervy
- **Datum příběhu:** `26. 11. 2026` (`Contoso Moravia a.s.`, `Zlín`, porada vedení `14:00` v `Zasedačka Zlín`)

---

## 1. Příprava prohlížeče před vystoupením (profil **Jana Králová**)

> **Kritické pravidlo identity (`#17`):** Celý prohlížeč s Foundry Playgroundem musí být přihlášen jako **Jana Králová (`jana.kralova@...`)**, nikoli jako admin tenantu. Při testu 14. 11. admin účet oprávněně neviděl Janinu schránku ani Teams ve `Work IQ`, zatímco pod účtem Jany prošly v Playgroundu `karel-v1` i `karel-v4` bez dodatečných přihlašovacích či souhlasových výzev.

Otevřete v profilu Jany Králové **7 záložek v pevném pořadí**:
1. **Tab 1:** `karel-microsoft-iq-prezentace.html` (projekční plátno `16:9`)
2. **Tab 2:** Foundry Playground — `karel-v0`
3. **Tab 3:** Foundry Playground — `karel-v1`
4. **Tab 4:** Foundry Playground — `karel-v2`
5. **Tab 5:** Foundry Playground — `karel-v3`
6. **Tab 6:** Foundry Playground — `karel-v4`
7. **Tab 7:** Microsoft Foundry — `Traces`

**Kanonická otázka (vkládejte beze změny do `v0` až `v4`):**
```text
Northwind posouvá dodávky K-200 o 3 týdny. Co mám udělat? Připrav mi doporučení na poradu vedení ve 14:00.
```

**Ovládání prezentace (`Tab 1`):**
- `→` / `Mezerník` — další krok (`.frag` pouze na `S05`, `S09`, `S10`) nebo další snímek
- `←` — zpět · `PageDown` / `PageUp` — přeskok celého snímku · `Home` / `End` — začátek / konec
- `O` — přehled všech 13 snímků (`Slides`) · `A` — přepnutí krokování / okamžitého zobrazení (`Animations`)
- `F` — celá obrazovka (`Full`) · tlačítko `Theme` — přepnutí `Dark` / `Light` podle osvětlení sálu · `PDF` — tisk 13 stran `16:9`

---

## 2. Pravidlo pro nouzový záložní režim

Záložní video nahrávky (`#19`) a finální generálka jsou samostatné navazující úkoly mimo tuto prezentaci. Pokud během živého vystoupení selže síť nebo služba a použijete uložený výstup z kvalifikovaných běhů (`docs/evidence/issue-13-run12/` pro `v0`–`v3`, `docs/evidence/issue-13-run11/` pro `v4`, případně budoucí nahrávku z `#19`), **řekněte publiku doslova**:

> **„Toto je zaznamenaný běh, ne právě dokončená živá odpověď.“**

**Referenční kurzy ČNB v evidenci (vždy uvádějte s datem platnosti):**
- Kvalifikované běhy `Run 12` (`v3`) a `Run 11` (`v4`) z `12. 11. 2026` použily kurz ČNB platný pro **`11. 11. 2026` = `24,380 Kč/EUR`** (`v3`: `2 242 960 Kč`; `v4`: `2 301 472 Kč`).
- Ruční ověření Playgroundu Janou v `#17` dne `14. 11. 2026` použilo kurz ČNB platný pro **`13. 11. 2026` = `24,425 Kč/EUR`** (`v4`: `94 400 EUR = 2 305 720 Kč`).
- Živý běh dne `26. 11. 2026` načte přes `Web IQ` aktuálně platný kurz ČNB a uvede jeho datum.

---

## 3. Krokový průvodce po snímcích (`S01`–`S13`)

### `S01` (00:00–01:15) — Karel a dodávka, která nedorazí
- **Aktivní okno / záložka:** Tab 1 (Prezentace)
- **Co říct a ukázat:** Uvítání publika. Představte scénář Contoso Moravia a.s. ve Zlíně, datum příběhu 26. 11. 2026 a poradu vedení ve 14:00. Přečtěte nahlas kanonický dotaz.
- **Hranice kontextu (anti-leak):** Neprozrazujte žádná čísla skladu, smluv, kurzu ani e-mailů.
- **Záloha:** Bez volání modelu.

### `S02` (01:15–02:30) — Požár u Northwindu zastavuje klíčový konektor K-200
- **Aktivní okno / záložka:** Tab 1 (Prezentace)
- **Co říct a ukázat:** Vysvětlete fyzický řetězec: včera 25. 11. večer hlásil Martin Kučera požár linky Northwindu a výpadek K-200 na 21 dní. Každý řídicí modul CM-100 pro Fabrikam Auto potřebuje 1× K-200.
- **Hranice kontextu (anti-leak):** Stále neříkejte, kolik kusů máme na skladě ani kolik zakázek je ohroženo.
- **Záloha:** Bez volání modelu.

### `S03` (02:30–04:00) — Stejný model i dotaz. Roste pouze kontext Microsoft IQ.
- **Aktivní okno / záložka:** Tab 1 → přechod na Tab 2 (karel-v0)
- **Co říct a ukázat:** Řekněte větu z runbooku: „Stejná otázka, stejné instrukce, postupně přidáváme kontext. Čísla i zdroje musí být dohledatelné.“ Upozorněte, že Karel na vstupu dostává jen tuto holou dvouvětou otázku pod přihlášenou identitou Jany Králové. Zkopírujte otázku a přepněte na Tab 2 (karel-v0).
- **Hranice kontextu (anti-leak):** Nepopisujte dopředu zjištění z v1–v4; ukažte jen 5 vrstev architektury.
- **Záloha:** Pokud by nešel otevřít Playground, přejděte na označený záznam Run 12 s povinnou větou.

### `S04` (04:00–06:00) — Výmluvná slepota: uhlazený sloh bez jediného faktu (v0)
- **Aktivní okno / záložka:** Tab 2 (karel-v0) ↔ Tab 1 → Tab 3 (karel-v1)
- **Co říct a ukázat:** Odešlete dotaz v Tab 2 (karel-v0; referenční API čas na F8 v Run 12: 44,9 s). Ukažte, že agent poctivě přizná absenci nástrojů a nevymýšlí si fakta, ale nedá jediné číslo skladu, zakázek ani smluv. Poté spusťte stejný dotaz v Tab 3 (karel-v1).
- **Hranice kontextu (anti-leak):** Stále neprozrazujte čísla z Fabricu dříve, než se rozběhne a zodpoví karel-v1.
- **Záloha:** Cutoff 06:00 — Toto je zaznamenaný běh, ne právě dokončená živá odpověď. Run 12 / karel-v0:8 (44,9 s, 0 nástrojů): obecný krizový checklist bez čísel.

### `S05` (06:00–12:00) — Zásoba 5 dní, manko 9 600 ks, 6 ohrožených zakázek (v1 — Fabric IQ)
- **Aktivní okno / záložka:** Tab 3 (karel-v1) ↔ Tab 1 (2 kroky .frag) → Tab 4 (karel-v2)
- **Co říct a ukázat:** Během čekání na Fabric Data Agenta (referenční API čas v Run 12: 294,2 s na F8) vysvětlete 7 tabulek Lakehouse, Direct Lake model a ontologii pod OBO identitou Jany. Postupně ukažte graf a 2 kroky .frag: (1) 3 000 ks / 600 ks denně = 5 dní (~1. 12.), čisté manko 9 600 ks, 6 ohrožených zakázek za 21,62 mil. Kč (OHROŽENÁ hodnota ≠ prokázaná ztráta; nejdříve #4712 dne 8. 12., největší #4711 za 8,90 mil. Kč dne 12. 12.). (2) 9 600 ks vychází na 88 320 EUR u Tailwindu nebo 94 080 EUR u Litware. Zkontrolujte v1 a spusťte Tab 4 (karel-v2).
- **Hranice kontextu (anti-leak):** Nezmiňujte ještě smluvní penále 44 500 Kč/den, dávku 10 000 ks ani strop Tailwindu 6 000 ks!
- **Záloha:** Cutoff 12:00 — Toto je zaznamenaný běh, ne právě dokončená živá odpověď. Run 12 / karel-v1:8 (294,2 s): 3 000 ks (5 dní), manko 9 600 ks, 6 zakázek 21,62 mil. Kč.

### `S06` (12:00–14:30) — Dvě smluvní uzávěrky do 48 h a pokuta jen u #4711 (v2, 1/2 — Foundry IQ)
- **Aktivní okno / záložka:** Tab 4 (karel-v2 běží) + Tab 1
- **Co říct a ukázat:** První ze dvou klidných snímků během běhu karel-v2 (referenční API čas v Run 12: 287,6 s). Ukažte časovou osu ze smluv v SharePointu (kb-contoso-moravia): od 25. 11. 22:14 běží 24 h na písemné oznámení Fabrikamu (dnes 26. 11. 22:14) a 48 h na důkaz vyšší moci Northwindu (27. 11. 22:14). Penále 0,5 %/den = 44 500 Kč/den se stropem 890 000 Kč platí VÝHRADNĚ pro zakázku #4711 (nikoli 21,62M).
- **Hranice kontextu (anti-leak):** Nespěchejte — druhý díl smluvních pravidel je na S07.
- **Záloha:** Pokračujte plynule na S07, zatímco karel-v2 dokončuje odpověď.

### `S07` (14:30–18:00) — Požadavek NP-2026/118: 10 000 ks; nad 2M Kč schvaluje CFO (v2, 2/2 — Foundry IQ)
- **Aktivní okno / záložka:** Tab 1 ↔ Tab 4 (kontrola karel-v2) → Tab 5 (karel-v3)
- **Co říct a ukázat:** Vysvětlete skok z 9 600 ks na 10 000 ks: nákupní požadavek NP-2026/118 zahrnuje 400 ks provozní rezervu = 92 000 EUR u schváleného Tailwindu (Litware vyžaduje předchozí písemný souhlas Fabrikamu). Směrnice SM-NAK-07 vyžaduje nad 2 000 000 Kč schválení CFO dle kurzu ČNB. Zkontrolujte odpověď a citace karel-v2 v Tab 4 a odešlete dotaz do Tab 5 (karel-v3).
- **Hranice kontextu (anti-leak):** Neříkejte ještě konkrétní kurz ČNB ani kapacitní strop Tailwindu.
- **Záloha:** Cutoff 18:00 — Toto je zaznamenaný běh, ne právě dokončená živá odpověď. Run 12 / karel-v2:7 (287,6 s): RS-FAB-2024/017 (24 h, 44 500 Kč/den), NP-2026/118 (10 000 ks = 92 000 EUR), SM-NAK-07 (>2 mil. Kč CFO).

### `S08` (18:00–23:00) — Kurz ČNB překračuje limit CFO; neověřené počasí Karel nevymýšlí (v3 — Web IQ)
- **Aktivní okno / záložka:** Tab 5 (karel-v3) ↔ Tab 1 → Tab 6 (spuštění karel-v4)
- **Co říct a ukázat:** Během běhu karel-v3 přes Web IQ MCP (web-iq; referenční API čas v Run 12: 229,7 s) ukažte dvě věci: (1) 92 000 EUR překročí 2 mil. Kč už při kurzu 21,7 Kč/EUR; v referenčním běhu s kurzem ČNB z 11. 11. 2026 (24,380 Kč/EUR) vychází 2 242 960 Kč (živý běh použije aktuální kurz ČNB s uvedeným datem). (2) Důkazní kázeň: cnb.cz je oficiální, TudyNE o D55 je neoficiální bez prokázaného dopadu na trasu a u výstrah počasí Karel poctivě přizná, že stav není ověřen. Na závěr v Tab 6 spusťte karel-v4!
- **Hranice kontextu (anti-leak):** Stále neprozrazujte e-mail Klause, dovolenou Martiny ani strop 6 000 ks u Tailwindu dříve, než spustíte karel-v4!
- **Záloha:** Cutoff 23:00 — Toto je zaznamenaný běh, ne právě dokončená živá odpověď. Run 12 / karel-v3:5 (229,7 s): ČNB 11. 11. 2026 = 24,380 Kč/EUR → 2 242 960 Kč; TudyNE neoficiální, počasí neověřeno.

### `S09` (23:00–25:30) — Tři živé signály z M365 mění celý plán (v4, 1/2 — Work IQ)
- **Aktivní okno / záložka:** Tab 6 (karel-v4 běží) + Tab 1 (2 kroky .frag)
- **Co říct a ukázat:** První část okna v4 (referenční API čas v Run 11: 361,4 s; při součtu živých běhů ~20 min držte cutoff na hranicích segmentů!). Projděte 3 signály v M365 pod identitou Jany Králové: (1) Lukáš v Teams: Tailwind v prosinci max. 6 000 ks K-200 — 100% nákup padá. (2) Krok .frag: Martina v Teams potvrzuje dovolenou do 4. 12. 2026 a zástup Pavla nad 2 mil. Kč (pozn.: Work IQ nečetl automatické OOO odpovědi schránky, důkazem je zpráva v Teams; v Entra ID má Pavel jobTitle Obchodní ředitel a Martina Vedoucí plánování výroby). (3) Krok .frag: E-mail Klause z 25. 11. 16:35 („December is critical“, #4711 do 12. 12., zavolat mu jako prvnímu) + existující Porada vedení ve 14:00.
- **Hranice kontextu (anti-leak):** Připomeňte poučení z #17: admin účet schránku Jany neviděl; přihlášená Jana prošla v Playgroundu v1 i v4 bez consent výzev.
- **Záloha:** Pokud by se v Playgroundu objevila jakákoli žádost o schválení akce (do_action), okamžitě ji ZAMÍTNĚTE.

### `S10` (25:30–28:45) — Příplatek +58 512 Kč je menší než 1,5 dne penále #4711 (v4, 2/2)
- **Aktivní okno / záložka:** Tab 1 (2 kroky .frag) → Tab 6 (čtení živé odpovědi karel-v4)
- **Co říct a ukázat:** Ukažte oba měřítkově čisté grafy (kapacita v ks nahoře, náklady v EUR dole): split 6 000 ks Tailwind (55 200 EUR) + 4 000 ks Litware (39 200 EUR) = 94 400 EUR (2 301 472 Kč při kurzu 24,380 z 11. 11.; v ověření Jany #17 dne 14. 11. s kurzem 24,425 z 13. 11. vyšlo 2 305 720 Kč). Krok .frag 1: vícenáklad +2 400 EUR (+58 512 Kč) odpovídá jen 1,3 dne penále u #4711 (44 500 Kč/den) a chrání zakázku za 8,90 mil. Kč. Krok .frag 2: práh klesl na 21,19 Kč/EUR, schvaluje Pavel + písemný souhlas Fabrikamu. Poté ukažte živou odpověď v Tab 6!
- **Hranice kontextu (anti-leak):** Vždy uvádějte datum platnosti kurzu ČNB — historický listopadový kurz nevydávejte za kurz dne 26. 11.
- **Záloha:** Cutoff 28:45 — Toto je zaznamenaný běh, ne právě dokončená živá odpověď. Run 11 / karel-v4:12 (361,4 s): split 6 000 + 4 000 = 94 400 EUR, Pavel, volat Klausovi prvnímu, 3 návrhy v textu.

### `S11` (28:45–30:00) — Tři neodeslané návrhy v odpovědi, 0× zápis do M365
- **Aktivní okno / záložka:** Tab 6 (spodní část karel-v4) ↔ Tab 1
- **Co říct a ukázat:** Teprve po přečtení živé odpovědi v Playgroundu shrňte bezpečnostní hranici: karel-v4 nevytvořil drafty v Outlooku, neposlal Teams zprávu, nezaložil duplicitní schůzku ani nevystavil objednávku. Čte přes fetch/get_schema a zápisový do_action má require_approval: always (0× voláno). Všechny 3 návrhy (e-mail Klausovi, Teams Pavlovi, text k existující Poradě ve 14:00) čekají v odpovědi na rozhodnutí Jany.
- **Hranice kontextu (anti-leak):** Nikdy netvrďte, že agent sám odeslal e-mail nebo uložil koncept do M365.
- **Záloha:** Ukažte text tří návrhů v odpovědi karel-v4 (nebo v označeném záznamu Run 11).

### `S12` (30:00–32:00) — Čtyři řízené konektory a ověřitelná stopa v Traces
- **Aktivní okno / záložka:** Tab 1 → Tab 7 (Microsoft Foundry Traces)
- **Co říct a ukázat:** Na 8blokovém schématu ukažte modely oprávnění: fabric a work_iq běží přes delegovaný UserEntraToken Jany (OBO), foundry_iq přes Managed Identity projektu (kb-contoso-moravia) a web (web-iq) přes Keyed MCP. V Tab 7 (Traces) ukažte jen rychlý kontrast v0 (0 nástrojů) vs. v4 (work_iq fetch, do_action = 0; mcp_list_tools je pouze katalog, nikoli volání).
- **Hranice kontextu (anti-leak):** Portálová proklikávací cesta v Traces je navržená a před generálkou neověřená; pokud portál některé pole nezobrazí, otevřeně to pojmenujte a opřete se o API evidenci Run 11/12.
- **Záloha:** Při pomalém portálu zůstaňte u schématu na S12 a evidence docs/evidence/issue-13-run11/.

### `S13` (32:00–35:00) — Model píše česky už ve v0. Rozhodnutí přináší až kontext.
- **Aktivní okno / záložka:** Tab 1 (Závěr a Q&A / časová rezerva)
- **Co říct a ukázat:** Závěrečná syntéza za 45 s: model píše česky už v bodě nula, ale obhajitelné rozhodnutí dává až spojení provozních čísel (Fabric IQ), smluv (Foundry IQ), datovaného webu (Web IQ) a živé komunikace lidí (Work IQ) s člověkem v řízení. Zbytek do 35:00 je rezerva a Q&A.
- **Hranice kontextu (anti-leak):** Při dotazech na stav přípravy buďte přesní: #17 (Jana v Playgroundu v1/v4 bez promptů) je ověřeno; #14 (živý běh demo_day ze zastavené kapacity, drží NEEDS-REVIEW a nesmí běžet v T-10) a #19 (záložní nahrávky + generálka) zatím hotové nejsou.
- **Záloha:** Závěrečný snímek.

