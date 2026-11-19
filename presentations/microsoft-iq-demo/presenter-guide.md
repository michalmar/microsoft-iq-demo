# Řečnický průvodce — Od jednoho agenta k řízenému prostředí (Work IQ, Fabric IQ, Foundry IQ a Web IQ) (`S01`–`S17`)

- **Akce a datum:** `Frontier Transformation day` (`26. 11. 2026`)
- **Prezentace:** `karel-microsoft-iq-prezentace.html` (samonosný offline soubor, 17 snímků: `S01` titulní snímek + `S02`–`S03` úvod do Microsoft IQ + `S04`–`S16` příběh Karel + `S17` platformní závěr Microsoft Agent 365)
- **Druhá obrazovka pro notebook (volitelně):** `presenter-console.html` (odpočet 35 min, kopírování otázky, poznámky `S01`–`S17`, nouzové záznamy)
- **Celková stopáž:** **35:00** v 100% souladu s `docs/demo-runbook.md` (`00:00–04:00` titul + úvod Microsoft IQ + zasazení příběhu, `04:00–30:00` živé běhy `v0`–`v4`, `30:00–32:00` `Traces`, `32:00–35:00` shrnutí Karel + závěr Agent 365 + Q&A rezerva)
- **Datum příběhu:** `26. 11. 2026` (`Contoso Moravia a.s.`, `Zlín`, porada vedení `14:00` v `Zasedačka Zlín`)

---

## 1. Příprava prohlížeče před vystoupením (profil **Jana Králová**)

> **Kritické pravidlo identity (`#17`):** Celý prohlížeč s Foundry Playgroundem musí být přihlášen jako **Jana Králová (`jana.kralova@...`)**, nikoli jako admin tenantu. Při testu 14. 11. admin účet oprávněně neviděl Janinu schránku ani Teams ve `Work IQ`, zatímco pod účtem Jany prošly v Playgroundu `karel-v1` i `karel-v4` bez dodatečných přihlašovacích či souhlasových výzev.

Otevřete v profilu Jany Králové **7 záložek v pevném pořadí**:
1. **Tab 1:** `karel-microsoft-iq-prezentace.html` (projekční plátno `16:9`, před příchodem publika svítí titulní `S01`)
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
- `→` / `Mezerník` — další krok (`.frag` pouze na `S08`, `S12`, `S13`) nebo další snímek
- `←` — zpět · `PageDown` / `PageUp` — přeskok celého snímku · `Home` / `End` — začátek / konec
- `O` — přehled všech 17 snímků (`Slides`) · `A` — přepnutí krokování / okamžitého zobrazení (`Animations`)
- `F` — celá obrazovka (`Full screen`) · tlačítko `Light` / `Dark` — přepnutí motivu podle osvětlení sálu · `PDF` — tisk 17 stran `16:9`

---

## 2. Oficiální šíře platformy Microsoft IQ (L200) vs. co reálně běží v demu Karel

| Oblast | Oficiální tvrzení v L200 Customer Pitch Deck | Co je skutečně použito v našem demu Karel (`Contoso Moravia a.s.`) |
|---|---|---|
| **Work IQ** | Generally available (Slide 15, 18, 23): signály z e-mailů, schůzek, chatů, dokumentů a procesů v M365; rozhraní Chat, Context, Tools, Workspaces přes A2A, MCP, REST. | Work IQ MCP server pod delegovanou identitou Jany (UserEntraToken / OBO): čtení e-mailů, Teams a kalendáře (fetch, get_schema); zápisový do_action je uzamčen require_approval = "always" (0× voláno). Pozn.: automatické OOO odpovědi (automaticRepliesSetting) Work IQ v tenantu nečetl — dovolená Martiny je doložena v Teams. |
| **Fabric IQ** | GA základ OneLake a Power BI Semantic Models (Slide 28–29); Ontology v Public preview (Slide 30, 34); Data Agents, Operations Agents, Graph a reálný čas. | Fabric Data Agent (preview-runtime) pod OBO identitou Jany nad Lakehouse, Direct Lake sémantickým modelem a ontologií (čtení skladu, BOM, zakázek a dodavatelů; žádné automatické provozní zápisy). |
| **Foundry IQ** | Public preview (Slide 40–45): znovupoužitelné znalostní báze napříč SharePointem, OneLake, Blob, webem a MCP + Agentic RAG respektující oprávnění uživatele. | Znalostní báze kb-contoso-moravia v Azure AI Search připojená přes sdílenou ProjectManagedIdentity (nikoli osobní OBO token Jany; se zdokumentovaným autorizovaným Search index fallbackem) nad dokumenty ze SharePointu. |
| **Web IQ** | Available for select Azure Customers (Slide 51–52): 5 grounding API (Web, News, Images, Video, Browse) s citacemi a izolací podnikových dat. | web-iq MCP server (Keyed MCP) pro textové a zpravodajské dotazy (kurz ČNB s datem platnosti, veřejné dopravní informace; Browse s liveCrawl=fallback, zdokumentovaný fallback WEB_PROVIDER=bing; bez obrazu a videa). |
| **Governance** | Trust is the foundation (Slide 54) + řídicí rovina Microsoft Agent 365 (Slide 56–63: Observe / Govern / Secure — viz závěrečný snímek S17). | Řízení v Microsoft Foundry pro Contoso Moravia a.s.: delegovaná identita Entra (OBO), schvalovací brána require_approval: always (0× zápis) a auditní stopa volání v Foundry Traces (Agent 365 je na S17 představen jako cílová platformní rovina pro flotilu agentů, nikoli nasazený prvek tenantu miq-demo). |

---

## 3. Pravidlo pro nouzový záložní režim

Záložní video nahrávky (`#19`) a finální generálka jsou samostatné navazující úkoly mimo tuto prezentaci. Pokud během živého vystoupení selže síť nebo služba a použijete uložený výstup z kvalifikovaných běhů (`docs/evidence/issue-13-run12/` pro `v0`–`v3`, `docs/evidence/issue-13-run11/` pro `v4`, případně budoucí nahrávku z `#19`), **řekněte publiku doslova**:

> **„Toto je zaznamenaný běh, ne právě dokončená živá odpověď.“**

**Referenční kurz ČNB v repozitářové evidenci (vždy uvádějte s kurzem i datem platnosti):**
- Kvalifikované běhy `Run 12` (`v3`) a `Run 11` (`v4`) z `12. 11. 2026` použily kurz ČNB platný pro **`11. 11. 2026` = `24,380 Kč/EUR`** (`v3`: `2 242 960 Kč`; `v4`: `2 301 472 Kč`).
- Živý běh dne `26. 11. 2026` načte přes `Web IQ` aktuálně platný kurz ČNB (vyhlašovaný v pracovní dny po `14:30`) a uvede jeho datum platnosti.

---

## 4. Krokový průvodce po snímcích (`S01`–`S17`)

### `S01` (00:00–00:20) — Od jednoho agenta k řízenému prostředí (Work IQ, Fabric IQ, Foundry IQ a Web IQ)
- **Aktivní okno / záložka:** Tab 1 (Titulní snímek — Frontier Transformation day, promítáno před zahájením)
- **Co říct a ukázat:** Uvítání publika na akci Frontier Transformation day (26. 11. 2026). Představte hlavní téma vystoupení: posun od jednoho izolovaného agenta k řízenému podnikovému prostředí nad čtyřmi pilíři kontextu (Work IQ, Fabric IQ, Foundry IQ a Web IQ) s přesahem do cílové řídicí roviny Microsoft Agent 365.
- **Hranice kontextu (anti-leak):** Neprozrazujte dopředu žádná čísla ze scénáře Karel ani nepoužívejte nepodložené tržní prognózy.
- **Záloha:** Bez volání cloudu.

### `S02` (00:20–01:05) — AI agent je tak spolehlivý, jak hluboký má firemní kontext
- **Aktivní okno / záložka:** Tab 1 (Prezentace — koncepční snímek Microsoft IQ)
- **Co říct a ukázat:** Vysvětlete ústřední myšlenku Microsoft IQ (dle L200 Slide 2, 11, 54): samotný jazykový model firmu nezná; nejlepší kolegové jsou produktivní díky sdílenému kontextu o lidech a spolupráci, stavu a akcích byznysu a kurátorovaných znalostech. Microsoft IQ dává tutéž vrstvu inteligence a důvěry (oprávnění, plná dohledatelnost, centrální governance) lidem i AI agentům.
- **Hranice kontextu (anti-leak):** Nepoužívejte nepodložené tržní prognózy a ještě neprozrazujte žádná čísla ze scénáře Karel.
- **Záloha:** Bez volání cloudu.

### `S03` (01:05–02:00) — Čtyři pilíře kontextu pro lidi i agenty (Work IQ, Fabric IQ, Foundry IQ, Web IQ)
- **Aktivní okno / záložka:** Tab 1 (Prezentace — 4 pilíře Microsoft IQ)
- **Co říct a ukázat:** Představte čtyři komplementární pilíře ze Slide 12 L200 decku a poctivě rozlište šíři platformy od dnešního dema: (1) Work IQ (GA: Chat, Context, Tools, Workspaces přes A2A/MCP/REST) — v demu čteme M365 pod OBO identitou Jany a zápisový do_action držíme pod require_approval: always (0×). (2) Fabric IQ (GA základ OneLake a sémantických modelů, ontologie v Public preview) — v demu běží Fabric Data Agent (preview-runtime) nad Lakehouse, Direct Lake modelem a ontologií. (3) Foundry IQ (Preview: znalostní báze a Agentic RAG s oprávněními) — v demu čte kb-contoso-moravia přes sdílenou Managed Identity projektu. (4) Web IQ (pro vybrané zákazníky Azure: Web, News, Images, Video, Browse) — v demu MCP web-iq pro datovaný kurz ČNB a dopravu (liveCrawl=fallback). Poznamenejte, že zatímco v demu ukážeme řízení jednoho pilota přes Entra OBO, require_approval a Foundry Traces, k celopodnikové řídicí rovině Microsoft Agent 365 se vrátíme na závěrečném snímku S17; a že oproti produktovému pořadí Work → Fabric → Foundry → Web půjdeme diagnosticky Fabric → Foundry → Web → Work.
- **Hranice kontextu (anti-leak):** Stále neprozrazujte konkrétní čísla skladu, smluv, kurzu ČNB ani e-mailů ze scénáře Karel.
- **Záloha:** Bez volání cloudu.

### `S04` (02:00–02:40) — Karel a dodávka, která nedorazí
- **Aktivní okno / záložka:** Tab 1 (Prezentace — přechod do příběhu)
- **Co říct a ukázat:** Přejděte z teorie do praxe: představte scénář Contoso Moravia a.s. (Zlín), datum příběhu 26. 11. 2026 a poradu vedení ve 14:00. Přečtěte nahlas kanonický dotaz.
- **Hranice kontextu (anti-leak):** Neprozrazujte žádná čísla skladu, smluv, kurzu ani e-mailů.
- **Záloha:** Bez volání modelu.

### `S05` (02:40–03:20) — Požár u Northwindu zastavuje klíčový konektor K-200
- **Aktivní okno / záložka:** Tab 1 (Prezentace)
- **Co říct a ukázat:** Vysvětlete fyzický řetězec: 25. 11. 2026 22:14 hlásil Martin Kučera požár linky Northwindu a výpadek K-200 na 21 dní. Každý řídicí modul CM-100 pro Fabrikam Auto potřebuje 1× K-200.
- **Hranice kontextu (anti-leak):** Stále neříkejte, kolik kusů máme na skladě ani kolik zakázek je ohroženo.
- **Záloha:** Bez volání modelu.

### `S06` (03:20–04:00) — Stejný model i dotaz. Roste pouze kontext Microsoft IQ.
- **Aktivní okno / záložka:** Tab 1 → přechod na Tab 2 (karel-v0 přesně v 04:00)
- **Co říct a ukázat:** Řekněte větu z runbooku: „Stejná otázka, stejné instrukce, postupně přidáváme kontext. Čísla i zdroje musí být dohledatelné.“ Vysvětlete pořadí stupňů oproti S03: v produktovém přehledu začíná Microsoft u lidí (Work IQ), ale v živém testu schválně začneme tvrdými čísly (Fabric IQ), smlouvami (Foundry IQ) a webem (Web IQ), abychom v závěru v4 viděli, jak živá komunikace z Work IQ zvrátí zdánlivě hotový plán. Zkopírujte otázku a v 04:00 přepněte na Tab 2 (karel-v0).
- **Hranice kontextu (anti-leak):** Nepopisujte dopředu zjištění z v1–v4; ukažte jen 5 vrstev architektury.
- **Záloha:** Pokud by nešel otevřít Playground, přejděte na označený záznam Run 12 s povinnou větou.

### `S07` (04:00–06:00) — Poctivé přiznání slepoty, nulový podklad pro poradu (v0)
- **Aktivní okno / záložka:** Tab 2 (karel-v0) ↔ Tab 1 → Tab 3 (karel-v1)
- **Co říct a ukázat:** Odešlete dotaz v Tab 2 (karel-v0; referenční API čas na F8 v Run 12: 44,9 s). Ukažte, že agent poctivě přizná absenci nástrojů a nevymýšlí si fakta, ale nedá jediné číslo skladu, zakázek ani smluv. Poté spusťte stejný dotaz v Tab 3 (karel-v1).
- **Hranice kontextu (anti-leak):** Stále neprozrazujte čísla z Fabricu dříve, než se rozběhne a zodpoví karel-v1.
- **Záloha:** Cutoff 06:00 — Toto je zaznamenaný běh, ne právě dokončená živá odpověď. Run 12 / karel-v0:8 (44,9 s, 0 nástrojů): obecný krizový checklist bez čísel.

### `S08` (06:00–12:00) — Zásoba 5 dní, manko 9 600 ks, 6 ohrožených zakázek (v1 — Fabric IQ)
- **Aktivní okno / záložka:** Tab 3 (karel-v1) ↔ Tab 1 (2 kroky .frag) → Tab 4 (karel-v2)
- **Co říct a ukázat:** Během čekání na Fabric Data Agenta (referenční API čas v Run 12: 294,2 s na F8) vysvětlete 7 tabulek Lakehouse, Direct Lake model a ontologii pod OBO identitou Jany. Postupně ukažte graf a 2 kroky .frag: (1) 3 000 ks / 600 ks denně = 5 dní, čisté manko 9 600 ks, 6 ohrožených zakázek za 21,62 mil. Kč (OHROŽENÁ hodnota ≠ prokázaná ztráta; nejdříve #4712 dne 8. 12. 2026, největší #4711 za 8,90 mil. Kč dne 12. 12. 2026). (2) 9 600 ks vychází na 88 320 EUR u Tailwindu nebo 94 080 EUR u Litware. Zkontrolujte v1 a spusťte Tab 4 (karel-v2).
- **Hranice kontextu (anti-leak):** Nezmiňujte ještě smluvní penále 44 500 Kč/den, dávku 10 000 ks ani strop Tailwindu 6 000 ks!
- **Záloha:** Cutoff 12:00 — Toto je zaznamenaný běh, ne právě dokončená živá odpověď. Run 12 / karel-v1:8 (294,2 s): 3 000 ks (5 dní), manko 9 600 ks, 6 zakázek 21,62 mil. Kč.

### `S09` (12:00–15:00) — Dvě smluvní uzávěrky do 48 h a pokuta jen u #4711 (v2, 1/2 — Foundry IQ)
- **Aktivní okno / záložka:** Tab 4 (karel-v2 běží) + Tab 1
- **Co říct a ukázat:** První ze dvou klidných snímků během běhu karel-v2 (referenční API čas v Run 12: 287,6 s). Ukažte časovou osu ze smluv v SharePointu (kb-contoso-moravia): od 25. 11. 2026 22:14 běží 24 h na písemné oznámení Fabrikamu (26. 11. 2026 22:14) a 48 h na důkaz vyšší moci Northwindu (27. 11. 2026 22:14). Penále 0,5 %/den = 44 500 Kč/den se stropem 890 000 Kč platí VÝHRADNĚ pro zakázku #4711 (nikoli 21,62M).
- **Hranice kontextu (anti-leak):** Nespěchejte — druhý díl smluvních pravidel je na S10.
- **Záloha:** Pokračujte plynule na S10, zatímco karel-v2 dokončuje odpověď.

### `S10` (15:00–18:00) — Požadavek NP-2026/118: 10 000 ks; nad 2M Kč schvaluje CFO (v2, 2/2)
- **Aktivní okno / záložka:** Tab 1 ↔ Tab 4 (kontrola karel-v2) → Tab 5 (karel-v3)
- **Co říct a ukázat:** Vysvětlete skok z 9 600 ks na 10 000 ks: nákupní požadavek NP-2026/118 zahrnuje 400 ks provozní rezervu = 92 000 EUR u schváleného Tailwindu (Litware vyžaduje předchozí písemný souhlas Fabrikamu). Směrnice SM-NAK-07 vyžaduje nad 2 000 000 Kč schválení CFO dle kurzu ČNB. Zkontrolujte odpověď a citace karel-v2 v Tab 4 a odešlete dotaz do Tab 5 (karel-v3).
- **Hranice kontextu (anti-leak):** Neříkejte ještě konkrétní kurz ČNB ani kapacitní strop Tailwindu.
- **Záloha:** Cutoff 18:00 — Toto je zaznamenaný běh, ne právě dokončená živá odpověď. Run 12 / karel-v2:7 (287,6 s): RS-FAB-2024/017 (24 h, 44 500 Kč/den), NP-2026/118 (10 000 ks = 92 000 EUR), SM-NAK-07 (>2 mil. Kč CFO).

### `S11` (18:00–23:00) — Kurz ČNB překračuje limit CFO; neověřené počasí Karel nevymýšlí (v3 — Web IQ)
- **Aktivní okno / záložka:** Tab 5 (karel-v3) ↔ Tab 1 → Tab 6 (spuštění karel-v4)
- **Co říct a ukázat:** Během běhu karel-v3 přes Web IQ MCP (web-iq; referenční API čas v Run 12: 229,7 s) ukažte dvě věci: (1) 92 000 EUR překročí 2 mil. Kč už při kurzu 21,7 Kč/EUR; v referenčním běhu Run 12 s kurzem ČNB z 11. 11. 2026 (24,380 Kč/EUR) vychází 2 242 960 Kč (živý běh použije aktuální kurz ČNB s uvedeným datem). (2) Důkazní kázeň: cnb.cz je oficiální, TudyNE o D55 je neoficiální bez prokázaného dopadu na trasu a u výstrah počasí Karel poctivě přizná, že stav není ověřen. Na závěr v Tab 6 spusťte karel-v4!
- **Hranice kontextu (anti-leak):** Stále neprozrazujte e-mail Klause, dovolenou Martiny ani strop 6 000 ks u Tailwindu dříve, než spustíte karel-v4!
- **Záloha:** Cutoff 23:00 — Toto je zaznamenaný běh, ne právě dokončená živá odpověď. Run 12 / karel-v3:5 (229,7 s): ČNB 11. 11. 2026 = 24,380 Kč/EUR → 2 242 960 Kč; TudyNE neoficiální, počasí neověřeno.

### `S12` (23:00–25:30) — Tři živé signály z M365 mění celý plán (v4, 1/2 — Work IQ)
- **Aktivní okno / záložka:** Tab 6 (karel-v4 běží od 23:00, plné 7min okno do 30:00) + Tab 1 (2 kroky .frag)
- **Co říct a ukázat:** První část 7minutového okna v4 (23:00–30:00 dle demo-runbook.md; referenční API čas v Run 11: 361,4 s = 6 min 01 s). Projděte 3 signály v M365 pod identitou Jany Králové: (1) Lukáš v Teams: Tailwind v prosinci max. 6 000 ks — 100% nákup padá. (2) Krok .frag: Martina v Teams potvrzuje dovolenou do 4. 12. 2026 a zástup Pavla nad 2 mil. Kč (pozn.: Work IQ nečetl automatické OOO odpovědi schránky, důkazem je zpráva v Teams; v Entra ID má Pavel jobTitle Obchodní ředitel a Martina Vedoucí plánování výroby). (3) Krok .frag: E-mail Klause z 25. 11. 2026 16:35 („December is critical“, #4711 do 12. 12. 2026, zavolat mu jako prvnímu) + existující Porada vedení ve 14:00.
- **Hranice kontextu (anti-leak):** Připomeňte poučení z #17: admin účet schránku Jany neviděl; přihlášená Jana prošla v Playgroundu v1 i v4 bez consent výzev.
- **Záloha:** Pokud by se v Playgroundu objevila jakákoli žádost o schválení akce (do_action), okamžitě ji ZAMÍTNĚTE.

### `S13` (25:30–29:15) — Příplatek +58 512 Kč (1,3 dne penále #4711) (v4, 2/2)
- **Aktivní okno / záložka:** Tab 1 (2 kroky .frag) → Tab 6 (čtení živé odpovědi karel-v4)
- **Co říct a ukázat:** Ukažte oba měřítkově čisté grafy (kapacita v ks nahoře, náklady v EUR dole): split 6 000 ks Tailwind (55 200 EUR) + 4 000 ks Litware (39 200 EUR) = 94 400 EUR (2 301 472 Kč při kurzu 24,380 Kč/EUR z 11. 11. 2026; živý běh přepočte podle aktuálně platného kurzu ČNB). Krok .frag 1: vícenáklad +2 400 EUR (+58 512 Kč) odpovídá jen 1,3 dne penále u #4711 (44 500 Kč/den) a chrání zakázku za 8,90 mil. Kč. Krok .frag 2: práh klesl na 21,19 Kč/EUR, schvaluje Pavel + písemný souhlas Fabrikamu. Jakmile karel-v4 dokončí odpověď, ukažte ji v Tab 6!
- **Hranice kontextu (anti-leak):** Vždy uvádějte kurz i datum platnosti kurzu ČNB — historický listopadový kurz nevydávejte za kurz dne prezentace.
- **Záloha:** Cutoff 30:00 — Toto je zaznamenaný běh, ne právě dokončená živá odpověď. Run 11 / karel-v4:12 (361,4 s): split 6 000 + 4 000 = 94 400 EUR, Pavel, volat Klausovi prvnímu, 3 návrhy v textu.

### `S14` (29:15–30:00) — Tři neodeslané návrhy v odpovědi, 0× zápis do M365
- **Aktivní okno / záložka:** Tab 6 (spodní část karel-v4) ↔ Tab 1
- **Co říct a ukázat:** Teprve po přečtení živé odpovědi v Playgroundu shrňte bezpečnostní hranici: karel-v4 nevytvořil drafty v Outlooku, neposlal Teams zprávu, nezaložil duplicitní schůzku ani nevystavil objednávku. Čte přes fetch/get_schema a zápisový do_action má require_approval: always (0× voláno). Všechny 3 návrhy (e-mail Klausovi, Teams Pavlovi, text k existující Poradě ve 14:00) čekají v odpovědi na rozhodnutí Jany.
- **Hranice kontextu (anti-leak):** Nikdy netvrďte, že agent sám odeslal e-mail nebo uložil koncept do M365.
- **Záloha:** Cutoff 30:00 — ukažte text tří návrhů v odpovědi karel-v4 (nebo v označeném záznamu Run 11 s povinnou větou).

### `S15` (30:00–32:00) — Čtyři řízené konektory a ověřitelná stopa v Traces
- **Aktivní okno / záložka:** Tab 1 → Tab 7 (Microsoft Foundry Traces)
- **Co říct a ukázat:** Na 8blokovém schématu ukažte modely oprávnění: fabric a work_iq běží přes delegovaný UserEntraToken Jany (OBO), foundry_iq přes Managed Identity projektu (kb-contoso-moravia) a web (web-iq) přes Keyed MCP. V Tab 7 (Traces) ukažte jen rychlý kontrast v0 (0 nástrojů) vs. v4 (work_iq fetch, do_action = 0; mcp_list_tools je pouze katalog, nikoli volání).
- **Hranice kontextu (anti-leak):** Portálová proklikávací cesta v Traces je navržená a před generálkou neověřená; pokud portál některé pole nezobrazí, otevřeně to pojmenujte a opřete se o API evidenci Run 11/12.
- **Záloha:** Při pomalém portálu zůstaňte u schématu na S15 a evidence docs/evidence/issue-13-run11/.

### `S16` (32:00–32:45) — Model píše česky už ve v0. Rozhodnutí přináší až kontext.
- **Aktivní okno / záložka:** Tab 1 (Shrnutí případu Karel)
- **Co říct a ukázat:** Stručná syntéza případu Karel za 35–45 s: oblouk od titulní otázky (S01) a pilířů Microsoft IQ (S02–S03) přes 5 stupňů kontextu (Fabric IQ, Foundry IQ, Web IQ, Work IQ) až po podložené lidské rozhodnutí ve 14:00 se stopou v Traces. Přemosťte na poslední snímek S17: u jednoho pilota v Contoso Moravia a.s. nám stačilo přímé řízení ve Foundry — co ale když má podnik desítky či stovky agentů napříč týmy?
- **Hranice kontextu (anti-leak):** Nezdržujte se opakováním dílčích čísel z v1–v4; nechte prostor pro platformní závěr Agent 365 a diskusi.
- **Záloha:** Při časovém tlaku shrňte S16 jednou větou (15 s) a přejděte na S17.

### `S17` (32:45–35:00) — Agent 365 - od jednoho agenta k řízenému prostředí
- **Aktivní okno / záložka:** Tab 1 (Platformní závěr Microsoft Agent 365 + Q&A / časová rezerva)
- **Co říct a ukázat:** Platformní vyústění za ~35 s uzavírající oblouk z titulního snímku S01 („Od jednoho agenta k řízenému prostředí“; nepředčítejte podbody karet doslova): zatímco Microsoft IQ dodává byznysový a pracovní kontext, Microsoft Agent 365 dává organizaci cílový provozní model pro řízené prostředí agentů ve třech pilířích — Dohled / Observe (přehled a vlastnictví každého agenta), Správa / Govern (životní cyklus, přístupy a politiky) a Zabezpečení / Secure (ochrana identit a dat v návaznosti na Entra, Purview, Defender a M365 Admin Center). Otevřeně dodejte, že v dnešním demu pro Contoso Moravia a.s. řídíme jednoho pilota přímo ve Foundry přes OBO a Traces, zatímco Agent 365 je architektura pro škálování do produkční flotily. Zbývající ~1 min 30 s do 35:00 věnujte Q&A.
- **Hranice kontextu (anti-leak):** Prezentujte Microsoft Agent 365 výhradně jako cílovou platformní řídicí rovinu: nevydávejte jej za nově nasazenou nebo v tenantu miq-demo ověřenou součást dnešního běhu. Při dotazech na stav přípravy buďte přesní: #17 bylo uzavřeno 14. 11. po potvrzení Playgroundu v1/v4 pod účtem Jany (starší texty v README/runbooku na mainu pocházejí před uzavřením #17); #14 (živý běh demo_day ze zastavené kapacity, drží NEEDS-REVIEW a nesmí běžet v T-10) a #19 (záložní nahrávky + generálka) zatím hotové nejsou.
- **Záloha:** Při skluzu po Traces (< 2 min do 35:00): 15 s na S16 + 20 s hlavní pointa S17 (IQ = kontext, Agent 365 = Observe / Govern / Secure pro flotilu) a otevřete Q&A.

