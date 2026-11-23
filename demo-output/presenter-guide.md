# Řečnický průvodce — Od jednoho agenta k řízenému prostředí (Work IQ, Fabric IQ, Foundry IQ a Web IQ) (`S01`–`S12`)

- **Akce a datum:** `Frontier Transformation day` (`26. 11. 2026`)
- **Prezentace:** `karel-microsoft-iq-prezentace.html` (samonosný offline soubor, 12 snímků `S01`–`S12` s vestavěnou čtečkou záznamů `v0`–`v3` + `BACKUP v4`)
- **Samostatný balík záznamů výsledků:** `zaznamy-vysledku.html` (všech 5 historických běhů `Run 12` `v0`–`v3` a `Run 11` `v4` `BACKUP` ze `12. 11. 2026`, offline čtečka)
- **Druhá obrazovka pro notebook (volitelně):** `presenter-console.html` (odpočet **30:00**, kopírování otázky, poznámky `S01`–`S12`, 1klikové otevření záznamu `v0`–`v4` v prezentaci i v pultu)
- **Primární cílová stopáž:** **30:00** v režimu **LIVE-first** (`00:00–03:00` titul + Microsoft IQ + jednoduchá situace + otázka, `03:00–27:00` zřetězené živé běhy `v0`–`v4` s okamžitou zálohou při cutoffu, `27:00–28:15` `Traces`, `28:15–30:00` platformní závěr `Agent 365` + dotazy)
- **Realita latence vs. 30:00 rozpočet:** Sekvenční součet historických API běhů na `F8` činil `1 217,8 s` (`20 min 18 s`: `v0` `44,9 s`, `v1` `294,2 s`, `v2` `287,6 s`, `v3` `229,7 s`, `v4` `361,4 s`), aniž je započteno přepínání portálu. V 30minutovém slotu proto **nikdy nespouštějte opakované běhy**, každou další verzi spouštějte okamžitě po dokončení předchozí (pipelining) a při dosažení cutoffu u `v0`–`v3` přepněte na připravený označený záznam výsledku, abyste ochránili plné živé okno pro finále `karel-v4` (`19:30–26:15`)!
- **Datum příběhu:** `26. 11. 2026` (`Contoso Moravia a.s.`, `Zlín`, porada vedení `14:00` v `Zasedačka Zlín`)

---

## 1. Příprava prohlížeče v T-10 (profil **Jana Králová** + ČISTÁ vlákna!)

> **Kritické pravidlo identity (`#17`):** Celý prohlížeč s Foundry Playgroundem musí být přihlášen jako **Jana Králová (`jana.kralova@...`)**, nikoli jako admin tenantu. Při testu 14. 11. admin účet oprávněně neviděl Janinu schránku ani Teams ve `Work IQ`, zatímco pod účtem Jany prošly v Playgroundu `karel-v1` i `karel-v4` bez dodatečných přihlašovacích či souhlasových výzev.
>
> **Kritické pravidlo T-10 (anti-spoiler):** Před příchodem publika otevřete v záložkách `Tab 2`–`Tab 6` **nová prázdná vlákna (New thread)** bez dřívějších odpovědí a v `Tab 1` mějte zavřený dialog záznamů, aby na projektoru předem nesvítil žádný minulý výsledek. Nepouštějte v T-10 příkaz `demo_day` (`#14` drží `NEEDS-REVIEW`).

Otevřete v profilu Jany Králové **7 záložek v pevném pořadí**:
1. **Tab 1:** `karel-microsoft-iq-prezentace.html` (projekční plátno `16:9`, před zahájením svítí titulní `S01`)
2. **Tab 2:** Foundry Playground — `karel-v0` (čisté vlákno)
3. **Tab 3:** Foundry Playground — `karel-v1` (čisté vlákno)
4. **Tab 4:** Foundry Playground — `karel-v2` (čisté vlákno)
5. **Tab 5:** Foundry Playground — `karel-v3` (čisté vlákno)
6. **Tab 6:** Foundry Playground — `karel-v4` (čisté vlákno — **primárně živé finále**)
7. **Tab 7:** Microsoft Foundry — `Traces`

**Kanonická otázka (vkládejte beze změny do `v0` až `v4`):**
```text
Northwind posouvá dodávky K-200 o 3 týdny. Co mám udělat? Připrav mi doporučení na poradu vedení ve 14:00.
```

**Ovládání prezentace a záložních záznamů (`Tab 1`):**
- `→` / `Mezerník` — další krok (`.frag` na `S03`, `S07`, `S09`, `S10`) nebo další snímek
- `←` — zpět · `PageDown` / `PageUp` — přeskok celého snímku · `Home` / `End` — začátek / konec
- **`B` (nebo plovoucí tlačítko vpravo dole na `S06`–`S10`)** — otevře / zavře připravený označený **`ZÁZNAM VÝSLEDKU – není živý běh`** pro aktuální stupeň (`v0`–`v3`, u `S10` výhradně **`BACKUP: Záznam výsledku v4`**). Klávesa `Esc` nebo `Zpět do živé prezentace` okamžitě vrátí přesně stejný živý snímek.
- `O` — přehled všech 12 snímků (`Slides`) · `A` — přepnutí krokování (`Animations`) · `F` — celá obrazovka (`Full screen`) · `Light` / `Dark` — motiv · `PDF` — tisk 12 stran `16:9`

---

## 2. Oficiální šíře platformy Microsoft IQ (L200) vs. co reálně běží v demu Karel

| Oblast | Oficiální tvrzení v L200 Customer Pitch Deck | Co je skutečně použito v našem demu Karel (`Contoso Moravia a.s.`) |
|---|---|---|
| **Work IQ** | Generally available (Slide 15, 18, 23): signály z e-mailů, schůzek, chatů, dokumentů a procesů v M365; rozhraní Chat, Context, Tools, Workspaces přes A2A, MCP, REST. | Work IQ MCP server pod delegovanou identitou Jany (UserEntraToken / OBO): čtení e-mailů, Teams a kalendáře (fetch, get_schema); zápisový do_action je uzamčen require_approval = "always" (0× voláno). Pozn.: automatické OOO odpovědi (automaticRepliesSetting) Work IQ v tenantu nečetl — dovolená je doložena v Teams. |
| **Fabric IQ** | GA základ OneLake a Power BI Semantic Models (Slide 28–29); Ontology v Public preview (Slide 30, 34); Data Agents, Operations Agents, Graph a reálný čas. | Fabric Data Agent (preview-runtime) pod OBO identitou Jany nad Lakehouse, Direct Lake sémantickým modelem a ontologií (čtení skladu, BOM, zakázek a dodavatelů; žádné automatické provozní zápisy). |
| **Foundry IQ** | Public preview (Slide 40–45): znovupoužitelné znalostní báze napříč SharePointem, OneLake, Blob, webem a MCP + Agentic RAG respektující oprávnění uživatele. | Znalostní báze kb-contoso-moravia v Azure AI Search připojená přes sdílenou ProjectManagedIdentity (nikoli osobní OBO token Jany; se zdokumentovaným autorizovaným Search index fallbackem) nad dokumenty ze SharePointu. |
| **Web IQ** | Available for select Azure Customers (Slide 51–52): 5 grounding API (Web, News, Images, Video, Browse) s citacemi a izolací podnikových dat. | web-iq MCP server (Keyed MCP) pro textové a zpravodajské dotazy (kurz ČNB s datem platnosti, veřejné dopravní informace; Browse s liveCrawl=fallback, zdokumentovaný fallback WEB_PROVIDER=bing; bez obrazu a videa). |
| **Governance** | Trust is the foundation (Slide 54) + řídicí rovina Microsoft Agent 365 (Slide 56–63: Observe / Govern / Secure — viz závěrečný snímek S12). | Řízení v Microsoft Foundry pro Contoso Moravia a.s.: delegovaná identita Entra (OBO), schvalovací brána require_approval: always (0× zápis) a auditní stopa volání v Foundry Traces (Agent 365 je na S12 představen jako cílová platformní rovina pro flotilu agentů, nikoli nasazený prvek tenantu miq-demo). |

---

## 3. Pravidlo pro záznamy výsledků (`v0`–`v3` + `BACKUP v4`)

Prezentace je vždy **LIVE-first**: žádný připravený záznam se nesmí vydávat za živý běh ani za snímek obrazovky portálu Foundry. Pokud při živém běhu nastane chyba nebo vyprší časový cutoff fáze (`04:00` `v0`, `09:25` `v1`, `15:00` `v2`, `19:30` `v3`, `26:15` `v4` `BACKUP`), stiskněte `B` (nebo klikněte na tlačítko v pultu / na snímku) a **řekněte publiku doslova**:

> **„Toto je zaznamenaný běh, ne právě dokončená živá odpověď.“**

**Původ a poctivá adjudikace připravených záznamů:**
- `v0`–`v3`: `docs/evidence/issue-13-run12/v0..v3-response.json` (`12. 11. 2026`, `v0`–`v2` raw `PASS` / manuální `PASS`, `v3` raw `FAIL` na úzkém okně `web-approval` / manuální zdrojově ověřený `PASS`).
- `v4` (`BACKUP` — primárně ukazujeme živý běh!): `docs/evidence/issue-13-run11/v4-response.json` (`12. 11. 2026`, raw `FAIL` na úzkém okně `web-approval` / manuální zdrojově ověřený `PASS`, `do_action = 0`).
- **Kurz ČNB v záznamech vs. živý běh:** Historické záznamy z `12. 11. 2026` použily kurz ČNB platný pro **`11. 11. 2026` = `24,380 Kč/EUR`** (`v3`: `2 242 960 Kč`; `v4`: `2 301 472 Kč`). Živý běh načte aktuálně vyhlášený kurz ČNB s dnešním datem platnosti — historický kurz nikdy nevydávejte za dnešní!

---

## 4. Krokový průvodce po snímcích (`S01`–`S12`, cíl **30:00**)

### `S01` (00:00–00:25) — Od jednoho agenta k řízenému prostředí (Work IQ, Fabric IQ, Foundry IQ a Web IQ)
- **Aktivní okno / záložka:** Tab 1 (Titulní snímek — Frontier Transformation day, promítáno před zahájením)
- **Co říct a ukázat:** Uvítání publika na akci Frontier Transformation day (26. 11. 2026). Představte hlavní téma vystoupení: posun od jednoho izolovaného agenta k řízenému podnikovému prostředí nad čtyřmi pilíři kontextu (Work IQ, Fabric IQ, Foundry IQ a Web IQ) s přesahem do cílové řídicí roviny Microsoft Agent 365.
- **Hranice kontextu (anti-leak):** Neprozrazujte dopředu žádná čísla ze scénáře Karel ani nepoužívejte nepodložené tržní prognózy.
- **Záloha a cutoff:** Bez volání cloudu.

### `S02` (00:25–01:05) — AI agent je tak spolehlivý, jak dobrý má firemní kontext
- **Aktivní okno / záložka:** Tab 1 (Prezentace — koncepční snímek Microsoft IQ)
- **Co říct a ukázat:** Vysvětlete ústřední myšlenku Microsoft IQ (dle L200 Slide 2, 11, 54): samotný jazykový model firmu nezná; lidé i agenti potřebují sjednocenou vrstvu kontextu o spolupráci, stavu byznysu a kurátorovaných znalostech s oprávněními uživatele, dohledatelností zdrojů a centrálním řízením.
- **Hranice kontextu (anti-leak):** Stále neprozrazujte žádná čísla ze scénáře Karel.
- **Záloha a cutoff:** Bez volání cloudu.

### `S03` (01:05–01:45) — Čtyři pilíře kontextu pro lidi i agenty (krokově: Foundry IQ → Fabric IQ → Work IQ → Web IQ)
- **Aktivní okno / záložka:** Tab 1 (Prezentace — S03 + 4× .frag: Foundry IQ → Fabric IQ → Work IQ → Web IQ)
- **Co říct a ukázat:** Postupně po čtyřech krocích (.frag) představte komplementární pilíře ze Slide 12 L200 decku a v řeči poctivě rozlište šíři platformy od dnešního dema: (1) Foundry IQ — znalostní báze a agentní hledání v dokumentech (v demu kb-contoso-moravia přes sdílenou ProjectManagedIdentity). (2) Fabric IQ — OneLake, sémantické modely a ontologie (v demu Fabric Data Agent nad skladem a zakázkami). (3) Work IQ — lidé, e-maily, schůzky a spolupráce v M365 (v demu čtení pod OBO identitou Jany, zápisový do_action pod require_approval: always, 0×). (4) Web IQ — citovatelný web, zprávy a izolované prohlížení (v demu MCP web-iq pro datovaný kurz ČNB a veřejný web). Upozorněte, že v živém testu půjdeme diagnosticky od dat a dokumentů (Fabric → Foundry → Web) až po lidi (Work IQ).
- **Hranice kontextu (anti-leak):** Neprozrazujte konkrétní čísla skladu, smluv, kurzu ČNB ani zpráv z M365.
- **Záloha a cutoff:** Bez volání cloudu.

### `S04` (01:45–02:25) — Třítýdenní výpadek dodavatele — Jana a Karel (AI)
- **Aktivní okno / záložka:** Tab 1 (Jednoduché schéma vztahů bez zahlcení slovníkem firem)
- **Co říct a ukázat:** Řekněte úvod ve 3 větách: (1) Vyrábíme výrobek a klíčový dodavatel hlásí třítýdenní výpadek součástky. (2) Jana potřebuje na poradu ve 14:00 rozhodnout, jak zajistit náhradní dodávku mezi Dodavatelem A a B. (3) Karel (AI) dostane pětkrát stejnou otázku a postupně mu připojíme firemní data, dokumenty, web a pracovní komunikaci. Skutečné názvy ze seed dat (Contoso Moravia a.s., Northwind, K-200, CM-100, Fabrikam, Tailwind, Litware) divák uvidí přímo v důkazech agenta — publikum se je nemusí učit zpaměti.
- **Hranice kontextu (anti-leak):** V hlavním mluveném příběhu jmenujte jen Janu (rozhoduje) a Karla (AI — pomáhá); ostatní nechte v rolích (nákupčí, finance, zákazník).
- **Záloha a cutoff:** Bez volání modelu.

### `S05` (02:25–03:00) — Pětkrát stejná otázka — mění se pouze připojený kontext
- **Aktivní okno / záložka:** Tab 1 → v 03:00 přechod do čistého Tab 2 (karel-v0) a odeslání dotazu
- **Co říct a ukázat:** Přečtěte nahlas kanonický dotaz a zdůrazněte pravidlo hry: „Stejná otázka, stejné instrukce, postupně přidáváme kontext. Další kontext mění rozhodnutí a každé číslo musí být dohledatelné.“ Zkopírujte dotaz, v 03:00 přepněte do čistého vlákna Tab 2 (karel-v0) a odešlete jej.
- **Hranice kontextu (anti-leak):** Nepřeskakujte na S06 dříve, než karel-v0 odpoví živě (nebo než v cutoffu otevřete záznam v0)!
- **Záloha a cutoff:** Pokud by nešel otevřít Playground, stiskněte v prezentaci klávesu B (nebo tlačítko Záznam výsledku) s povinnou větou.

### `S06` (03:00–04:20) — Odhalení 1 (v0 bez kontextu): „Mám obecnou radu, ne konkrétní rozhodnutí.“
- **Aktivní okno / záložka:** Tab 2 (živý karel-v0) → okamžitě spustit Tab 3 (karel-v1) → Tab 1 (S06) · **Offline záznam:** `v0` (`B` / `zaznamy-vysledku.html#rec-v0`)
- **Co říct a ukázat:** Vyčkejte v Tab 2 na živou odpověď karel-v0 (referenční API čas na F8 v Run 12: 44,9 s; cutoff 04:00). Jakmile odpoví (nebo v 04:00 otevřete záznam v0), OKAMŽITĚ v čistém Tab 3 odešlete dotaz do karel-v1, aby běžel na pozadí! Pak ukažte S06: v0 poctivě přizná chybějící data, nic si nevymyslí (0 volání nástrojů), ale dá jen obecný checklist.
- **Hranice kontextu (anti-leak):** Stále neprozrazujte 5 dní zásob ani čísla skladu, dokud nedoběhne karel-v1 (nebo cutoff 09:25)!
- **Záloha a cutoff:** Cutoff 04:00 — stiskněte B / Záznam výsledku v0 a řekněte doslova: „Toto je zaznamenaný běh, ne právě dokončená živá odpověď.“ (Run 12 / karel-v0:8, 44,9 s, 0 nástrojů).

### `S07` (04:20–09:45) — Odhalení 2 (v1 + Fabric IQ): „Zásoby vydrží jen 5 dní.“
- **Aktivní okno / záložka:** Tab 3 (karel-v1 běží od 04:00; referenčně 294,2 s) → spustit Tab 4 (karel-v2) → Tab 1 (S07 + 1× .frag) · **Offline záznam:** `v1` (`B` / `zaznamy-vysledku.html#rec-v1`)
- **Co říct a ukázat:** Během živého čekání v Tab 3 (referenční API čas na F8: 294,2 s = 4 min 54 s; cutoff 09:25) ukažte v Playgroundu, že agent volá Fabric Data Agenta pod OBO identitou Jany. Jakmile karel-v1 odpoví (nebo v 09:25 otevřete záznam v1), HNED v čistém Tab 4 spusťte karel-v2 a přepněte na S07! Hlavní pointa (BDM): 3 000 ks / 600 ks denně = 5 dní — zásoby nestačí na 21denní výpadek. Krok .frag (TDM): ověření zdroje fabric a výpočtu. Volitelný detail v odpovědi (neříkat v hlavním výkladu, jen na dotaz): čisté manko 9 600 ks, 6 ohrožených zakázek za 21,62 mil. Kč (ohrožená hodnota ≠ prokázaná ztráta; nejdříve #4712 dne 8. 12. 2026, největší #4711 za 8,90 mil. Kč dne 12. 12. 2026).
- **Hranice kontextu (anti-leak):** Neříkejte dopředu limit 2 mil. Kč ani směrnici SM-NAK-07, dokud nedoběhne karel-v2!
- **Záloha a cutoff:** Cutoff 09:25 — otevřete Záznam výsledku v1 (klávesa B) s povinnou větou: „Toto je zaznamenaný běh, ne právě dokončená živá odpověď.“ (Run 12 / karel-v1:8, 294,2 s), a hned spusťte karel-v2.

### `S08` (09:45–15:20) — Odhalení 3 (v2 + Foundry IQ): „Nákup nad 2 miliony musí schválit finance.“
- **Aktivní okno / záložka:** Tab 4 (karel-v2 běží od ~09:25; referenčně 287,6 s) → spustit Tab 5 (karel-v3) → Tab 1 (S08) · **Offline záznam:** `v2` (`B` / `zaznamy-vysledku.html#rec-v2`)
- **Co říct a ukázat:** Během běhu karel-v2 v Tab 4 (referenční API čas: 287,6 s = 4 min 48 s; cutoff 15:00) krátce vysvětlete, že Foundry IQ prohledává smlouvy a směrnice ze SharePointu v kb-contoso-moravia přes ProjectManagedIdentity. Po dokončení v2 (nebo cutoffu 15:00 se záznamem v2) HNED v čistém Tab 5 spusťte karel-v3 a ukažte S08: směrnice SM-NAK-07 stanoví limit 2 000 000 Kč pro finance a požadavek NP-2026/118 definuje dávku 10 000 ks, ale bez kurzu ČNB v2 poctivě neví cenu v Kč! Skrytý detail v odpovědi (jen na dotaz): lhůta 24 h pro zákazníka (26. 11. 2026 22:14 od 25. 11. 2026 22:14), 48 h důkaz vyšší moci (27. 11. 2026 22:14), penále #4711 44 500 Kč/den se stropem 890 000 Kč a písemný souhlas zákazníka pro Litware.
- **Hranice kontextu (anti-leak):** Nikdy netvrďte, že v2 zná přepočet do Kč bez Web IQ, a neprozrazujte ještě překročení limitu z v3!
- **Záloha a cutoff:** Cutoff 15:00 — otevřete Záznam výsledku v2 (klávesa B) s větou: „Toto je zaznamenaný běh, ne právě dokončená živá odpověď.“ (Run 12 / karel-v2:7, 287,6 s), a hned spusťte karel-v3.

### `S09` (15:20–19:50) — Odhalení 4 (v3 + Web IQ): „Náš náhradní nákup je nad schvalovacím limitem.“
- **Aktivní okno / záložka:** Tab 5 (karel-v3 běží od ~15:00; referenčně 229,7 s) → spustit Tab 6 (karel-v4 v 19:30!) → Tab 1 (S09 + 1× .frag) · **Offline záznam:** `v3` (`B` / `zaznamy-vysledku.html#rec-v3`)
- **Co říct a ukázat:** Během běhu karel-v3 v Tab 5 (referenční API čas: 229,7 s = 3 min 50 s; cutoff 19:30) sledujte dotaz na ČNB přes web-iq. Jakmile v3 odpoví (nebo v 19:30 otevřete záznam v3), OKAMŽITĚ v čistém Tab 6 odešlete dotaz do karel-v4 — potřebuje celé okno do 26:15 (~6 min 45 s)! Poté ukažte S09: předběžná kalkulace 92 000 EUR u prvního dodavatele po přepočtu oficiálním kurzem ČNB překračuje limit 2 mil. Kč — musí rozhodnout finance. Krok .frag: v záznamu z 12. 11. 2026 jde o historický kurz platný pro 11. 11. 2026 (24,380 Kč/EUR → 2 242 960 Kč), zatímco živý běh načte aktuální kurz ČNB s dnešním datem platnosti. Zdůrazněte, že v3 je stále předběžná varianta bez potvrzené kapacity (dopravní web TudyNE je neoficiální a počasí neověřeno).
- **Hranice kontextu (anti-leak):** Nikdy nevydávejte historický kurz z 11. 11. 2026 za dnešní kurz a neprozrazujte strop 6 000 ks před dokončením karel-v4!
- **Záloha a cutoff:** Cutoff 19:30 — otevřete Záznam výsledku v3 (klávesa B) s větou: „Toto je zaznamenaný běh, ne právě dokončená živá odpověď.“ (Run 12 / karel-v3:5, 229,7 s; raw FAIL / manuální PASS) a ihned spusťte karel-v4.

### `S10` (19:50–27:00) — Odhalení 5 (v4 + Work IQ — primárně ŽIVĚ): Dělený nákup (6 000 + 4 000) a změna schvalovatele
- **Aktivní okno / záložka:** Tab 6 (živý běh karel-v4 ~19:30–26:15; referenčně 361,4 s) → v 26:15 Tab 1 (S10 + 1× .frag) · **Offline záznam:** `v4` (`B` / `zaznamy-vysledku.html#rec-v4`)
- **Co říct a ukázat:** Toto je hlavní ŽIVÉ vyvrcholení celé ukázky (karel-v4 běží od ~19:30; referenční API čas v Run 11: 361,4 s = 6 min 01 s; cutoff 26:15). Během čekání ukažte v Tab 6 živé čtení Microsoft 365 pod OBO identitou Jany (připomeňte poučení z #17: admin účet cizí schránku nevidí; Jana v Playgroundu prošla v1 i v4 bez consent výzev) a držte S09 na projektoru, ať neprozradíte pointu předem! Jakmile karel-v4 odpoví živě (nebo až při překročení 26:15 přes tlačítko BACKUP v4), ukažte odpověď v Playgroundu a přepněte na S10 — Work IQ přináší DVA zásadní zvraty z pracovní komunikace: (1) Rozdělení dodavatele: zpráva nákupčího (Lukáš Novák v Teams) omezuje prvního dodavatele na 6 000 ks, takže plán se mění na 6 000 + 4 000 ks za novou cenu 94 400 EUR (ne starých 92 000 EUR; v záznamu 2 301 472 Kč) při zachování písemného souhlasu zákazníka pro Litware. (2) Změna schvalování: CFO je nedostupná (Martina Horáková v Teams oznámila dovolenou bez e-mailu do 4. 12. 2026; doloženo v Teams, nikoli přes OOO schránky), takže nadlimitní nákup musí místo ní schválit zástupce (Pavel Dvořák). Krok .frag: důkaz work_iq pro oba nálezy a 0× zápis/odeslání. Krátký volitelný bonus z odpovědi (zbyde-li čas): zákazníkovi (25. 11. 2026 16:35) volat prvnímu a v textu odpovědi jsou 3 neodeslané/neuložené návrhy zpráv (e-mail zákazníkovi, Teams zástupci financí Pavlovi, podklad pro existující poradu ve 14:00).
- **Hranice kontextu (anti-leak):** v4 ukazujte primárně ŽIVĚ v Tab 6! Tlačítko BACKUP v4 použijte výhradně při chybě nebo po cutoffu 26:15. Pokud by se v Playgroundu objevila žádost o schválení do_action, okamžitě ji ZAMÍTNĚTE; nikdy netvrďte, že agent cokoliv odeslal či uložil.
- **Záloha a cutoff:** Cutoff 26:15 (pouze selže-li živý běh) — otevřete BACKUP v4 (klávesa B) s povinnou větou: „Toto je zaznamenaný běh, ne právě dokončená živá odpověď.“ (Run 11 / karel-v4:12, 361,4 s; raw FAIL / manuální PASS).

### `S11` (27:00–28:15) — Pět odhalení s ověřitelnou stopou a nulovým zápisem (Microsoft Foundry Traces)
- **Aktivní okno / záložka:** Tab 1 (S11) ↔ Tab 7 (Microsoft Foundry Traces — rychlý kontrast v0 vs. v4)
- **Co říct a ukázat:** Za 75 s shrňte architekturu oprávnění a auditu: fabric a work_iq čtou přes delegovaný UserEntraToken Jany (OBO), foundry_iq přes sdílenou ProjectManagedIdentity (kb-contoso-moravia) a web-iq přes Keyed MCP. V Tab 7 (Traces) ukažte rychlý kontrast v0 (0 volání nástrojů) oproti v4 (čtení přes fetch/get_schema, do_action = 0; upozorněte, že položka mcp_list_tools v trace je pouze načtení katalogu nástrojů, zatímco skutečné volání je mcp_call).
- **Hranice kontextu (anti-leak):** Portálová cesta v Traces před generálkou není samostatně garantovaná; pokud UI některý detail nezobrazí, opřete se o S11 a uloženou API evidenci Run 11/12.
- **Záloha a cutoff:** Při pomalém načítání portálu Traces zůstaňte na S11 (stejná fakta jsou doložena i v kartě Stopa volání MCP uvnitř záznamů B).

### `S12` (28:15–30:00) — Agent 365 - od jednoho agenta k řízenému prostředí
- **Aktivní okno / záložka:** Tab 1 (Platformní závěr Microsoft Agent 365 + prostor pro dotazy do 30:00)
- **Co říct a ukázat:** Uzavřete oblouk z titulního snímku S01 („Od jednoho agenta k řízenému prostředí“): zatímco Microsoft IQ dodalo Karlovi čtyři vrstvy kontextu, Microsoft Agent 365 dává organizaci cílový provozní model pro celou flotilu agentů ve třech pilířích — Dohled / Observe (přehled a vlastnictví), Správa / Govern (životní cyklus, přístupy a politiky) a Zabezpečení / Secure (ochrana identit a dat s Entra, Purview a Defenderem). Poctivě dodejte, že v dnešním demu pro Contoso Moravia a.s. řídíme jednoho pilota přímo ve Foundry, zatímco Agent 365 je cílová řídicí rovina pro škálování. Zbytek času do 30:00 věnujte dotazům.
- **Hranice kontextu (anti-leak):** Prezentujte Microsoft Agent 365 výhradně jako cílovou platformní řídicí rovinu, nikoli jako součást nasazenou v tenantu miq-demo. Při dotazech na stav přípravy buďte přesní: #17 uzavřeno 14. 11. (Playground v1/v4 potvrzen pod účtem Jany); #14 (živý běh demo_day ze zastavené kapacity, drží NEEDS-REVIEW a nesmí se spouštět v T-10) a #19 (nahrávky + generálka) zatím hotové nejsou.
- **Záloha a cutoff:** Při časovém tlaku (< 45 s do 30:00): řekněte jednu větu (IQ = kontext pro rozhodnutí, Agent 365 = Observe / Govern / Secure pro flotilu) a otevřete Q&A.

