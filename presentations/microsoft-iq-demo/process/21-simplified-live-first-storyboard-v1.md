# Storyboard v6 (Návrh 1 před nezávislou kritikou): Zjednodušený příběh 5 odhalení, 30min LIVE-first tok a označené záznamy výsledků `v0`–`v4`

- **Datum návrhu:** 2026-04-18
- **Větev:** `michalmar-prezentace-microsoft-iq` (založeno na `origin/main` `e21118ed775e8b688d428f362dbed4bcf8d2594f`)
- **Předchozí zmrazené procesní artefakty:** `01` až `20` v `presentations/microsoft-iq-demo/process/` zůstávají beze změny jako auditní stopa předchozích revizí.
- **Vizuální systém a runtime:** Zachován schválený **MS Ignite FY27 (2026 Breakout Design Guide)** vizuální systém a `html-docs` deck runtime (`assets/deck.css`, `assets/deck.js`, `assets/appearance.js`, `assets/tokens.css` beze změn sdílených skriptů).

---

## 1. Hlavní cíle úpravy

1. **Pět jasných odhalení místo učení krizového slovníku:**
   - Hlavní dějová linka stojí na jediné myšlence: **další kontext mění rozhodnutí (`v0` → `v4`)**.
   - Úvod případu (`S04`) má 3 krátké věty a jediný srozumitelný vztahový diagram **`DODAVATEL → NAŠE VÝROBA → ZÁKAZNÍK`** se stranou umístěným **`Náhradní dodavatel A / B`**.
   - V hlavním mluveném i projekčním příběhu vystupují jménem pouze **Jana** (rozhoduje) a **Karel** (AI agent, pomáhá); ostatní aktéři jsou označeni rolí (**dodavatel**, **nákupčí**, **finance**, **zákazník**, **náhradní dodavatel A / B**).
   - Skutečné názvy ze scénáře a dat (`Contoso Moravia`, `Northwind`, `K-200`, `Fabrikam Auto`, `Tailwind Components`, `Litware Supply`, `Lukáš Novák`, `Martina Horáková`, `Pavel Dvořák`, `Klaus Weber`, `SM-NAK-07`, `NP-2026/118`, `RS-FAB-2024/017`) zůstávají pravdivě v kanonickém dotazu, v citovaných důkazech (TDM) a v uložených odpovědích — nic se nepřejmenovává v kódu scénáře, seedu ani instrukcích agentů.

2. **Dvě úrovně čtení na každém ze stupňů `v0`–`v4` (`BDM` + `TDM`):**
   - **Nahoře — `BDM` (Dopad a rozhodnutí):** jedno velké hlavní zjištění / číslo v titulku a hlavní kartě + jednoduchý vizuál / měřítkový graf.
   - **Dole — `TDM` (Důkaz a ověření):** nově připojený konektor Microsoft IQ + jeden konkrétní vrácený zdroj/citace z reálného běhu + stručná dvojice kontrol **„Co přibylo“** a **„Podle čeho poznáme splnění“** (žádný hustý checklist).
   - Vedlejší detaily (`6 zakázek / 21,62 mil. Kč`, `#4711 / 8,90 mil. Kč / pokuta 44 500 Kč/den / strop 890 000 Kč`, lhůty `24 h / 48 h` do `22:14`, rozdíl `9 600 ks` vs. `10 000 ks`, `D55 / TudyNE / neověřené počasí`, a ve finále volitelný bonus `zástup financí Pavel + 3 neodeslané textové návrhy`) jsou přesunuty ze slidů do řečnických poznámek (`presenter-guide.md`, `presenter-console.html`) a zůstávají v plném doslovném znění v záznamech výsledků.

3. **Primárně ŽIVÉ DEMO (`30:00` celkem) + okamžitě dostupný označený záznam pro každou verzi (`v0`–`v3` + `v4` `BACKUP`):**
   - Prezentace nikdy automaticky neoznačuje záznam jako živý běh a nepřepíná potají na recorded-first.
   - Každý stupeň začíná živým zadáním kanonické otázky v Microsoft Foundry Playgroundu pod identitou **Jana Králová**.
   - Protože pozorované časy sekvenčních API běhů na kapacitě F8 činily v součtu **`1 217,8 s` (`20 min 18 s`)** bez klikání v portálu a komentáře (`Run 12`: `v0 = 44,9 s`, `v1 = 294,2 s`, `v2 = 287,6 s`, `v3 = 229,7 s`; `Run 11`: `v4 = 361,4 s`), **nelze v 30minutovém bloku garantovat dokončení všech pěti živých běhů za sebou**.
   - Řečnický průvodce i pult proto pracují s **pevnými časovými cutoffs bez opakovaných pokusů (0 retries)**: pokud živý běh u `v0`–`v3` nestihne svůj cutoff nebo vrátí chybu, řečník jedním klikem otevře označený **`ZÁZNAM VÝSLEDKU – není živý běh`**, nahlas to přizná a včas spustí další stupeň tak, aby vrchol **`karel-v4` odstartoval živě nejpozději v `18:30`** a měl plných **`7:00` min** na živé dokončení (u `v4` je záznam výslovně označen **`BACKUP – primárně živé demo`**).

---

## 2. Realistický 30minutový časový rozpočet (`00:00–30:00`, LIVE-first + cutoffs)

| Čas talku | Délka | Snímek / fáze | Pozorovaný API čas (F8) | Režim na pódiu a tvrdý cutoff (0 opakování) |
|---|---:|---|---:|---|
| `00:00–00:30` | `0:30` | `S01` Titulní snímek (`Frontier Transformation day`) | — | Uvítání, téma přechodu od jednoho agenta k řízenému prostředí. |
| `00:30–02:00` | `1:30` | `S02`–`S03` Co je Microsoft IQ a 4 pilíře | — | Smysl kontextu (L200) a čtyři pilíře (`Work IQ`, `Fabric IQ`, `Foundry IQ`, `Web IQ`). |
| `02:00–03:30` | `1:30` | `S04`–`S05` Případ ve 3 větách + žebřík `v0`–`v4` | — | Vztah `Dodavatel → Naše výroba → Zákazník` (`A/B`), role Jany a Karla, zkopírování kanonické otázky. **V `03:30` živý start `karel-v0` (Tab 2).** |
| `03:30–05:00` | `1:30` | `S06` Stupeň `v0` (bez kontextu) | `44,9 s` (`Run 12`) | **LIVE `karel-v0`.** **Cutoff `04:45`:** pokud živý běh neskončí do `04:45`, přepnout na **`Záznam v0`**. Ukázat hlavní pointu na `S06` a **v `05:00` živě spustit `karel-v1` (Tab 3)**. |
| `05:00–09:30` | `4:30` | `S07` Stupeň `v1` (`+ Fabric IQ`) | `294,2 s` (`4m 54s`, `Run 12`) | **LIVE `karel-v1`.** Během čekání stručně představit Fabric IQ (`zasoby`). Pozor: API čas v `Run 12` byl `4m 54s` — **při cutoffu `09:00`** nečekat přes limit, otevřít **`Záznam v1`**, ukázat `5 dní` na `S07` a **v `09:30` živě spustit `karel-v2` (Tab 4)**. |
| `09:30–14:00` | `4:30` | `S08` Stupeň `v2` (`+ Foundry IQ`) | `287,6 s` (`4m 48s`, `Run 12`) | **LIVE `karel-v2`.** Během běhu vysvětlit čtení firemních směrnic ze SharePointu. **Cutoff `13:30`:** pokud živý běh ještě běží, otevřít **`Záznam v2`**, shrnout limit `2 mil. Kč` na `S08` a **v `14:00` živě spustit `karel-v3` (Tab 5)**. |
| `14:00–18:30` | `4:30` | `S09` Stupeň `v3` (`+ Web IQ`) | `229,7 s` (`3m 50s`, `Run 12`) | **LIVE `karel-v3`.** Během běhu vysvětlit datovaný veřejný web (ČNB vs. neověřené počasí). **Cutoff `18:00`:** nestihne-li živý běh `18:00`, přepnout na **`Záznam v3`**, shrnout překročení limitu na `S09` a **nejpozději v `18:30` živě spustit finále `karel-v4` (Tab 6)**. |
| `18:30–25:30` | `7:00` | `S10` Stupeň `v4` (`+ Work IQ`) — **HLAVNÍ ŽIVÉ FINÁLE** | `361,4 s` (`6m 01s`, `Run 11`) | **Primárně ŽIVÉ DEMO `karel-v4`** (chráněné 7min okno pokrývá `6m 01s` z `Run 11`). Během běhu projít kontext M365 pod OBO identitou Jany; po dokončení ukázat živou odpověď `6 000 + 4 000 = 94 400 EUR` (+ volitelný bonus: zástup financí Pavel a 3 neodeslané návrhy). Pouze při chybě nebo **cutoffu `25:15`** použít tlačítko **`BACKUP v4`**. |
| `25:30–27:00` | `1:30` | `S11` Stopa v `Traces` a cesta rozhodnutí | — | Rychlý kontrast `v0` (`0` nástrojů) vs. `v4` (4 konektory, `OBO`, `do_action = 0`) na schématu / v Tab 7 (`Traces`). |
| `27:00–28:15` | `1:15` | `S12` Závěr `Agent 365 - od jednoho agenta k řízenému prostředí` | — | Platformní tečka: IQ dodává kontext, Agent 365 přidává `Observe / Govern / Secure` pro flotilu agentů. |
| `28:15–30:00` | `1:45` | Q&A a časová rezerva | — | Dotazy publika, případné otevření libovolného ze záznamů `v0`–`v4` pro detailní citace. |

> **Poctivá poznámka k latenci v průvodci i pultu:** Součet historických API běhů `Run 12` + `Run 11` je `20 min 18 s` čistého strojového času bez přepínání oken. Pokud portál v den ukázy poběží stejně dlouho jako API, minimálně u `v1` nebo `v2` zasáhne plánovaný 4,5min cutoff a řečník přejde na označený záznam, aby ochránil živé finále `karel-v4` a celkový limit `30:00`. Žádný běh se na pódiu neopakuje.

---

## 3. Přehled zjednodušené struktury snímků (`S01`–`S12`, limit `<= 65` slov na snímek)

Místo původních 17 snímků má prezentace **12 čistých, vzdušných snímků** bez duplicitních podkapitol:

| ID | Role snímku | Titulek / hlavní sdělení | Vizuál / kompozice (MS Ignite FY27) | Odhad slov | `.frag` |
|---|---|---|---|---:|---:|
| `S01` | Titulní obálka | **Od jednoho agenta k řízenému prostředí (Work IQ, Fabric IQ, Foundry IQ a Web IQ)** · `Frontier Transformation day · 26. 11. 2026` | `slide--title` s tmavým pozadím Ignite Pathways (`bg-dark-title.jpeg` / `bg-light-title.jpeg`), autentickým logem Microsoft a čtveřicí ikon IQ | ~24 | 0 |
| `S02` | Úvod Microsoft IQ | **AI agent je tak spolehlivý, jak hluboký má firemní kontext** | Architektonické schéma `Copilot + Foundry → Microsoft IQ → 3 domény kontextu → Důvěra` v `ig-multi-wrap` | ~42 | 0 |
| `S03` | 4 pilíře IQ | **Čtyři pilíře kontextu pro lidi i agenty** | Mřížka `2×2` s oficiálními ikonami L200/Ignite a statusovými štítky (`GA`, `GA základ · Ontologie Preview`, `Preview`, `Vybraní zákazníci`) | ~52 | 0 |
| `S04` | Zasazení případu (3 věty + 1 schéma) | **Třítýdenní výpadek součástky: Jana rozhoduje, Karel skládá kontext** | `slide--pathways-demo`: vlevo 3 prosté věty (výpadek dodavatele, Jana hledá náhradu, Karel dostává 4 vrstvy kontextu); vpravo jednoduchý SVG vztahový diagram **`DODAVATEL → NAŠE VÝROBA (Jana + Karel) → ZÁKAZNÍK`** + stranou **`Náhradní dodavatel A / B`** | ~48 | 0 |
| `S05` | Experiment `v0`–`v4` + kanonická otázka | **Stejná otázka v pěti krocích: další kontext mění rozhodnutí** | 5stupňový žebřík `karel-v0` až `karel-v4` s ikonami IQ + v záhlaví doslovná neměnná otázka pro živé demo | ~54 | 0 |
| `S06` | Stupeň `v0` (bez kontextu) | **v0 bez kontextu: „Mám obecnou radu, ne konkrétní rozhodnutí.“** | Horní pás `BDM` (dopad: obecný postup, nelze rozhodnout) + spodní pás `TDM` (`0 nástrojů`, doslovný výřez z `karel-v0:8`, kontrola *Co přibylo / Splnění*) | ~52 | 0 |
| `S07` | Stupeň `v1` (`+ Fabric IQ`) | **v1 + Fabric IQ: „Zásoby vydrží jen 5 dní.“** | Horní pás `BDM` s měřítkovým grafem **`5 dní zásoba (3 000 ÷ 600 ks/den)` proti `21 dnům výpadku`** → nutná náhrada + spodní pás `TDM` (`+ fabric`, zdroj `zasoby`, kontrola *Co přibylo / Splnění*) | ~54 | 1 |
| `S08` | Stupeň `v2` (`+ Foundry IQ`) | **v2 + Foundry IQ: „Nákup nad 2 miliony musí schválit finance.“** | Horní pás `BDM` s vizuální hranicí pravomoci (`≤ 2 mil. Kč nákupčí` vs. `> 2 mil. Kč finance`, cena v Kč bez webu zatím neznámá) + spodní pás `TDM` (`+ foundry_iq`, citace *Směrnice SM-NAK-07, čl. 2–3*, kontrola) | ~55 | 0 |
| `S09` | Stupeň `v3` (`+ Web IQ`) | **v3 + Web IQ: „Náš náhradní nákup je nad schvalovacím limitem.“** | Horní pás `BDM` s prahovým grafem předběžné nabídky `92 000 EUR` přepočtené oficiálním kurzem ČNB přes hranici `2 000 000 Kč` (nutné schválení financí, předběžná varianta) + spodní pás `TDM` (`+ web-iq`, `cnb.cz` kurz `24,380 Kč/EUR` z `11. 11. 2026` v `Run 12`, kontrola) | ~58 | 1 |
| `S10` | Stupeň `v4` (`+ Work IQ`) | **v4 + Work IQ: „Jeden dodavatel nestačí: 6 000 + 4 000.“** | Horní pás `BDM` se skládaným grafem `6 000 + 4 000 ks` za **`94 400 EUR`** (místo `92 000 EUR`) + podmínka písemného souhlasu zákazníka pro Litware + spodní pás `TDM` (`+ work_iq`, Teams zpráva nákupčího, `do_action = 0`, kontrola) | ~58 | 1 |
| `S11` | Auditovatelnost a `Traces` | **Každý krok má v Microsoft Foundry dohledatelný zdroj i stopu** | Architektonické schéma `Jana (Entra ID OBO) → karel-v0..v4 (GPT 6.1 Sol) → 4 konektory IQ + Foundry Traces` (`v0: 0 volání` → `v4: pouze čtení, 0× zápis`) | ~50 | 0 |
| `S12` | Závěr `Agent 365` | **Agent 365 - od jednoho agenta k řízenému prostředí** | Zachovaný schválený platformní závěr: přemostění *IQ dodává kontext → Agent 365 dodává provozní model*, 3 pilíře (`Dohled / Observe`, `Správa / Govern`, `Zabezpečení / Secure`) a závěrečná triáda důvěry | ~58 | 0 |

---

## 4. Detailní rozpis zjednodušených snímků `S04`–`S11`

### `S04` — Zasazení případu (bez zahlcení slovníkem)
- **Titulek:** `Třítýdenní výpadek součástky: Jana rozhoduje, Karel skládá kontext`
- **Text vlevo (3 krátké věty):**
  1. Vyrábíme výrobek, ale dodavatel má třítýdenní výpadek klíčové součástky.
  2. **Jana** potřebuje rozhodnout, jak zajistit náhradní dodávku.
  3. **Karel** dostává postupně firemní data, dokumenty, web a pracovní komunikaci.
- **Vizuál vpravo (nové čisté SVG `scene-supply-simple.svg` / inline SVG v paletě Ignite FY27):**
  - Hlavní horizontální tok: **`DODAVATEL`** *(výpadek 3 týdny)* ⇢ **`NAŠE VÝROBA`** *(Jana rozhoduje · Karel pomáhá)* → **`ZÁKAZNÍK`**.
  - Stranou pod hlavní linkou větev: **`Náhradní dodavatel A`** a **`Náhradní dodavatel B`** směřující do `NAŠE VÝROBA`.

### `S05` — Žebřík `v0`–`v4` a neměnná otázka
- **Titulek:** `Stejná otázka v pěti krocích: další kontext mění rozhodnutí`
- **Pás se zadáním:** Doslovná kanonická otázka: *„Northwind posouvá dodávky K-200 o 3 týdny. Co mám udělat? Připrav mi doporučení na poradu vedení ve 14:00.“*
- **5 stupňů v `ig-multi-wrap`:**
  - `v0` Bez kontextu → obecná rada
  - `v1` `+ Fabric IQ` → zásoby a výroba
  - `v2` `+ Foundry IQ` → interní směrnice
  - `v3` `+ Web IQ` → oficiální kurz
  - `v4` `+ Work IQ` → zprávy kolegů (`ŽIVÉ DEMO`)

### `S06`–`S10` — Jednotná dvouvrstvá šablona `BDM` + `TDM`
Každý ze snímků `S06`–`S10` dodržuje identickou čitelnou mřížku:
1. **Horní karta `BDM — Dopad pro rozhodnutí` (`ig-highlight-shell` / hlavní plocha + jednoduchý SVG graf):**
   - Jedna věta dopadu pro Janu v běžné řeči rolí (`dodavatel`, `nákupčí`, `finance`, `zákazník`), bez seznamu zakázek či paragrafů.
2. **Spodní karta `TDM — Důkaz a kontrola splnění` (`ig-inset` pás):**
   - **Zdroj / nástroj:** ikona + přesný název připojeného nástroje a citovaného záznamu z odpovědi (`0 nástrojů` → `fabric: zasoby` → `foundry_iq: SM-NAK-07` → `web-iq: ČNB 11. 11. 2026` → `work_iq: Teams nákupčího, do_action = 0`).
   - **Kontrola fáze (2 krátké body):** `Co přibylo` + `Splnění`.

Konkrétní obsah a anti-leak kázeň na `S06`–`S10`:
- **`S06` (`v0`):**
  - Titulek: `v0 bez kontextu: „Mám obecnou radu, ne konkrétní rozhodnutí.“`
  - BDM: Obecný krizový postup bez čísel skladu, pravidel i cen — Jana podle něj rozhodnout nemůže.
  - TDM: `0 nástrojů` · `karel-v0:8`: *„…nemám k dispozici Fabric, Foundry IQ, Work IQ ani webové nástroje…“* · **Co přibylo:** žádné zdroje · **Splnění:** přizná chybějící data, nic si nevymyslí.
- **`S07` (`v1 + Fabric IQ`):**
  - Titulek: `v1 + Fabric IQ: „Zásoby vydrží jen 5 dní.“`
  - BDM + SVG pruh: Sklad `3 000 ks` při spotřebě `600 ks/den` pokryje **5 dní** z **21denního** výpadku — nutná náhradní dodávka. *(Bez tabulky 6 zakázek a bez EUR cen na slidu.)*
  - TDM (`.frag`): `+ fabric` (`DataAgent_da_contoso_moravia`, tabulka `zasoby`) · **Co přibylo:** provozní data výroby · **Splnění:** zdroj `zasoby` + výpočet `3 000 ÷ 600 = 5 dní`.
- **`S08` (`v2 + Foundry IQ`):**
  - Titulek: `v2 + Foundry IQ: „Nákup nad 2 miliony musí schválit finance.“`
  - BDM + SVG práh: Nákupčí schvaluje jen do `2 000 000 Kč`; nad limit rozhodují finance (cenu v Kč bez kurzu zatím neznáme).
  - TDM: `+ foundry_iq` (`kb-contoso-moravia`, *Směrnice SM-NAK-07, čl. 2–3*) · **Co přibylo:** smlouvy a směrnice · **Splnění:** dohledal konkrétní pravidlo a limit `2 mil. Kč`.
- **`S09` (`v3 + Web IQ`):**
  - Titulek: `v3 + Web IQ: „Náš náhradní nákup je nad schvalovacím limitem.“`
  - BDM + SVG měřítko: Předběžná varianta `92 000 EUR` po přepočtu oficiálním kurzem ČNB překračuje `2 000 000 Kč` — nutné schválení financí (nejde o potvrzenou kapacitu ani objednávku).
  - TDM (`.frag`): `+ web` (`web-iq`, `cnb.cz`: v záznamu `11. 11. 2026` kurz `24,380 Kč/EUR` → `2 242 960 Kč`) · **Co přibylo:** datovaný veřejný web · **Splnění:** aplikoval směrnici na doložený kurz s datem.
- **`S10` (`v4 + Work IQ`):**
  - Titulek: `v4 + Work IQ: „Jeden dodavatel nestačí: 6 000 + 4 000.“`
  - BDM + SVG split graf: Zpráva nákupčího omezuje dodavatele A na `6 000 ks` → kombinace **`6 000 + 4 000 ks`** mění cenu z `92 000` na **`94 400 EUR`**; Litware vyžaduje písemný souhlas zákazníka.
  - TDM (`.frag`): `+ work_iq` (`Teams` nákupčího `max 6 000 ks`, `OBO` Jana, **`0×` odesláno/uloženo**) · **Co přibylo:** pracovní komunikace M365 · **Splnění:** citoval zprávu, změnil plán na `94 400 EUR`, nic neodeslal.

---

## 5. Architektura připravených záznamů výsledků (`v0`–`v3` + `v4` `BACKUP`)

### 5.1 Kanonické zdroje a integrita
Záznamy se generují deterministicky v `build_deck.py` přímo z repozitářové evidence (s kontrolou SHA-256 otisků proti `manual-adjudication-v1.json`):
- `v0`: `docs/evidence/issue-13-run12/v0-response.json` (`karel-v0:8`, `resp_06162c96…`, `12. 11. 2026`, `44,9 s`, raw `PASS`)
- `v1`: `docs/evidence/issue-13-run12/v1-response.json` (`karel-v1:8`, `resp_0de97946…`, `12. 11. 2026`, `294,2 s`, raw `PASS` + poznámka k normalizaci hlavičky v checkeru)
- `v2`: `docs/evidence/issue-13-run12/v2-response.json` (`karel-v2:7`, `resp_0eff9b36…`, `12. 11. 2026`, `287,6 s`, raw `PASS`)
- `v3`: `docs/evidence/issue-13-run12/v3-response.json` (`karel-v3:5`, `resp_0c0ad1e0…`, `12. 11. 2026`, `229,7 s`, raw `FAIL` na `web-approval` → `hybrid-v1` manuální `PASS`)
- `v4` (**`BACKUP`**): `docs/evidence/issue-13-run11/v4-response.json` (`karel-v4:12`, `resp_0f4d5939…`, `12. 11. 2026`, `361,4 s`, raw `FAIL` na `web-approval` → `hybrid-v1` manuální `PASS`, `do_action = 0`)

### 5.2 Povinné označení, oddělení citací a sanitizace
Každý záznam zobrazuje nahoře nepřehlédnutelný varovný štítek:
- **`ZÁZNAM VÝSLEDKU – není živý běh`** (a u `v4` navíc **`BACKUP – primárně živé demo`**)
- Jasné určení povahy artefaktu: *„Historický textový záznam Responses API běhu pod identitou Jany Králové z 12. 11. 2026 — nejde o snímek obrazovky Foundry portálu, živou nahrávku ani nové ověření prostředí.“*
- Tři vizuálně oddělené sekce v každém záznamu:
  1. **Přehled pro publikum (naše vysvětlení BDM/TDM — zřetelně označené jako komentář k záznamu):** hlavní zjištění fáze + klíčový doslovný výřez z odpovědi a vráceného nástroje.
  2. **Vrácené důkazy z nástrojů (`mcp_call` output — doslovné citace ze zdrojů):** skutečně vrácený text z `fabric`, `foundry_iq`, `web` (`denni_kurz.txt` platný `11. 11. 2026`, `TudyNE`, `ČHMÚ`) a `work_iq` (`Teams` zprávy Lukáše a Martiny, e-maily Klause a Martina Kučery, kalendář `Porada vedení`, odepření `automaticRepliesSetting`, `do_action = 0`).
  3. **Úplná doslovná odpověď agenta (`output[-1]` — 100% věrný originál ze souboru `v*-response.json`):** celá nezkrácená uložená odpověď + tabulka metadat a pravdivého verdiktu (`automated_verdict` vs. `hybrid-v1` manuální přezkum).
- **Bezpečnostní sanitizace (`sanitize_evidence_text`):** při extrakci metadat a surových `mcp_call` výstupů se odstraňují/maskují interní domény `@*.onmicrosoft.com`, interní identifikátory chatů `@unq.gbl.spaces`, Graph ID zpráv (`AQMk…`), interní SharePoint drive ID (`/drives/b!…`), interní URL/GUIDy workspace a AI Search (`srch-miq-…`, `workspaces/<uuid>`) a sledovací redirecty `api.microsoft.ai/ck/…` / `ping/llmLog`. Automatický unit test ověří, že žádný z těchto řetězců nepronikne do žádného generovaného HTML.

### 5.3 Okamžité offline otevření a návrat do hlavního toku (bez porušení `html-docs` validátoru)
1. **Přímo v prezentaci `karel-microsoft-iq-prezentace.html`:**
   - Snímky v `.deck-stage` zůstávají 100% neinteraktivní (žádné `<button>`, `<a>`, `<details>` uvnitř `.slide`, plná shoda s `validate.js`).
   - Dokumentový skript `assets/backup-records.js` (vložený do standalone HTML stejně jako `deck.js`) přidá do ovládací lišty `.deck-controls` kontextové tlačítko (a klávesovou zkratku **`B`**):
     - na `S06`–`S09`: **`Záznam v0`** / **`Záznam v1`** / **`Záznam v2`** / **`Záznam v3`**,
     - na `S10`: **`BACKUP v4 (živě primární)`**,
     - na ostatních snímcích: **`Záznamy v0–v4`**.
   - Kliknutí otevře nativní `<dialog id="ig-backup-dialog" aria-label="Záznam výsledku">` mimo `.deck-stage` (skrytý při tisku `@media print`, bez `<h1>`), s přepínačem `v0` | `v1` | `v2` | `v3` | `v4 BACKUP` a výrazným tlačítkem **`← Zpět do živé prezentace (Esc)`**, které modal zavře a vrátí fokus přesně na rozehraný snímek.
2. **Samostatný offline balík `zaznamy-vysledku.html` + propojení z `presenter-console.html`:**
   - `build_deck.py` generuje také samonosný offline soubor **`zaznamy-vysledku.html`** obsahující všech 5 záznamů (`#v0` až `#v4`) ve stylu MS Ignite FY27 (pro přímou publikaci do session files, samostatné prohlížení nebo druhou záložku).
   - `presenter-console.html` obsahuje 30minutový časovač s indikací cutoffu aktuálního stupně a pět přímých tlačítek (`Záznam v0`..`Záznam v3`, `BACKUP v4`), která otevřou příslušný záznam (v připojeném okně prezentace přes `BroadcastChannel` i v offline čtečce `zaznamy-vysledku.html#vX`) a tlačítko **`Zpět na živý snímek`**.
