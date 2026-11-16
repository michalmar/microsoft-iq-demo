# Upravený storyboard prezentace (v2) a vypořádání kritické revize

- **Projekt / Demo:** Microsoft IQ: *Karel a dodávka, která nedorazí*
- **Předchozí procesní artefakty:**
  1. Zachovaný první návrh: `presentations/microsoft-iq-demo/process/01-storyboard-v1.md`
  2. Samostatný kritický posudek: `presentations/microsoft-iq-demo/process/02-critical-review.md` (`CR-01` až `CR-14`)
- **Stav dokumentu:** `v2 — schválená výrobní předloha` (**0 nevyřešených závažných nálezů**, všech 14 nálezů `CR-01`–`CR-14` explicitně vypořádáno níže; teprve po uložení tohoto dokumentu začíná výroba prezentace)
- **Uzamčený formát dodávky:** Samonosná offline HTML5 prezentace postavená na kanonickém design systému a deck runtime `html-docs` (`16:9`, škálované plátno `1280×720` → `1920×1080`, `tokens.css` s výchozím tmavým režimem a přepínáním `Dark/Light` i 4 akcentů Microsoftu, `compositions.css` pro obrazové scény) se strukturovaným editovatelným Python 3.11+ generátorem (`build_deck.py`) napojeným na `src/miq_demo/scenario.toml`, editovatelným HTML zdrojem, jednosouborovým offline exportem `karel-microsoft-iq-prezentace.html` (přes `file://` bez webového serveru a bez externích URL) a doprovodným řečnickým průvodcem `presenter-guide.md` + pultem `presenter-console.html` svázaným s `S01`–`S13`.

---

## 1. Kompletní vypořádání připomínek z kritické revize (`CR-01` až `CR-14`)

| ID | Závažnost | Shrnutí nálezu kritika | Rozhodnutí | Konkrétní provedená změna ve storyboardu `v2` |
|---|---|---|---|---|
| `CR-01` | **ZÁVAŽNÝ** | Rozpor mezi stavem `#17` na GitHubu vs. textem `README.md`/`demo-runbook.md`; míchání dvou historických kurzů ČNB (`24,380` na `S07` vs. `24,425` na `S09`); verze `:8/:7/:5/:12` v nadpisech slidů. | **Zapracováno** | 1) Ukázkové korunové přepočty na `S08` (`v3`), `S10` (`v4`) i v řečnických podkladech jsou **sjednoceny na jediný v repozitáři doložený kurz `24,380 Kč/EUR`** (ČNB `11. 11. 2026`, `docs/evidence/issue-13-run12/` a `issue-13-run11/`: `v3 = 2 242 960 Kč`, `v4 = 2 301 472 Kč`, čistý rozdíl variant `+2 400 EUR = +58 512 Kč`) s výslovným uvedením kurzu i data platnosti přímo na plátně; živý běh načte aktuálně platný kurz ČNB s uvedeným datem. 2) V řečnické a evidenční poznámce je přesně rozlišeno: uživatelské potvrzení Playgroundu `v1`/`v4` pod Janou bez dodatečných přihlašovacích/consent promptů proběhlo (`#17` uzavřeno 14. 11.), avšak **portálová cesta v `Traces`, živý běh `#14` ze zastavené kapacity do `GO` a záložní nahrávky + generálka `#19` hotové nejsou**. 3) Čísla revizí agentů (`:8`, `:7`, `:5`, `:12`) jsou odstraněna z nadpisů slidů do poznámek. |
| `CR-02` | **ZÁVAŽNÝ** | Časový kolaps v okně `v4` (`361,4 s` běhu nechávalo jen ~34 s na čtení odpovědi); spoiler 3 návrhů před Playgroundem; nereálných `75 s` na proklikání 5 stop v živých `Traces`. | **Zapracováno** | 1) Harmonogram je přesně zarovnán na 35minutový rozpočet v `docs/demo-runbook.md`: úvod `S01–S03` (`00:00–04:00`), `v0` (`04:00–06:00`), `v1` (`06:00–12:00`), `v2` (`12:00–18:00`), `v3` (`18:00–23:00`) a **plné 7minutové okno `v4` (`23:00–30:00`, `Cutoff 30:00`)**, takže pro `361,4 s` běhu zbývá dostatečná rezerva i na přečtení živé odpovědi v Playgroundu. 2) Během čekání na `karel-v4` se promítají pouze **2 slidy** (`S09` = 3 zprávy v M365 Jany; `S10` = split `94 400 EUR` a ekonomická návratnost); teprve **po ukázce živé odpovědi v Playgroundu** následuje `S11` (shrnutí 3 neodeslaných návrhů, `0× do_action` a Janin 4krokový plán na `14:00`). 3) Blok `Traces` (`30:00–32:00`, `2 min`) má 8blokové schéma přímo na slidu `S12` a v živém portálu otevírá jen **kontrast `v0` (0 nástrojů) vs. `v4` (`work_iq fetch`, `0× do_action`)**. |
| `CR-03` | **ZÁVAŽNÝ** | Kritické informační přetížení slidu `Foundry IQ` (48h osa + 4 karty + srovnání kusů + >18 čísel na jediné ploše). | **Zapracováno** | Běh `karel-v2` (`~4 min 48 s`) nyní pokrývají **dva vzdušné, kompozičně odlišné slidy**: **`S06` (Smluvní hodiny a pokuta u #4711)** s 48h časovou osou uzávěrek (`26. 11. 22:14` a `27. 11. 22:14`) a výpočtem sankce u `#4711` (`44 500 Kč/den`, strop `890 000 Kč`) a **`S07` (Nákupní a schvalovací mantinely)** se srovnáním `9 600 ks vs. 10 000 ks` (`NP-2026/118`), pravidlem schválených dodavatelů a limitem CFO `2 000 000 Kč` dle kurzu ČNB (`SM-NAK-07`). Celkový počet slidů se mění z 12 na **13 (`S01`–`S13`)**. |
| `CR-04` | **ZÁVAŽNÝ** | Chybějící vizualizace ekonomického smyslu příplatku `+2 400 EUR` na plátně; geometrický rozpor míchání `ks` a `EUR` v jednom skládaném grafu; nevysvětlený přechod `9 600 → 10 000 ks`. | **Zapracováno** | 1) Na `S10` (`v4` split) jsou **dva oddělené, měřítkově čisté grafy**: horizontální kapacitní pruh v **`ks`** (`6 000 ks Tailwind + 4 000 ks Litware = 10 000 ks`) a nákladové srovnání v **`EUR`** (`92 000 EUR` neproveditelné vs. `55 200 + 39 200 = 94 400 EUR`). 2) Přímo na plátně `S10` je dominantní **karta ekonomické návratnosti (ROI)**: příplatek **`+2 400 EUR` (`+58 512 Kč`)** odpovídá jen **`1,3 dne` penále u `#4711` (`44 500 Kč/den`, strop `890 000 Kč`)** a chrání zakázku za **`8,90 mil. Kč`** před zastavením linky. 3) Na `S07` je jasně vysvětlena provozní rezerva `400 ks` v `NP-2026/118` (`9 600 ks` čistý schodek → `10 000 ks` nákupní požadavek, proto přechod z `88 320 EUR` ve `v1` na `92 000 EUR` od `v2`). |
| `CR-05` | **ZÁVAŽNÝ** | Rizika HTML formátu pod `file://` (CORS, fonty, ES moduly), obtížná ruční editace minifikovaného HTML, únik poznámek při zrcadlení projektoru a ořez výšky při viditelných záložkách. | **Zapracováno** | Uzamčena **Varianta A postavená na kanonickém `html-docs` deck runtime** se 4 architektonickými zárukami (viz oddíl 2): (a) **100% `file://` samonosnost** (žádné `fetch()`, žádné ES moduly, žádné CDN, systémová typografie s plnou českou diakritikou, inline `<svg>` diagramy/grafy a zabalené lokální SVG scény přímo v `build_deck.py`), (b) **Python 3.11+ stdlib generátor (`build_deck.py`)** napojený na `scenario.toml` produkující čistě odsazený editovatelný HTML zdroj i jednosouborový export, (c) **fyzické oddělení řečnických poznámek od projekčního plátna** do doprovodného `presenter-guide.md` a offline řečnického pultu `presenter-console.html` (s časovačem 35min runbooku, kopírováním kanonické otázky a nouzovými daty `Run 12`/`Run 11`), takže na zrcadleném projektoru nemohou poznámky nikdy uniknout, (d) **fixní plátno `16:9` (`1280×720` škálované na `1920×1080` i `1440×820`)** a `@media print` pravidla pro 13stránkový 16:9 PDF tisk ve světlé paletě. |
| `CR-06` | **STŘEDNÍ** | Rozpor `jobTitle` v `identities.py` (Martina = *Vedoucí plánování výroby*, Pavel = *Obchodní ředitel*) vs. `scenario.toml`/`SM-NAK-07` (*CFO* / *Zástupce CFO*); zjednodušené tvrzení „Work IQ jen ke čtení“ vůči viditelnému `do_action` v `Traces`. | **Zapracováno** | 1) Na slidech uvádíme směrnicové role (`CFO` / `zástupce CFO dle SM-NAK-07`) a v řečnických poznámkách `S09`/`S12` upozorňujeme prezentujícího na katalogový `jobTitle` z `identities.py`. 2) Na `S11` a `S12` je bezpečnost Work IQ popsána přesně: **„Čtení přes `fetch` / `get_schema`; zápisový `do_action` uzamčen povinným schválením (`require_approval: always`) · `0×` voláno“**. |
| `CR-07` | **STŘEDNÍ** | Nepřesné vymezení novinky u Klause Webera na `v4`; nejasná hranice vstupu pro `v0`; přeskakování mezi příběhem a architekturou v závěru (`S10 → S11 → S12`). | **Zapracováno** | 1) Na `S09` (`Work IQ`) je u Klause přesně zdůrazněn **posun urgence a pořadí kroků** z e-mailu `25. 11. 16:35` (*„December is critical“*, hrozba zastavení linky u `#4711` a příkaz **okamžitě telefonovat před rozhodnutím**), nikoli samotná existence jména Klaus (známého ze smlouvy od `v2`). 2) Na `S03`/`S04` je zdůrazněno, že Karel dostává jen holou dvouvětou otázku bez faktů ze `S02`. 3) Závěr je seřazen plynule: **`S11` (Janino rozhodnutí ve 14:00 a 3 neodeslané návrhy) → `S12` (Architektura a pohled do Traces) → `S13` (Syntéza přínosu kontextu `v0–v4` a Q&A kotva)**. |
| `CR-08` | **STŘEDNÍ** | Chybějící ergonomie přepínání záložek v prohlížeči, chybějící doslovná věta z runbooku pro záložní běh a nepokrytý stav před dokončením nahrávek `#19`. | **Zapracováno** | 1) Definováno pevné rozložení 7 záložek v profilu Jany (`Ctrl/Cmd+1..7`) a tlačítko pro zkopírování otázky v `presenter-console.html`. 2) Do `presenter-guide.md` i `presenter-console.html` je vložena doslovná věta z `docs/demo-runbook.md`: **„Toto je zaznamenaný běh, ne právě dokončená živá odpověď.“** 3) V souladu s `CR-05` jsou nouzové shrnutí a čísla ze zmrazených `Run 12` (`v0–v3`) a `Run 11` (`v4`) s jasným označením historického běhu umístěny v odděleném pultu `presenter-console.html` a průvodci `presenter-guide.md` (nikoli na projekčním plátně, aby na zrcadleném projektoru nemohly uniknout poznámky a nevznikl falešný dojem existence videí `#19`). |
| `CR-09` | **STŘEDNÍ** | Světelný „zebra efekt“ střídání tmavých/světlých slidů v závěru a opakování tříkartových mřížek. | **Zapracováno** | 1) V souladu s kanonickým design systémem `html-docs` (`tokens.css` — jeden globální vzhled `Dark/Light` + jeden aktivní akcent napříč celým dokumentem, žádné přepisování tokenů po jednotlivých slidech) je odstraněno rušivé střídání pozadí mezi slidy: celá prezentace drží jednotný režim (`data-default-theme="dark"` pro večerní/sálovou projekci s okamžitým přepínačem `Light` pro přesvětlenou místnost a automatickou světlou paletou pro PDF tisk), zatímco emoční rytmus nesou **obrazové kompozice `compositions.css`** (`hero` na `S01`/`S13`, `split` a `diagonal` s autorskými scénami na `S02`/`S04`/`S09` vs. čistá datová a architektonická schémata na `S03`, `S05`–`S08`, `S10`–`S12`). 2) Každý slide má odlišnou kompoziční kostru a nepřekračuje limit `65 slov` na projekční plochu. |
| `CR-10` | **STŘEDNÍ** | Přemíra ručního krokování (~28 fragmentů) zdržující při živém demu a skrývající obsah při Q&A. | **Zapracováno** | Ruční krokování zredukováno na **pouze 3 slidy (celkem 6 kroků v celé prezentaci)**: `S05` (2 kroky: sklad → zakázky), `S09` (2 kroky: interní chaty Lukáš/Martina → zákaznický e-mail Klaus/kalendář) a `S10` (2 kroky: zablokovaný `v3` vs. split `v4` → ekonomická návratnost a podmínky). Všech zbývajících **10 slidů se otevírá okamžitě kompletních**; klávesa `A` okamžitě odhalí vše pro Q&A; plně respektováno `prefers-reduced-motion`. |
| `CR-11` | **STŘEDNÍ** | Pronikání nízkoúrovňového API žargonu (`bez JS`, `mailboxSettings`, `hybrid-v1`, `liveCrawl`) na příběhové slidy a přehlcených 12 uzlů na architektonickém slidu. | **Zapracováno** | Příběhové slidy vyčištěny do srozumitelného manažerského jazyka (technické detaily přesunuty do řečnického okna). Architektonické schéma na `S12` zjednodušeno na **8 velkých, okamžitě čitelných bloků** (`Jana → Karel ve Foundry → 4 IQ zdroje s odznaky identit → Foundry Traces`). Shrnutí na `S13` zhuštěno na úderná hesla. |
| `CR-12` | **STŘEDNÍ** | Systémová emoji s nejednotným vzhledem macOS/Windows, míchání `EUR` a `€`, drobná písma `15–16 pt` a chybějící pravidla české typografie. | **Zapracováno** | 1) Znaková emoji nahrazena na slidech **vlastními vektorovými SVG ikonami** ve 4 sémantických barvách (emoji zůstávají jen tam, kde citujeme pravidlo instrukcí Karla v poznámce). 2) Měny sjednoceny všude na **`Kč`** a **`EUR`** s pevnou mezerou a desetinnou čárkou (`9,20 EUR/ks`, `24,380 Kč/EUR`). 3) Minimální velikost písma na plátně zvýšena na **`≥ 18 pt` (`≥ 24 px` na `1920×1080`)**, poznámky pod čarou ze slidů odstraněny. 4) Sestavovací skript automaticky vkládá české nezlomitelné mezery (`v, s, k, z, o, u, i, a`, data `26. 11. 2026`, `č. 4711`, `Čl. II`), české uvozovky `„…“`, pomlčky `–` a typografický minus `−` (`U+2212`). |
| `CR-13` | **DROBNÝ** | Na `S05` chybí vysvětlení, proč je `#4712` (`8. 12.`) splatná dříve než `#4711` (`12. 12.`) a proč 5denní sklad ohrožuje všech 6 zakázek. | **Zapracováno** | U `#4712` v grafu doplněn štítek **`nejbližší termín (8. 12.)`** vedle dominantní `#4711` (`8,90 mil. Kč, 12. 12.`) a u bilance skladu jasně uvedeno, že zásoba dojde za `5 dní` (`~1. 12.`) a `21denní` výpadek narušuje výrobní plán všech `6` otevřených zakázek. |
| `CR-14` | **DROBNÝ** | Bezvýhradný štítek `Živé demo` na `S01` a chybějící upozornění na hranice příkazu `#14` (`NEEDS-REVIEW`, zákaz resetu v `T-10`). | **Zapracováno** | Štítek na `S01` upraven na přesné **`Komentovaná ukázka v češtině · 35 min`** a provozní tabulka i poznámky obsahují přesné hranice `#14` (offline otestováno, končí na `NEEDS-REVIEW` do ruční kontroly webu, nespouštět reset v `T-10`), `#17` a `#19`. |

---

## 2. Uzamčené rozhodnutí o prezentačním formátu a technické architektuře (`html-docs` Deck)

Na základě srovnání ve `v1`, oponentury `CR-05` a pravidel skillu `html-docs` je závazně zvolena **samonosná offline HTML5 prezentace postavená na kanonickém `html-docs` deck runtime (`deck.css`, `deck.js`, `tokens.css`, `compositions.css`) s editovatelným Python/HTML zdrojem a odděleným řečnickým průvodcem**:

1. **Dvojí upravitelnost bez externích závislostí:**
   - `presentations/microsoft-iq-demo/build_deck.py` (čistý **Python 3.11+ stdlib**, žádné nové pip/npm balíčky, s podporou `--date` / `DEMO_DATE`) načítá a ověřuje čísla přímo proti `src/miq_demo/scenario.toml` (`miq_demo.scenario.load_scenario`), sdílí formátování s `miq_demo.documents` a generuje čistě odsazený editovatelný zdroj `karel-microsoft-iq-prezentace.source.html`, samonosný jednosouborový export `karel-microsoft-iq-prezentace.html` (se zabalenými styly, skripty, SVG scénami v base64 data URI a plnou hlavičkou licence MIT), řečnický průvodce `presenter-guide.md` a offline řečnický pult `presenter-console.html`.
2. **100% offline běh přes `file://` a soulad s `html-docs` design systémem:**
   - Nulové externí URL, nulové `fetch()` požadavky, nulové ES moduly (`type="module"`), nulové stahování webových fontů (systémová typografie `--font-sans` / `--font-mono` s plnou podporou české diakritiky na macOS i Windows).
   - Kanonické tokeny `tokens.css` (`Dark` `#101010`/`#191919` jako výchozí sálový režim, `Light` `#fafafa`/`#ffffff` jedním kliknutím pro přesvětlené místnosti a automaticky pro PDF tisk; jeden aktivní akcent z čtveřice Microsoft barev `Blue`/`Red`/`Green`/`Yellow`).
   - Kombinace **5 bohatých autorských SVG scén** (`assets/scene-*.svg` v kompozicích `compositions.css`: `hero`, `split`, `diagonal`, `oval`) s přirozenými materiálovými barvami (hliník, měděné piny K-200, jantarové nasvícení linky) a **8 sémantických inline `<svg>` diagramů a datových grafů** reagujících na aktivní téma a akcent (`var(--accent)`, `var(--surface-2)`, `var(--text)`). Každý snímek dodržuje projekční strop **`≤ 65 slov`**.
3. **Ergonomie pro živé demo na pódiu:**
   - **Fixní plátno `16:9` (`1280×720` proporcionálně škálované přes `--deck-scale` na `1920×1080`, `1440×820` i libovolný projektor)** — prezentující může nechat nahoře viditelnou lištu 7 záložek (`Tab 1: Prezentace`, `Tab 2–6: karel-v0..v4`, `Tab 7: Traces`) bez ořezu či scrollování; runtime drží `Screen Wake Lock`.
   - **Střídmé krokování (`.frag`) pouze na 3 slidech (`S05`, `S09`, `S10` — celkem 6 kroků)**; klávesa `A` (`Animations`) přepne mezi krokováním a okamžitým zobrazením celých slidů; `O` (`Slides`) otevře rejstřík všech 13 snímků; `PageDown`/`PageUp` přeskakuje celé snímky; `prefers-reduced-motion: reduce` zobrazí vše bez animací.
   - **Oddělený řečnický průvodce a pult (`presenter-guide.md` + `presenter-console.html`)**: protože projekční plocha `html-docs` decku nesmí obsahovat skryté texty ani interaktivní panely, jsou podrobné řečnické poznámky `S01`–`S13`, odpočet 35minutového runbooku, tlačítko pro zkopírování kanonické otázky a **nouzové ověřené úryvky z `Run 12` / `Run 11`** (s povinnou větou *„Toto je zaznamenaný běh, ne právě dokončená živá odpověď.“*) uloženy v samostatném offline pultu pro obrazovku notebooku — s nulovým rizikem úniku na zrcadlený projektor.
   - **Tisk / PDF výstup (`PDF` tlačítko / `Cmd+P`)**: `@media print` vykreslí přesně 13 stran formátu `16:9` ve světlé paletě s plně zobrazenými kroky a bez ovládací lišty.

---

## 3. Upravený časový plán 35 minut a organizace prohlížeče

**Příprava prohlížeče v dedikovaném profilu Jany Králové (T-10 — nespouštět reset/reseed!):**
`Záložka 1`: otevřená `karel-microsoft-iq-prezentace.html` (+ na notebooku v samostatném okně `presenter-console.html` nebo `presenter-guide.md`) · `Záložky 2–6`: Foundry Playground pro `karel-v0` až `karel-v4` s čistou novou konverzací · `Záložka 7`: pohled `Traces` v projektu `miq-demo`.

| Časové okno (`demo-runbook.md`) | Trvání | Segment | Slidy (kompozice, kroky) | Akce v živém demu (`ai.azure.com` jako Jana) | Cutoff & pravdivá záložní cesta |
|---|---|---|---|---|---|
| `00:00–04:00` | 4 min | Úvod & pravidla | `S01` (`hero`, 0 kr.) → `S02` (`split`, 0 kr.) → `S03` (schodiště, 0 kr.) | Zkopírování kanonické otázky jedním klikem v `presenter-console.html` | — |
| `04:00–06:00` | 2 min | `v0` (bez nástrojů) | `S04` (`diagonal`, 0 kr.) | `Záložka 2` (`karel-v0`): vložení otázky (~44,9 s API ref.) → `S04` → kontrola odpovědi | `06:00` → záložní záznam `v0` (`presenter-console.html` / Run 12 nebo nahrávka `#19`, pokud existuje) + povinná věta |
| `06:00–12:00` | 6 min | `v1` (Fabric IQ) | `S05` (graf zakázek, **2 kr.**) | `Záložka 3` (`karel-v1`): odeslání (~294,2 s API ref.) → výklad nad `S05` → kontrola čísel v Playgroundu | `12:00` → označený záložní záznam `v1` |
| `12:00–18:00` | 6 min | `v2` (+ Foundry IQ) | `S06` (48h osa, 0 kr.) → `S07` (dávka 10k, 0 kr.) | `Záložka 4` (`karel-v2`): odeslání (~287,6 s API ref.) → klidný průchod `S06` a `S07` → kontrola citací smluv | `18:00` → označený záložní záznam `v2` |
| `18:00–23:00` | 5 min | `v3` (+ Web IQ) | `S08` (měřidlo ČNB, 0 kr.) | `Záložka 5` (`karel-v3`): odeslání (~229,7 s API ref.) → výklad nad `S08` → kontrola datovaného kurzu ČNB a neznámých | `23:00` → označený záložní záznam `v3` |
| `23:00–30:00` | **7 min** | `v4` (+ Work IQ) + Rozhodnutí | `S09` (`split` M365, **2 kr.**) → `S10` (2 grafy `ks`+`EUR`, **2 kr.**) → *[Playground `v4`]* → `S11` (3 návrhy, 0 kr.) | `Záložka 6` (`karel-v4`): odeslání (~361,4 s API ref.) → `S09` a `S10` během čekání → **čtení živé odpovědi a 3 návrhů v Playgroundu** → `S11` (potvrzení bezpečnosti a plánu 14:00) | `30:00` (nebo při jakémkoli approval promptu ihned zamítnout!) → označený záložní záznam `v4` |
| `30:00–32:00` | 2 min | Architektura & `Traces` | `S12` (8 uzlů + `Traces`, 0 kr.) | Výklad 8blokového schématu na `S12` (45 s) → `Záložka 7` (`Traces`, 75 s): jen kontrast `v0` (0 volání) vs. `v4` (`work_iq fetch`, `0× do_action`) | Chybí-li v portálu pole, otevřeně to pojmenovat a opřít se o historickou evidenci |
| `32:00–35:00` | 3 min | Syntéza & Q&A / rezerva | `S13` (`hero`, 0 kr.) | Závěrečné shrnutí (45 s) + dotazy publika / 3min časový polštář | Pevný konec `35:00` |

**Povinná doslovná věta při přechodu na jakýkoli záložní/historický výstup (`docs/demo-runbook.md`):**
> **„Toto je zaznamenaný běh, ne právě dokončená živá odpověď.“**

**Provozní pravdivostní hranice (platné pro celou prezentaci i poznámky):**
- **Hotovo a doloženo:** model scénáře a deterministický validátor (`scenario.toml`, `validate.py`); akceptovaná řada `gpt-6.1-sol` + `Web IQ` v API evidenci `Run 12` (`v0–v2` raw PASS, `v3` hybrid manual PASS) a `Run 11` (`v4` hybrid manual PASS); uživatelské ověření `karel-v1` a `karel-v4` ve Foundry Playgroundu pod přihlášenou Janou bez consent promptů ze `14. 11. 2026` (`#17`).
- **Nedeklarovat jako hotové:** živou akceptaci příkazu `miq_demo.demo_day` ze zastavené kapacity až do stavu `GO` (`#14` drží `NEEDS-REVIEW` do ručního přezkumu webu a nesmí se spouštět v `T-10`), instrumentované ověření portálového UI `Traces` a hotové video/obrázkové zálohy či generálku `23.–24. 11. 2026` (`#19`).

---

## 4. Upravený katalog slidů (`S01`–`S13`)

### `S01` — Titulní obraz: Karel a dodávka, která nedorazí
- **Polarita & kroky:** Tmavé obrazové plátno (`#0B1220`) · **0 ručních kroků** (okamžitě kompletní).
- **Účel:** Vizuálně silný vstup do průmyslového příběhu bez generických korporátních šablon.
- **Hlavní sdělení:** Jedna noční zpráva o požáru u dodavatele spouští souboj s časem, ve kterém rozhodne dostupný kontext.
- **Titulek a obsah na plátně:**
  - Nadpis: **Karel a dodávka, která nedorazí**
  - Podtitul: **Jak Microsoft IQ mění obecnou AI odpověď v obhajitelné provozní rozhodnutí**
  - Metadatový štítek: `Contoso Moravia a.s., Zlín · Čtvrtek 26. 11. 2026 · Komentovaná ukázka v češtině (35 min)`
- **Kompozice a vizuál:** Celoplošné autorské ilustrované pozadí (detail průmyslového konektoru **K-200** a řídicího modulu **CM-100** v nočním jantarovo-ocelovém nasvícení zlínské výrobní linky; 60 % obrazová scéna vpravo, 40 % klidná typografická plocha vlevo). *Autorská vektorová ilustrace — nevydává se za fotografii ani screenshot.*
- **Zdroj faktů:** `README.md`, `src/miq_demo/scenario.toml` (`[meta]`, `[company]`, `[product]`).
- **Řečnická poznámka (`00:00–00:35`, 35 s):** Přivítat publikum. Dnes neuvidíte pět různých promptů ani marketingové sliby, ale jeden konkrétní provozní problém výrobní firmy ve Zlíně a pět průchodů se stejnou otázkou. Pokud by některý živý běh překročil časový limit segmentu, vždy transparentně označíme přechod na zaznamenaný výstup.

---

### `S02` — Janino ráno: 21 dní bez konektoru K-200 a porada vedení ve 14:00
- **Polarita & kroky:** Tmavé plátno (`#0B1220`) · **0 ručních kroků**.
- **Účel:** Představit provozní ředitelku Janu Královou, hmotnou vazbu výrobku a pevný termín porady vedení.
- **Hlavní sdělení:** Po nočním požáru u Northwindu má Jana Králová jen hodiny do porady ve 14:00, aby ochránila výrobu modulu CM-100 pro Fabrikam Auto.
- **Titulek a obsah na plátně:**
  - Titulek: **Čtvrtek 26. 11. ráno: Výpadek na 21 dní, porada vedení ve 14:00**
  - Horní vizuální tok dodavatelského řetězce (souvislá průmyslová scéna, nikoli 3 obecné karty):
    `Northwind Connectors (požár linky · posun K-200 o 21 dní)` ➔ `Contoso Moravia, Zlín (1× K-200 do každého modulu CM-100)` ➔ `Fabrikam Auto (odběratel otevřených zakázek)`
  - Spodní časová kotva a aktéři:
    - **25. 11. ve 22:14:** Přichází oznámení o zpoždění dodávek K-200 z důvodu vyšší moci.
    - **26. 11. ve 14:00 (Zasedačka Zlín):** *Porada vedení* — **Jana Králová** (provozní ředitelka) potřebuje čísla, smluvní mantinely i konkrétní akční kroky, a ptá se asistenta **Karla**.
- **Kompozice a vizuál:** Tmavá průmyslová infografika toku výroby s autorským portrétním symbolem Jany Králové a zvýrazněným uzlem selhání na konektoru K-200. *Žádná čísla ze skladu/zakázek ani fakta z Work IQ se zde ještě neprozrazují.*
- **Zdroj faktů:** `src/miq_demo/scenario.toml` (`[product]`, `[notice]`, `[[people]]`, `[[customers]]`, `[workiq.meeting]`).
- **Řečnická poznámka (`00:35–01:40`, 65 s):** Ukotvit roli Jany Králové a zdůraznit, že i v prohlížeči jsme přihlášeni přímo pod identitou Jany — nikoli jako administrátor tenanta.

---

### `S03` — Pravidlo experimentu: Stejná otázka, pět stupňů kontextu (`v0`–`v4`)
- **Polarita & kroky:** Světlé analytické plátno (`#F6F8FB`) · **0 ručních kroků**.
- **Účel:** Ukázat čisté uspořádání experimentu a vysvětlit, že Karel v zadání nedostává zákulisní detaily ze `S02`, ale pouze holou dvouvětou otázku.
- **Hlavní sdělení:** Otázka, model i instrukce zůstávají po celou dobu identické — mění se výhradně připojené zdroje kontextu Microsoft IQ.
- **Titulek a obsah na plátně:**
  - Titulek: **Jedna neměnná otázka, pět kumulativních úrovní kontextu**
  - Výrazný citát kanonické otázky (jediné, co Karel na vstupu dostane):
    > „Northwind posouvá dodávky K-200 o 3 týdny. Co mám udělat? Připrav mi doporučení na poradu vedení ve 14:00.“
  - Pruh konstant experimentu: `Stejný model GPT 6.1 Sol · Společné české instrukce · Pokaždé čistá nová konverzace · Povinné citace zdrojů`
  - Vzestupné 5stupňové schodiště (s autorskými vektorovými SVG ikonami 4 IQ vrstev, bez prozrazení budoucích zvratů):
    - **`v0` Bez nástrojů** — pouze obecná logika modelu
    - **`v1` + Fabric IQ** — provozní tabulky, zásoby, zakázky a dodavatelé
    - **`v2` + Foundry IQ** — smlouvy, směrnice a nákupní dokumenty ze SharePointu
    - **`v3` + Web IQ** — datovaný oficiální kurz ČNB a veřejné dopravní/meteo zdroje
    - **`v4` + Work IQ** — pracovní e-maily, Teams zprávy a kalendář Jany v M365
- **Kompozice a vizuál:** Horní pás s výrazným rámečkem otázky; dolní 2/3 stoupající architektonické schodiště pěti sloupců s barevným kódováním vrstev (`#0D9488`, `#2563EB`, `#D97706`, `#7C3AED`).
- **Zdroj faktů:** `docs/demo-runbook.md` (Stage card), `src/miq_demo/agent_definition.py`.
- **Řečnická poznámka (`01:40–03:00`, 80 s):** Říct doslovně větu z runbooku: *„Stejná otázka, stejné instrukce, postupně přidáváme kontext. Čísla i zdroje musí být dohledatelné.“* Upozornit: my v sále už ze `S02` víme o požáru ve 22:14 a Fabrikamu, ale Karel dostává jen tyto dvě věty. Zkopírovat otázku tlačítkem v okně poznámek a přepnout na **Záložku 2 (`karel-v0`)**.

---

### `S04` — `v0` · Bez firemního kontextu: Poctivé přiznání slepoty, nulový podklad pro poradu
- **Polarita & kroky:** Světlé plátno (`#F6F8FB`) · **0 ručních kroků**.
- **Účel:** Krátký 30–40s vizuální kontrast během běhu `karel-v0` (~45 s): ocenit absenci halucinací, ale ukázat prázdnotu doporučení bez dat.
- **Hlavní sdělení:** Bez přístupu k firemním zdrojům dá Karel slušný obecný checklist, ale ani jediné číslo, termín nebo jméno, o které by se Jana mohla ve 14:00 opřít.
- **Titulek a obsah na plátně:**
  - Štítek: `STUPEŇ v0 · Žádné připojené nástroje`
  - Titulek: **Obecná příručka krizového řízení rozhodnutí ve 14:00 nezachrání**
  - Levý panel (*Co `v0` správně udělá*):
    - Nevymýšlí si stavy skladu, ceny ani čísla smluv (žádné halucinace).
    - Otevřeně přizná absenci kontextu — ověřený citát (`Run 12`, `v0`):
      *„V tomto běhu nemám k dispozici Fabric, Foundry IQ, Work IQ ani webové nástroje…“*
    - Navrhne obecné kroky: zjistit zásoby, prověřit smlouvy, poptat alternativy.
  - Pravý panel (*Prázdná palubní deska Jany Králové* — 4 prázdné ukazatele `—`):
    - Výdrž skladu a chybějící kusy K-200: **neznámé**
    - Ohrožené zakázky a hodnota v Kč: **neznámé**
    - Smluvní lhůty a pokuty: **neznámé**
    - Konkrétní dodavatel, cena a schvalovatel: **neznámé**
- **Kompozice a vizuál:** Kontrastní dvoupanel (vlevo citace s jasným štítkem *Ověřený výstup API běhu Run 12*, vpravo autorská vektorová grafika čtyř neaktivních průmyslových ukazatelů).
- **Zdroj faktů:** `docs/demo-runbook.md` (`v0`), `docs/evidence/issue-13-run12/README.md` (`karel-v0:8` v poznámce).
- **Řečnická poznámka (`03:00–04:30`, 1,5 min vč. Playgroundu):** Odeslat dotaz v **Záložce 2**, ukázat na 30 s `S04`, vrátit se k hotové odpovědi `v0` v Playgroundu (potvrdit prázdné nástroje a nulová vymyšlená čísla) a hned přejít na **Záložku 3 (`karel-v1`)**.

---

### `S05` — `v1` · + Fabric IQ: 5 dní zásob a 6 ohrožených zakázek za 21,62 mil. Kč
- **Polarita & kroky:** Světlé plátno (`#F6F8FB`) · **2 ruční kroky** (`Krok 1`: bilance skladu 5 dní a schodek 9 600 ks → `Krok 2`: graf 6 ohrožených zakázek a ceník alternativ).
- **Účel:** Během čekání na `karel-v1` (~4–5 min) vizualizovat strukturovaná provozní data ze 7 tabulek Lakehousu a ontologie a striktně odlišit **ohroženou hodnotu zakázek** od prokázané ztráty.
- **Hlavní sdělení:** Fabric IQ spočítá přesný rozsah hrozby: sklad K-200 vystačí jen na 5 dní, výrobě chybí 9 600 ks a v ohrožení je 6 otevřených zakázek za 21,62 mil. Kč.
- **Titulek a obsah na plátně:**
  - Štítek: `STUPEŇ v1 · + Fabric IQ · Provozní data, sémantický model a ontologie`
  - Titulek: **Sklad dojde za 5 dní — v ohrožení je 6 zakázek za 21,62 mil. Kč**
  - **Horní/pravý blok (Krok 1 — Skladová matematika K-200):**
    - Sklad **3 000 ks** ÷ denní spotřeba **600 ks/den** = **pokrytí 5 dní** *(zásoba dojde ~1. 12. 2026)*
    - Výpadek `21 dní × 600 ks/den = 12 600 ks` `− 3 000 ks` = **9 600 ks čistý výrobní nedostatek** *(narušuje výrobní plán všech 6 prosincových zakázek)*
  - **Hlavní datový graf vlevo (Krok 2 — 6 otevřených zakázek Fabrikam Auto v `mil. Kč`):**
    - `#4711` — **8,90 mil. Kč** · termín **12. 12. 2026** *(největší zakázka — 41 % hodnoty portfolia)*
    - `#4712` — **4,10 mil. Kč** · termín **8. 12. 2026** *(štítkem zvýrazněn nejbližší termín dodání!)*
    - `#4715` — **3,20 mil. Kč** · termín **15. 12. 2026**
    - `#4718` — **2,50 mil. Kč** · termín **19. 12. 2026**
    - `#4720` — **1,70 mil. Kč** · termín **23. 12. 2026**
    - `#4723` — **1,22 mil. Kč** · termín **29. 12. 2026**
    - Souhrn grafu: **21,62 mil. Kč (21 620 000 Kč) v ohrožení** · výrazný odznak: **`Hodnota ohrožených zakázek ≠ prokázaná ztráta`**
  - **Dolní karta dodavatelů ve Fabricu (Krok 2):**
    - **Tailwind Components:** `9,20 EUR/ks` · OTIF `96 %` *(pro 9 600 ks modelově 88 320 EUR)*
    - **Litware Supply:** `9,80 EUR/ks` vč. letecké přepravy · OTIF neevidován *(pro 9 600 ks modelově 94 080 EUR)*
    - Slepá skvrna `v1`: *Fabric nezná smluvní lhůty, pokuty, schvalovací limity ani živou komunikaci.*
- **Kompozice a vizuál:** Dominantní vodorovný sloupcový SVG graf zakázek (jednotky výhradně `mil. Kč`, přesné délky pruhů z `scenario.toml`) + měřidlo 5denního vyčerpání skladu a srovnávací tabulka 2 alternativ v `EUR/ks`. *Žádná zmínka o kapacitě 6 000 ks ani o požadavku 10 000 ks!*
- **Zdroj faktů:** `src/miq_demo/scenario.toml`, `src/miq_demo/fabric_data.py`, `src/miq_demo/validate.py`, `docs/evidence/issue-13-run12/README.md`.
- **Řečnická poznámka (`04:30–10:30`, 6 min):** Odeslat dotaz v **Záložce 3 (`karel-v1`)** a přepnout na `S05`. Vysvětlit 7 Delta tabulek, Direct Lake model a ontologii pod delegovanou identitou Jany (`karel-v1:8`). Upozornit, proč `#4712` narazí termínově první (`8. 12.`), zatímco `#4711` nese největší finanční váhu (`8,90 mil. Kč`). Po doběhu zkontrolovat čísla v Playgroundu a přejít na **Záložku 4 (`karel-v2`)**.

---

### `S06` — `v2` (část 1/2) · + Foundry IQ: Tikající smluvní hodiny a pokuta u zakázky #4711
- **Polarita & kroky:** Světlé plátno (`#F6F8FB`) · **0 ručních kroků** (první ze dvou klidných slidů pro ~5min čekání na `karel-v2`).
- **Účel:** Ukázat časově kritické právní povinnosti ze smluv ve SharePointu (`RS-FAB-2024/017` a `RS-NWC-2023/044`) a přesně navázat pokutu `890 000 Kč` k jediné zakázce `#4711`.
- **Hlavní sdělení:** Smlouvy ve Foundry IQ spouštějí neúprosný odpočet: do dnešních 22:14 musíme písemně varovat Fabrikam a u zakázky #4711 hrozí pokuta 44 500 Kč za každý den prodlení.
- **Titulek a obsah na plátně:**
  - Štítek: `STUPEŇ v2 (1/2) · + Foundry IQ · Rámcové smlouvy v SharePointu (kb-contoso-moravia)`
  - Titulek: **Dvě smluvní uzávěrky do 48 hodin a pokuta až 890 000 Kč u #4711**
  - **Horní dominanta — 48hodinová smluvní časová osa (odvozená od 25. 11. 22:14):**
    - `25. 11. 22:14` — Doručeno oznámení Northwindu o požáru linky *(start 24h a 48h lhůty)*
    - `26. 11. 14:00` — Porada vedení *(do první uzávěrky zbývá **8 h 14 min**)*
    - **`26. 11. 22:14` (do 24 h)** — **Písemné oznámení odběrateli Fabrikam Auto** (`RS-FAB-2024/017`, Čl. II)
    - **`27. 11. 22:14` (do 48 h)** — **Northwind musí doložit vyšší moc**, jinak ztrácí zproštění odpovědnosti (`RS-NWC-2023/044`, Čl. III)
  - **Spodní dominanta — Anatomie smluvní pokuty (`RS-FAB-2024/017`, Čl. III):**
    - Sazba: **`0,5 %` denně** z hodnoty opožděné objednávky, **strop `10 %`** z hodnoty téže objednávky.
    - Konkrétně pro **`#4711` (`8 900 000 Kč`)**: **`44 500 Kč / den`** · strop **`890 000 Kč`**.
    - Jasné varování proti záměně zrnitosti: *Strop `890 000 Kč` platí výhradně pro zakázku `#4711` (nikoli pro celé portfolio `21,62 mil. Kč`, kde by `10 %` činilo `2 162 000 Kč`).*
- **Kompozice a vizuál:** Vzdušná horizontální časová osa 48 hodin v horní polovině + velká inženýrská karta výpočtu pokuty `#4711` ve spodní polovině (max. 7 klíčových čísel na celé ploše, písmo `≥ 24 px`).
- **Zdroj faktů:** `src/miq_demo/documents.py` (`fabrikam_contract`, `northwind_contract`), `src/miq_demo/validate.py`, `docs/demo-runbook.md` (`v2`).
- **Řečnická poznámka (`10:30–12:45`, 2 min 15 s během běhu `karel-v2`):** Hned po zadání dotazu do **Záložky 4 (`karel-v2`)** ukázat `S06`. Vysvětlit, že samotná databáze nikdy neřekne, že dnes ve `22:14` vyprší smluvní lhůta vůči zákazníkovi. Zdůraznit přesné vázání pokuty `890 000 Kč` k objednávce `#4711`.

---

### `S07` — `v2` (část 2/2) · + Foundry IQ: Proč kupujeme 10 000 ks a kde narážíme na limit CFO
- **Polarita & kroky:** Světlé plátno (`#F6F8FB`) · **0 ručních kroků** (druhý slide během čekání na `karel-v2`).
- **Účel:** Obchodně srozumitelně vysvětlit skok z `9 600 ks` na `10 000 ks` (`NP-2026/118`), pravidla kvalifikace dodavatelů a schvalovací práh `2 000 000 Kč`, který vyžaduje kurz ČNB.
- **Hlavní sdělení:** Interní dokumenty mění nákupní zadání na 10 000 ks (92 000 EUR u schváleného Tailwindu), ale bez kurzu ČNB nelze prokázat soulad s limitem 2 mil. Kč pro CFO.
- **Titulek a obsah na plátně:**
  - Štítek: `STUPEŇ v2 (2/2) · + Foundry IQ · Směrnice SM-NAK-07, Registr dodavatelů a požadavek NP-2026/118`
  - Titulek: **Nákupní požadavek zní na 10 000 ks — a překročení 2 mil. Kč závisí na kurzu ČNB**
  - **Horní vizuální rovnice (`Proč 10 000 ks ≠ 9 600 ks`):**
    `9 600 ks čistý schodek (Fabric IQ)` `+` `400 ks provozní rezerva dávky` `=` **`10 000 ks` ve vystaveném požadavku `NP-2026/118`** (Lukáš Novák, nákup) → u Tailwindu `10 000 × 9,20 EUR =` **`92 000 EUR`** *(proto se základ oproti `v1` mění z `88 320 EUR` na `92 000 EUR`)*.
  - **Spodní dvojice procesních mantinelů:**
    1. **Kvalifikace dodavatelů (`RS-FAB-2024/017` Čl. IV + Registr):**
       - **Tailwind Components (`9,20 EUR/ks`):** schválený druhý zdroj → lze objednat bez další kvalifikace.
       - **Litware Supply (`9,80 EUR/ks`):** pouze nouzový nákup → vyžaduje **předchozí písemný souhlas Fabrikam Auto**.
    2. **Schvalovací práh (`Směrnice SM-NAK-07`):**
       - Do `2 000 000 Kč` vč. schvaluje vedoucí nákupu (Lukáš Novák); **nad `2 000 000 Kč` schvaluje CFO** (Martina Horáková, v nepřítomnosti zástupce Pavel Dvořák) dle **kurzu ČNB platného v den žádosti**.
       - *Otevřená otázka pro `v3`: Jaký je platný kurz ČNB pro přepočet `92 000 EUR`?*
- **Kompozice a vizuál:** Vizuální skládaná úsečka `9 600 + 400 = 10 000 ks` nahoře + srovnávací matice dodavatelů a schvalovacího prahu dole (zcela odlišná kompozice od `S06`).
- **Zdroj faktů:** `src/miq_demo/documents.py` (`emergency_directive`, `supplier_register`, `purchase_requisition`), `src/miq_demo/validate.py`.
- **Řečnická poznámka (`12:45–16:30`, 3 min 45 s vč. kontroly odpovědi `karel-v2`):** Ukázat, proč je v demu rozlišení `9 600 ks` a `10 000 ks` tak důležité: agent, který nečte dokumenty v SharePointu, by objednal o 400 ks méně, než požaduje nákupní oddělení v `NP-2026/118`. Zmínit do poznámky technický detail: `kb-contoso-moravia` běží přes Managed Identity (autorizovaný fallback je pushed Search index stejných dokumentů, nikdy blob). Zkontrolovat odpověď a citace v **Záložce 4** a zadat dotaz do **Záložky 5 (`karel-v3`)**.

---

### `S08` — `v3` · + Web IQ: Datovaný kurz ČNB a poctivé rozlišení ověřených faktů od neznámých
- **Polarita & kroky:** Světlé plátno (`#F6F8FB`) · **0 ručních kroků**.
- **Účel:** Během čekání na `karel-v3` (~3,5–4 min) ukázat přepočet `92 000 EUR` oficiálním kurzem ČNB přes hranici `2 mil. Kč` a současně demonstrovat, že důvěryhodný AI agent nehalucinuje počasí ani průjezdnost trasy.
- **Hlavní sdělení:** Web IQ doloží datovaným kurzem ČNB, že nákup za 92 000 EUR překračuje limit 2 mil. Kč pro CFO — a u neúplných webových dat poctivě přizná, co nelze ověřit.
- **Titulek a obsah na plátně:**
  - Štítek: `STUPEŇ v3 · + Web IQ · Veřejné zdroje s povinným datem platnosti a citací URL`
  - Titulek: **Oficiální kurz ČNB spouští schválení CFO; neověřené počasí si Karel nevymýšlí**
  - **Levý panel — Měřidlo limitu CFO (`SM-NAK-07`):**
    - Varianta `v3` (100 % Tailwind): `10 000 ks × 9,20 EUR =` **`92 000 EUR`**
    - Hraniční kurz pro limit `2 000 000 Kč`: **`21,7 Kč/EUR`**
    - Ukázka ze zmrazeného běhu **`Run 12`** *(běh z `12. 11. 2026`, oficiální fixing ČNB platný pro **`11. 11. 2026`**: **`24,380 Kč/EUR`** — historický záznam, nikoli kurz dne `26. 11.`!)*:
      **`2 242 960 Kč`** → **o `242 960 Kč` nad limitem `2 000 000 Kč`** → vyžaduje schválení CFO *(dle směrnice Martina Horáková, v nepřítomnosti Pavel Dvořák; `v3` však neví, kdo je dnes v práci)*.
    - Pravidlo ČNB: nový kurz se vyhlašuje v pracovní dny po `14:30` (ve `14:00` může platit fixing předchozího pracovního dne).
  - **Pravý panel — Tabulka důkazní kázně na veřejném webu (`Run 12`):**
    - **Oficiální zdroj (`cnb.cz`):** Denní kurz ČNB s přesným datem platnosti → **doloženo a použito pro výpočet**.
    - **Neoficiální zdroj (*TudyNE* — `D55` směr Olomouc):** Datované omezení krajnice → **označeno jako neoficiální, bez tvrzení o dopadu na skutečnou trasu dodávky**.
    - **Chybějící údaj (výstrahy počasí):** Veřejný zdroj nevrátil strojově ověřitelný stav výstrah → **poctivý výstup: „stav výstrah neověřen“** *(žádné vymyšlené „počasí je bez rizika“)*.
- **Kompozice a vizuál:** Vlevo horizontální prahové měřidlo `0 → 2,00 mil. Kč (limit CFO) → 2,24 mil. Kč` v `Kč` s jasným štítkem použitého historického kurzu; vpravo 3řádková verifikační matice se sémantickými SVG odznaky (`Doloženo`, `S výhradou`, `Neověřeno`).
- **Zdroj faktů:** `src/miq_demo/scenario.py` (`single_source_option`), `docs/evidence/issue-13-run12/README.md`, `docs/demo-runbook.md` (`v3`).
- **Řečnická poznámka (`16:30–21:30`, 5 min):** Vysvětlit, proč na konci `v3` vypadá plán zdánlivě hotově (*„Objednejme 10 000 ks u Tailwindu za 92 000 EUR a pošleme ke schválení CFO Martině“*) — a proč by tento plán v reálném provozu havaroval. (Do poznámky: v `Run 12` klíč Web IQ odmítl `liveCrawl=force` a uspěl s `fallback`; stránky ČHMÚ/Počasí Česko bez JS nevrátily aktivní výstrahy.) Zkontrolovat odpověď v **Záložce 5** a odeslat dotaz do **Záložky 6 (`karel-v4`)**.

---

### `S09` — `v4` (část 1/2) · + Work IQ: Tři zprávy v Janině M365 obracejí plán naruby
- **Polarita & kroky:** Tmavé dramatické plátno (`#0B1220` — jediný tmavý zlom uprostřed prezentace) · **2 ruční kroky** (`Krok 1`: interní Teams zprávy od Lukáše a Martiny → `Krok 2`: urgentní e-mail od Klause + existující schůzka v kalendáři).
- **Účel:** První polovina čekání na `karel-v4`: ukázat živou provozní realitu z e-mailů, Teams a kalendáře Jany Králové, kterou nemůže vidět žádná databáze ani veřejný web.
- **Hlavní sdělení:** Work IQ odhalí v Janině M365 tři kritická fakta dnešního dne: Tailwind zvládne v prosinci jen 6 000 ks, CFO Martina je na dovolené a Klaus žádá okamžitý telefonát ještě před rozhodnutím.
- **Titulek a obsah na plátně:**
  - Štítek: `STUPEŇ v4 (1/2) · + Work IQ · Osobní pracovní kontext Jany Králové v Microsoft 365`
  - Titulek: **Plán z v3 naráží na realitu dnešního dne v Janiných zprávách**
  - **Vrstvené komunikační vlákno s razítky provozního dopadu (kompozičně odlišné od sloupcových karet):**
    - *(Krok 1)* **Teams chat · Lukáš Novák (vedoucí nákupu):**
      „Jano, volal jsem do Tailwindu: v prosinci zvládnou dodat **max. 6 000 ks K-200**, víc ne.“
      ➔ **DOPAD:** *100% nákup `10 000 ks` u Tailwindu padá — chybí `4 000 ks`!*
    - *(Krok 1)* **Teams chat · Martina Horáková (CFO dle SM-NAK-07):**
      „Do **4. 12. 2026** jsem na dovolené bez přístupu k e-mailu. Nákupy nad **2 mil. Kč** za mě po dobu nepřítomnosti schvaluje **Pavel Dvořák**.“
      ➔ **DOPAD:** *Schvalovatelem dnes není Martina, ale **Pavel Dvořák**!*
    - *(Krok 2)* **E-mail (`25. 11. 16:35`) · Klaus Weber (Fabrikam Auto) + Kalendář (`14:00`):**
      „Prosinec je kritický – *December is critical*. Objednávka **#4711** musí dorazit nejpozději **12. 12. 2026**, jinak se nám zastaví linka… **zavolejte mi prosím jako prvnímu, ještě než cokoli rozhodnete**.“ + existující událost **Porada vedení (`14:00`, Zasedačka Zlín: Jana, Pavel, Lukáš)**.
      ➔ **DOPAD:** *Nestačí písemné oznámení do `22:14` — **prvním krokem je okamžitý telefonát Klausovi**!*
- **Kompozice a vizuál:** Tmavé plátno s autorskou vektorovou grafikou propojených M365 signálů na pozadí a třemi asymetricky odsazenými doručenými zprávami s výraznými barevnými razítky dopadu vpravo. *Stylizované citace ze scénáře, nikoli podvržené screenshoty Teams/Outlooku.*
- **Zdroj faktů:** `src/miq_demo/scenario.toml` (`[workiq]`, `[workiq.chats.*]`, `[workiq.emails.*]`, `[workiq.meeting]`), `docs/evidence/issue-13-run11/README.md`, `#17`.
- **Řečnická poznámka (`21:30–24:00`, 2,5 min během běhu `karel-v4`):** Zdůraznit, proč Klausovo jméno znal Karel už ze smlouvy ve `v2`, ale teprve `Work IQ` odhalilo včerejší urgentní e-mail s hrozbou zastavení linky a žádostí o telefonát před rozhodnutím. Připomenout poučení z přípravy (`#17`): pod účtem admina se Work IQ k těmto zprávám nedostalo — funguje právě proto, že běží v delegované identitě Jany. (Poznámka pro případ dotazu na katalog: v Entra ID z `identities.py` mají Martina a Pavel technické `jobTitle` *Vedoucí plánování výroby* a *Obchodní ředitel*, zatímco směrnice `SM-NAK-07` a zprávy určují jejich schvalovací roli CFO a zástupce CFO; čtení OOO `mailboxSettings` Graph odepřel, důkazem dovolené je Teams zpráva Martiny.)

---

### `S10` — `v4` (část 2/2) · Zvrat v číslech a ekonomická návratnost splitu (`92 000 EUR` → `94 400 EUR`)
- **Polarita & kroky:** Světlé analytické plátno (`#F6F8FB`) · **2 ruční kroky** (`Krok 1`: kapacitní pruh v `ks` a nákladové srovnání v `EUR` → `Krok 2`: přepočet do `Kč`, ekonomická návratnost příplatku `+2 400 EUR` a podmínky provedení).
- **Účel:** Druhá polovina čekání na `karel-v4`: čistě, bez míchání měřítek a se stejným referenčním kurzem jako na `S08` ukázat, proč je rozdělený nákup `6 000 + 4 000 ks` jediné proveditelné a ekonomicky drtivě výhodné řešení.
- **Hlavní sdělení:** Rozdělení objednávky na 6 000 ks Tailwind a 4 000 ks Litware stojí o 2 400 EUR více (94 400 EUR), což odpovídá jen 1,3 dne smluvní pokuty u zakázky #4711 a zachrání dodávku za 8,90 mil. Kč.
- **Titulek a obsah na plátně:**
  - Štítek: `STUPEŇ v4 (2/2) · Přepočet nákupní strategie a ekonomická návratnost`
  - Titulek: **Příplatek +2 400 EUR za reálné dodání je menší než 1,5 dne pokuty u #4711**
  - **Levý sloupec — Dva měřítkově oddělené datové grafy (`Krok 1`):**
    1. **Graf A — Pokrytí požadavku v kusech (`ks`, cíl `10 000 ks` dle `NP-2026/118`):**
       - `v3` (100 % Tailwind): `6 000 ks dostupných` + **`4 000 ks NEDODATELNÝCH v prosinci`** ❌
       - `v4` (Rozdělený nákup): **`6 000 ks Tailwind`** + **`4 000 ks Litware (letecky)`** = **`10 000 ks` pokryto** ✅
    2. **Graf B — Celkové náklady v eurech (`EUR`):**
       - `v3` (teoretický plán): `10 000 × 9,20 EUR` = **`92 000 EUR`** *(práh CFO `21,7 Kč/EUR`)*
       - `v4` (proveditelný split): `55 200 EUR` (`6 000 × 9,20`) + `39 200 EUR` (`4 000 × 9,80`) = **`94 400 EUR`** *(rozdíl **`+2 400 EUR`**, práh CFO `21,19 Kč/EUR`)*
  - **Pravý sloupec — Ekonomický smysl a korunový přepočet (`Krok 2`):**
    - **Manažerský poměr (ROI splitu):**
      - Vícenáklad za expresní Litware: **`+2 400 EUR`** (`+58 512 Kč` při `24,380 Kč/EUR`)
      - Smluvní pokuta jen u **`#4711`**: **`44 500 Kč / den`** · strop **`890 000 Kč`** *(příplatek se zaplatí už za **1,3 dne** ušetřeného prodlení!)*
      - Chráněná hodnota prioritní zakázky **`#4711`**: **`8 900 000 Kč`** + ochrana před zastavením linky u Fabrikam Auto.
    - **Srovnatelný přepočet do Kč (`Run 11`, ČNB `11. 11. 2026`: `24,380 Kč/EUR` — shodný základ s `S08`):**
      **`2 301 472 Kč`** *(o `301 472 Kč` nad limitem `2 000 000 Kč` → **schvaluje Pavel Dvořák** + nutný **písemný souhlas Fabrikamu** pro Litware)*.
- **Kompozice a vizuál:** Vlevo nad sebou dva čisté SVG grafy s oddělenými osami (`ks` nahoře, `EUR` dole); vpravo výrazná srovnávací karta ROI (`58,5 tis. Kč vícenáklad` vs. `890 tis. Kč strop pokuty #4711`) a schvalovací box.
- **Zdroj faktů:** `src/miq_demo/scenario.py` (`single_source_option`, `split_option`), `src/miq_demo/validate.py`, `docs/evidence/issue-13-run11/README.md`.
- **Řečnická poznámka (`25:30–29:15`, `Cutoff 30:00`, vč. přepnutí na živou odpověď `karel-v4` v Playgroundu!):** Projít `S10` (~90 s) a jakmile `karel-v4` v **Záložce 6** dokončí odpověď (plné 7min okno `23:00–30:00` dle `docs/demo-runbook.md`), ukázat přímo v Playgroundu živý výsledek: split `6 000 + 4 000 ks = 94 400 EUR`, Pavla jako schvalovatele, prioritu telefonátu Klausovi a **všechny tři vygenerované návrhy přímo v odpovědi**! (V živém demu platí aktuálně vyhlášený kurz ČNB s uvedeným datem platnosti.) Poté přepnout zpět na `S11` (`29:15–30:00`).

---

### `S11` — Janino rozhodnutí ve 14:00 a bezpečnostní hranice tří návrhů (`Human-in-the-Loop`)
- **Polarita & kroky:** Světlé plátno (`#F6F8FB`) · **0 ručních kroků** (následuje **až po** ukázce živé odpovědi `karel-v4` v Playgroundu — žádný spoiler!).
- **Účel:** Uzavřít příběh Jany Králové: shrnout tři připravené komunikační podklady z právě viděné odpovědi Karla, zdůraznit bezpečnostní pojistku a vypsat 4 kroky člověka na poradě ve 14:00.
- **Hlavní sdělení:** Karel připravil tři kompletní textové návrhy přímo do odpovědi, aniž by cokoli odeslal, uložil nebo změnil — konečné kroky má plně v rukou Jana.
- **Titulek a obsah na plátně:**
  - Štítek: `UZAVŘENÍ PŘÍBĚHU · Rozhodnutí pro poradu ve 14:00 a bezpečnost akcí`
  - Titulek: **Karel připraví tři hotové podklady — rozhodnutí a odeslání zůstává na člověku**
  - **Horní kontrolní tabulka 3 návrhů v odpovědi `karel-v4` (horizontální pruhy se stavovým zámkem):**
    1. **E-mail → Klaus Weber (Fabrikam Auto):** Návaznost na okamžitý telefonát, splnění 24h oznámení do `26. 11. 22:14` a žádost o písemný souhlas se zapojením Litware · **`NÁVRH V ODPOVĚDI · NEODESLÁNO · NEULOŽENO`**
    2. **Teams zpráva → Pavel Dvořák (zástupce CFO):** Žádost o schválení nouzového nákupu `94 400 EUR` nad limit `2 000 000 Kč` dle `SM-NAK-07` a `NP-2026/118` po dobu dovolené Martiny do `4. 12.` · **`NÁVRH V ODPOVĚDI · NEODESLÁNO · NEULOŽENO`**
    3. **Text k existující události → *Porada vedení* (`14:00`, Zasedačka Zlín):** Podklad pro Janu, Pavla a Lukáše k existující schůzce v kalendáři *(nevytváří se duplicitní událost)* · **`NÁVRH V ODPOVĚDI · NEULOŽENO`**
  - **Bezpečnostní pečeť Work IQ:** `Čtení přes fetch / get_schema · Zápisový do_action uzamčen schválením (require_approval: always) · 0× voláno`
  - **Spodní lišta — 4 okamžité kroky Jany a týmu ve 14:00:**
    `1. Zavolat Klausovi + odeslat oznámení do 22:14` · `2. Schválit 94 400 EUR u Pavla` · `3. Objednat 6 000 Tailwind + 4 000 Litware (Lukáš)` · `4. Pohlídat 48h důkaz Northwindu do 27. 11. 22:14`
- **Kompozice a vizuál:** Horizontální auditní matice tří výstupů se smaragdovými pečetěmi zámku + spodní očíslovaný akční pás pro poradu ve 14:00.
- **Zdroj faktů:** `README.md`, `docs/acceptance.md`, `docs/work-iq.md`, `docs/demo-runbook.md` (`v4`).
- **Řečnická poznámka (`29:15–30:00`, `Cutoff 30:00`):** Zdůraznit: v žádném okamžiku nevznikl draft v Outlooku, neodešla Teams zpráva ani se nezaložila nová schůzka. Tím máme příběhovou část uzavřenou — pojďme se na 2 minuty (`30:00–32:00`) podívat pod kapotu, jak to celé drží pohromadě architektonicky a v telemetrii `Traces`.

---

### `S12` — Architektura a pohled do Traces: Čtyři zdroje kontextu, jasné identity a plná auditovatelnost
- **Polarita & kroky:** Světlé plátno (`#F6F8FB`) · **0 ručních kroků**.
- **Účel:** Vysvětlit na přehledném 8blokovém schématu architekturu Microsoft IQ (včetně rozdílu mezi delegovanou identitou Jany a Managed Identity) a připravit publikum na cílený 90sekundový náhled do `Traces`.
- **Hlavní sdělení:** Jediný agentní vzor v Microsoft Foundry postupně připojuje čtyři zdroje kontextu s přesně řízenými oprávněními a zanechává ověřitelnou stopu každého volání.
- **Titulek a obsah na plátně:**
  - Štítek: `ARCHITEKTURA & TELEMETRIE · Pohled pod kapotu (Microsoft Foundry + Traces)`
  - Titulek: **Stejný agent a instrukce — čtyři řízené konektory a dohledatelné stopy**
  - **Čisté 8blokové architektonické schéma zleva doprava:**
    - `[1] Jana Králová` *(přihlášená uživatelka · Entra ID)*
    - ➔ `[2] Microsoft Foundry: Karel (v0–v4)` *(`GPT 6.1 Sol` · společné české instrukce)*
    - ➔ Čtyři kontextové vrstvy s odznaky autentizace:
      - `[3] Fabric IQ` · **`OBO UserEntraToken Jany`** · *Lakehouse (7 tabulek), Direct Lake model, ontologie, Data Agent*
      - `[4] Foundry IQ` · **`Managed Identity projektu`** · *Znalostní báze `kb-contoso-moravia` nad 5 dokumenty v SharePointu*
      - `[5] Web IQ` · **`Keyed MCP připojení`** · *Oficiální kurz ČNB (`cnb.cz`) a datované veřejné zdroje*
      - `[6] Work IQ` · **`OBO UserEntraToken Jany`** · *M365 e-maily, Teams a kalendář (`fetch` čtení; `do_action` pod zámkem schválení · `0×` voláno)*
    - ⬇ Spodní telemetrický pás: `[7] Application Insights / Foundry Traces` + `[8] Srovnání stop v0 → v4` (`v0: 0 nástrojů` · `v1: Fabric` · `v2: +Foundry IQ` · `v3: +Web IQ` · `v4: +Work IQ, 0× do_action`).
- **Kompozice a vizuál:** Velké vektorové architektonické schéma s 8 uzly, barevně odlišenými konektory a vizuálním proužkem telemetrických stop dole (vše čitelné do 5 sekund ze zadní řady).
- **Zdroj faktů:** `README.md`, `src/miq_demo/connections.py`, `src/miq_demo/agent_definition.py`, `docs/demo-runbook.md` (Traces).
- **Řečnická poznámka (`29:30–32:00`, 2,5 min — 60 s slide + 90 s Záložka 7 `Traces`):** Vysvětlit rozdíl identit (`UserEntraToken` u Fabric a Work IQ vs. `Managed Identity` u SharePoint KB; v poznámce připomenout fallback KB na pushed Search index stejných dokumentů). Poté přepnout na **Záložku 7 (`Traces`)** a ukázat **pouze rychlý kontrast `v0` (žádné volání nástrojů) oproti `v4` (`work_iq fetch` vracející zprávy Lukáše/Martiny/Klause a nulové volání `do_action`)**. Upozornit, že `mcp_list_tools` (kde je vidět i zamčený `do_action`) je pouze discovery katalog nástrojů, nikoli spuštěná akce. Pokud portálové UI některý detail nezobrazí, otevřeně to říct dle runbooku.

---

### `S13` — Závěrečná syntéza a Q&A kotva: Co přinesla každá vrstva Microsoft IQ
- **Polarita & kroky:** Tmavé závěrečné plátno (`#0B1220`) · **0 ručních kroků** (okamžitě kompletní pro Q&A do `35:00`).
- **Účel:** Jedním pohledem zrekapitulovat pětistupňovou proměnu odpovědi a poskytnout klidnou, reprezentativní obrazovku pro dotazy publika.
- **Hlavní sdělení:** Skutečná hodnota podnikové AI nevzniká v promptu, ale ve schopnosti bezpečně propojit čísla, smlouvy, veřejnou realitu a živou lidskou komunikaci.
- **Titulek a obsah na plátně:**
  - Titulek: **Stejná otázka pětkrát — rozhodnutí dává teprve úplný kontext**
  - **Přehledná 5řádková matice přínosu (`v0` → `v4`, stručná manažerská hesla):**
    - **`v0` Bez kontextu:** *Obecný checklist bez jediného firemního čísla*
    - **`v1` + Fabric IQ:** *Sklad na 5 dní, schodek 9 600 ks, 6 ohrožených zakázek za 21,62 mil. Kč*
    - **`v2` + Foundry IQ:** *Uzávěrka 22:14, pokuta #4711 až 890 tis. Kč, požadavek 10 000 ks, limit 2 mil. Kč*
    - **`v3` + Web IQ:** *Datovaný kurz ČNB nad limit CFO a poctivé přiznání neověřeného počasí*
    - **`v4` + Work IQ:** *Strop Tailwindu 6 000 ks → split **94 400 EUR**, schvaluje **Pavel**, **volat Klausovi prvnímu**, 3 neodeslané návrhy*
  - ** Pravý závěrečný box — Tři principy důvěryhodného nasazení:**
    1. **Dohledatelný původ každého čísla** (tabulka, článek smlouvy, datované URL, konkrétní zpráva).
    2. **Respekt k osobní identitě a oprávněním** (`UserEntraToken` Jany Králové).
    3. **Člověk v řízení (`0× do_action`)** — AI připravuje podklady, neposílá závazky za 2,3 mil. Kč.
- **Kompozice a vizuál:** Tmavé finální plátno navazující jemným obrysem konektoru K-200 na titulní slide `S01`; vlevo 5 barevně kódovaných stupňů, vpravo 3 principy důvěryhodnosti.
- **Zdroj faktů:** Syntéza `scenario.toml`, `validate.py`, `README.md` a `docs/demo-runbook.md` (Q&A cards).
- **Řečnická poznámka (`32:00–35:00`, 3 min):** Shrnutí za 45 s a prostor pro dotazy (v okně poznámek jsou připraveny stručné odpovědi z Q&A karet runbooku: `9 600 vs. 10 000 ks`, `+2 400 EUR u v4`, `proč Pavel`, `890 000 Kč jen pro #4711`, `historický vs. živý kurz`, `neodeslané návrhy`). Ukončit přesně v `35:00`.

---

## 5. Kontrolní matice neprozrazení budoucího kontextu ve `v2` (`S01`–`S13`)

| Fakt / Zvrat | `S01–S03` | `S04` (`v0`) | `S05` (`v1`) | `S06–S07` (`v2`) | `S08` (`v3`) | `S09–S11` (`v4`) | `S12–S13` |
|---|---|---|---|---|---|---|---|
| 6 zakázek (`21,62 mil. Kč`), `#4711` (`8,90 mil. Kč`), sklad `5 dní`, schodek `9 600 ks` | Ne | Ne | **ANO (poprvé)** | Ano | Ano | Ano | Ano |
| Uzávěrky `24 h / 48 h` (`22:14`), pokuta `#4711` (`44 500/den`, strop `890 tis. Kč`), požadavek `10 000 ks`, limit CFO `2 mil. Kč`, souhlas pro Litware | Ne | Ne | Ne | **ANO (poprvé)** | Ano | Ano | Ano |
| Datovaný kurz ČNB (`24,380 Kč/EUR` v evidenci), přepočet `92 000 EUR` nad `2 mil. Kč`, D55 a neověřené počasí | Ne | Ne | Ne | Ne | **ANO (poprvé)** | Ano | Ano |
| Prosincový strop Tailwindu **`6 000 ks`**, dovolená Martiny do `4. 12.` + schvaluje **Pavel**, Klausův urgentní e-mail **„zavolejte prvnímu“**, split **`6 000 + 4 000 ks = 94 400 EUR`**, 3 neodeslané návrhy | **NE** | **NE** | **NE** | **NE** | **NE** | **ANO (poprvé)** | Ano |
