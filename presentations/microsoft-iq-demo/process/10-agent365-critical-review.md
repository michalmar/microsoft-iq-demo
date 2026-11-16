# Nezávislá kritická revize dílčího storyboardu Microsoft Agent 365 (`09-agent365-storyboard-v1.md`)

- **Revidovaný návrh:** `presentations/microsoft-iq-demo/process/09-agent365-storyboard-v1.md`
- **Porovnávané zdroje:**
  - Referenční snímek uživatele: dodaná obrazová příloha předlohy (*Agent 365 turns agent growth into an operating model*) a `Slides 54–63` v `Microsoft IQ - Customer Pitch Deck (L200).PPTX`
  - Generátor a styly: `presentations/microsoft-iq-demo/build_deck.py`, `assets/deck.css`, `assets/tokens.css`, `assets/deck.js`
  - Automatizované testy a validátor: `tests/test_presentation_deck.py`, `html-docs/assets/validate.js`
  - Harmonogram a dokumentace: `docs/demo-runbook.md`, `presentations/microsoft-iq-demo/ASSETS.md`, `presentations/microsoft-iq-demo/README.md`

---

## Souhrnné zhodnocení

Návrh `09-agent365-storyboard-v1.md` dobře ukotvuje závěrečný snímek `S16` do celkového oblouku prezentace (`S01`–`S02` Microsoft IQ → `S03`–`S15` případ Karel → `S16` Microsoft Agent 365), správně vypouští nesouvisející personu `Carlos` / `Caldova` i portrétní fotografii z předlohy, zachovává nedotčené živé bloky `04:00–32:00` v `docs/demo-runbook.md` a drží `0` krokovacích fragmentů (`.frag`) na závěrečném snímku.

Při kontrole proti referenčnímu snímku, tokenům `html-docs`, validátoru `validate.js` a testům `test_presentation_deck.py` však návrh obsahuje **3 závažné (blokující) nedostatky (`ACR-01`–`ACR-03`)**, **4 střední věcné, typografické a testovací problémy (`ACR-04`–`ACR-07`)** a **2 drobné integrační body (`ACR-08`–`ACR-09`)**:

| ID | Závažnost | Oblast | Podstata zjištění |
|---|---|---|---|
| `ACR-01` | **ZÁVAŽNÝ** (Blokující) | Věrnost předloze & poctivost hranice na plátně | Z projekčního textu `S16` vypadl podtitul předlohy (*od stavby prvního agenta k odpovědnému provozu flotily agentů*); bez něj na samotném snímku (i v PDF exportu) chybí rozlišení, že `Agent 365` je cílová řídicí rovina pro škálování, nikoli součást dnes běžícího dema `miq-demo` |
| `ACR-02` | **ZÁVAŽNÝ** (Blokující) | Kontrast v 8 paletách & `@media print` | `.agent365-medallion` (`var(--accent-soft)`) na kartě `var(--surface-2)` má kontrast jen **`1,04 : 1` až `1,11 : 1`** (v tmavém režimu je medailon dokonce tmavší než karta) a rámeček `--accent-border` klesá v `dark/red` na **`1,35 : 1`**; chybí `print-color-adjust: exact` |
| `ACR-03` | **ZÁVAŽNÝ** (Blokující) | Geometrie `1280 × 720`, `.agent365-trust-bar` & `validate.js` | `printChecks()` ve `validate.js` nevolá `fitSlide()` pro `S02`–`S16` (vyžaduje nativní výšku `≤ 604 px` při `--fit: 1`), zatímco `.agent365-trust-bar` bez explicitního `font-size` dědí `26 px` ze `.slide-body` a láme 83 znaků na 2 řádky; `<svg><title>` či duplicitní `id` v SVG shodí `validate.js` |
| `ACR-04` | **STŘEDNÍ** (Neblokující) | Konzistence odznaků `S02` vs. `S16` & kontrast | Znovupoužití `.iq-status-pill` (který na `S02` značí stav `GA` / `Preview`) pro anglické překlady `Observe / Govern / Secure` porušuje vizuální sémantiku, vychyluje středovou osu karet a v `dark/red` má kontrast jen **`3,95 : 1`** |
| `ACR-05` | **STŘEDNÍ** (Neblokující) | Čeština pilířů & přesnost ikony `Secure` | V kartě `Observe` vypadlo přivlastňovací *„jeho“* (`its owner` → `jeho vlastník`), obrat *„růst agentů“* je doslovný kalk, u `Secure` nesedí vid *„vyšetření“* místo *„vyšetřování hrozeb“* a ikona `Secure` v předloze je plochý šestiúhelník se šikmým dvojitým řezem `//`, nikoli svisle dělený štít |
| `ACR-06` | **STŘEDNÍ** (Neblokující) | Dramaturgie `S14 → S15 → S16` & stopáž `32:00–35:00` | Mluvený text u `S16` doslova předčítá všech 15 položek z karet a odsouvá poctivé vymezení `miq-demo` vs. `Agent 365` mimo hlavní řeč; chybí zkrácená varianta při skluzu `v4`/`Traces` a zpětné navázání poznámky u `S02` |
| `ACR-07` | **STŘEDNÍ** (Neblokující) | Regrese v `build_deck.py` & `test_presentation_deck.py` | Doslovné `"ve 14:00"` v navržené poznámce `S15` shodí test parametrizace `shifted_facts` (`15:30`); stávající `assertIn("Agent 365")` v testech projde falešně zeleně díky tabulce L200; v `build_deck.py` je 10+ pevných výskytů `S01–S15` / `15` |
| `ACR-08` | **DROBNÝ** (Doporučení) | `presenter-console.html` (16 tlačítek & `scopeDetails`) | Šířka levého sloupce `270 px` snese u `short_label` nejvýše `~12` znaků bez zalomení na 2 řádky; `scopeDetails.open` je vhodné vázat na `item.id === "S16"` místo pevného indexu |
| `ACR-09` | **DROBNÝ** (Doporučení) | `ASSETS.md` a `README.md` | Oddělit původ 3 autorských SVG ikon `S16` od diagramů generovaných ze `scenario.toml`, opravit popisek `S15` u `scene-s13-boardroom-ready.svg` a neuvádět lokální uživatelské cesty k přílohám ve verzované dokumentaci |

---

## ZÁVAŽNÉ NÁLEZY (`ZÁVAŽNÝ` — Blokující pro implementaci)

### `ACR-01` (`ZÁVAŽNÝ`) — Na samotném snímku `S16` vypadl transformační podtitul předlohy i viditelné odlišení pilotního dema Karel (`miq-demo`) od cílové platformní roviny `Agent 365`

- **Problém:**
  1. **Ztráta druhé klíčové myšlenky referenčního snímku:** V dodané referenční předloze tvoří hlavičku dvojice: hlavní titulek (*„Agent 365 turns agent growth into an operating model“*) a bezprostředně pod ním transformační podtitul (*„… moves … from ‘we built agents’ to ‘we can run an agent workforce responsibly.’“*). Storyboard tuto tezi správně pojmenovává v sekci 1 (a správně vypouští jména `Carlos` / `Caldova` i portrét), avšak v sekci 3 **podtitul `.slide-lead` zcela vypouští** a místo něj spojuje dvě věty do `<h2 class="slide-title">` (`IQ dodává kontext. Agent 365 mění růst agentů v provozní model.` — `63` znaků se zalomením posledních dvou slov `v provozní model.` na druhý řádek).
  2. **Riziko mylného dojmu publika přímo z plátna a z PDF exportu:** Protože `S16` následuje bezprostředně po `S13` (`require_approval: always`), `S14` (`OBO` + `Foundry Traces`) a `S15` (`Shrnutí případu Karel`), samotný text na plátně (`Microsoft Agent 365 · Platformní závěr a diskuse` + 3 karty + spodní pás) **nikde neříká, že Karel byl jeden pilotní agent řízený v Microsoft Foundry, zatímco Agent 365 je navazující cílová řídicí rovina pro škálování flotily agentů v podniku**. Posluchač, který si snímek vyfotí v sále během Q&A nebo otevře vytištěné 16stránkové PDF bez řečnických poznámek, snadno nabude dojmu, že `karel-v4` dnes v `miq-demo` běžel pod správou Agent 365.
- **Dopad:** Oslabení poctivé hranice mezi ověřeným demem a platformní vizí přímo na projekčním plátně + typograficky nevyvážené dvouřádkové `<h2>` s krátkým sirotčím koncem.
- **Doporučená náprava:** Obnovit dvouvrstvou hlavičku přesně podle předlohy i úvodního snímku `S01` (`presentations/microsoft-iq-demo/build_deck.py`, ř. 536–539):
  - `.slide-eyebrow`: `Microsoft Agent 365 · Cílová řídicí rovina · Diskuse` *(nebo `Microsoft Agent 365 · Škálování nad rámec pilota · Diskuse` — přímo na plátně ukotvuje, že jde o cílový model nad rámec dnešního dema)*
  - `<h2 class="slide-title">`: **1řádková teze** `Agent 365 mění rozmach agentů v provozní model` *(8 slov, 46 znaků — vejde se čistě na **jeden řádek** při `44 px`)*
  - `<p class="slide-lead" style="margin:6px 0 0;font-size:21px;color:var(--text-muted)">`: **1řádkové přemostění od Karla + IQ k flotile agentů** — např. `Od jednoho pilota k flotile agentů: IQ dodává kontext, Agent 365 řízení.` *(12 slov)*
  - **Kontrola rozpočtu slov a výšky:** S touto úpravou má `S16` celkem **`63 slov` (`≤ 65`)** a 1řádkové `<h2>` (`~50 px`) + 1řádkový `.slide-lead` (`~35 px`) je vertikálně dokonce o **`~15 px` nižší** než dvouřádkové `<h2>` (`~100 px`).

---

### `ACR-02` (`ZÁVAŽNÝ`) — Nedostatečný kontrast medailonů `.agent365-medallion` vůči kartám `var(--surface-2)` (`1,04 : 1` až `1,11 : 1`) ve všech 8 paletách a ztráta barev při tisku `@media print`

- **Problém:**
  1. Sekce 3 navrhuje karty s pozadím `var(--surface-2)` a uvnitř nich kruhový `.agent365-medallion` (`68 × 68 px`) s `background: var(--accent-soft); border: 1.5px solid var(--accent-border)`. V `presentations/microsoft-iq-demo/assets/tokens.css` (ř. 10–11) se však `--accent-soft` míchá vůči `--bg` (`9 %` akcentu + `91 %` `--bg`), **nikoli vůči `--surface-2`**.
  2. Přesný výpočet relativního jasu (WCAG) mezi `--accent-soft` a `--surface-2` ukazuje kolizi jasu napříč **všemi 8 kombinacemi palet**:
     - `light/blue`, `light/red`, `light/green`, `light/yellow`: kontrast výplně medailonu vůči kartě je pouze **`1,05 : 1` až `1,06 : 1`** (např. `rgb(239, 236, 228)` na `#f2f2f2` — na projektoru prakticky neviditelný kruh).
     - `dark/blue`, `dark/red`, `dark/green`, `dark/yellow`: kontrast výplně je **`1,04 : 1` až `1,11 : 1`**, přičemž `--accent-soft` (např. `rgb(15, 29, 36)` u `dark/blue`) je **tmavší** než povrch karty `#232323` (`rgb(35, 35, 35)`), takže místo svěžího světelného medailonu z předlohy vznikne utopený tmavý terč. Rámeček `--accent-border` vůči `--surface-2` navíc padá v `dark/red` na **`1,35 : 1`** a v `dark/blue` na **`1,52 : 1`** (hluboko pod hranicí `3 : 1` dle WCAG 1.4.11).
  3. U `.agent365-medallion` ani `.agent365-trust-bar` není v návrhu uvedeno `print-color-adjust: exact; -webkit-print-color-adjust: exact;` (srov. `.iq-icon-badge` v `build_deck.py`, ř. 409–410). Pokud by navíc autorská `<svg>` ikona kreslila vnitřní výřezy (horní lištu okna u `Observe`, zuby ozubeného kola u `Govern` či šikmý předěl u `Secure`) barvou `var(--bg)`, nebude výřez sedět s výplní medailonu.
- **Dopad:** Nevykreslené či utopené medailony ikon na sálovém projektoru v tmavém i světlém motivu a degradace PDF tisku.
- **Doporučená náprava:**
  1. Míchat pozadí `.agent365-medallion` vůči `--surface` se silnějším podílem akcentu — např. jemný přechod inspirovaný předlohou `background: radial-gradient(circle at 30% 25%, color-mix(in srgb, var(--accent) 26%, var(--surface)), color-mix(in srgb, var(--accent) 14%, var(--surface)));` a rámeček `border: 1.5px solid var(--accent);` (samotný `--accent` má vůči `--surface-2` kontrast **`4,4 : 1` až `8,7 : 1`** ve všech 8 paletách).
  2. Doplnit `print-color-adjust: exact; -webkit-print-color-adjust: exact;` na `.agent365-medallion` i `.agent365-trust-bar`.
  3. Ikony uvnitř `<svg aria-hidden="true">` kreslit čistou vektorovou geometrií s průhlednými průřezy (`fill-rule="evenodd"` nebo samostatné `<path>`/`<rect>` v barvě `var(--accent)` / `var(--text)`), nikdy nepoužívat `fill="var(--bg)"`.

---

### `ACR-03` (`ZÁVAŽNÝ`) — Riziko selhání `printChecks()` ve `validate.js` (`--fit: 1` na `604 px`), zalomení `.agent365-trust-bar` na 2 řádky a skryté pasti `<svg>` pro limit `≤ 65 slov`

- **Problém:**
  1. **`printChecks()` testuje `S16` výhradně s `--fit: 1`:** V `presentations/microsoft-iq-demo/assets/deck.js` (ř. 171, 329) se `fitSlide()` spouští pouze pro právě aktivní snímek. Funkce `printChecks()` ve `html-docs/assets/validate.js` (ř. 318–347) načte dokument na `S01` a rovnou přepne do `@media print` a volá `printOverflow(page, "slides")` bez návštěvy `S02`–`S16`. Pokud přirozená výška obsahu `S16` přesáhne vnitřní výšku plátna **`604 px`** (`720 − 54 − 62 px`) byť o `2 px`, interaktivní průchod si sice pomůže zmenšením `--fit`, ale **`printChecks()` okamžitě selže na `slides print surfaces fit: S16`**.
  2. **Přetečení `.agent365-trust-bar` na 2 řádky:** `.slide-body` v `assets/deck.css` (ř. 93) nastavuje výchozí `font-size: 26px`. Návrh u `.agent365-trust-bar` neuvádí `font-size`. Závěrečná věta (`Každý agent viditelný. Každý agent odpovědný. Každý agent připravený získat důvěru.`) má **83 znaků** — při zděděných `26 px` (i při `24 px`) přesáhne vnitřní šířku pilulky (`~1080 px`), zalomí osamocené slovo `důvěru.` na druhý řádek uvnitř `border-radius: 999px` a přidá `~36 px` vertikální výšky.
  3. **Počítání slov a unikátnost `id` u 3 inline `<svg>`:** Na rozdíl od `articleChecks` (ř. 198) validátor `validate.js` v režimu `deck` (ř. 246: `words(await current.textContent()) <= 65`) ani `SlideExtractor` v `tests/test_presentation_deck.py` (ř. 139) **neodstraňují `<title>` a `<desc>` z inline `<svg>`** (a osamocená tečka `·` v `.slide-eyebrow` oddělená mezerami se rovněž počítá jako `1` slovo). Přidání `<title>` do tří ikon by posunulo `S16` přes strop `65` slov; zopakování stejného `id="..."` (např. `<linearGradient id="...">` nebo `<clipPath id="...">`) ve třech SVG zase shodí `check("unique ids")` (`validate.js`, ř. 378).
- **Dopad:** Pád `validate.js` při kontrole PDF tisku, počtu slov nebo unikátních `id` a rozpad jednořádkového pásu důvěry na projektoru.
- **Doporučená náprava:**
  1. U `.agent365-trust-bar` explicitně předepsat `font-size: 20px; font-weight: 650; line-height: 1.35; padding: 14px 24px; margin-top: 18px;` (shodně s `.miq-arch-trust` na `S01` v `build_deck.py`, ř. 476 — `83` znaků zabere `~900 px` a zůstane bezpečně na **1 řádku**).
  2. Dodržet pevný vertikální rozpočet pod `560 px` (`≤ 604 px` při `--fit: 1`): `.slide-head` `margin-bottom: 20px` (`~168 px`), `.agent365-grid` (`gap: 20px`, karty `padding: 22px 20px`, medailon `64 × 64 px` s `margin-bottom: 14px`, popis `font-size: 19.5px; line-height: 1.38` na 2–3 řádky → výška karty `~255–268 px`) + `.agent365-trust-bar` (`~58 px` + `18 px` mezera) = celkem `~512 px` s `~90 px` rezervou.
  3. Ve třech `<svg aria-hidden="true">` zakázat jakékoliv elementy `<title>`, `<desc>` i atributy `id`.

---

## STŘEDNÍ NÁLEZY (`STŘEDNÍ` — Důležité pro kvalitu, čitelnost a testy)

### `ACR-04` (`STŘEDNÍ`) — Sémantická nekonzistence `.iq-status-pill` mezi `S02` a `S16`, vychýlení osy karet a nízký kontrast v `dark/red` (`3,95 : 1`)

- **Problém:**
  1. Na `S02` (`build_deck.py`, ř. 576–625) drží `<h3 class="iq-pillar-name">` oficiální anglický název (`Work IQ`, `Fabric IQ`, `Foundry IQ`, `Web IQ`) a `<span class="iq-status-pill">` nese výhradně **stav produktové dostupnosti** (`GA`, `GA základ · Ontologie Preview`, `Preview`, `Vybraní zákazníci`). Použití téhož `.iq-status-pill` na `S16` pro anglický název pilíře (`Observe`, `Govern`, `Secure`) vedle českého `<h3>` (`Dohled`, `Správa`, `Zabezpečení`) mění význam prvku v rámci téže prezentace.
  2. Vzniká zároveň rozpor s mluveným slovem i geometrií: v sekci 4 storyboardu řečník nahlas říká *„Stojí na třech pilířích: **Observe** (…), **Govern** (…) a **Secure** (…)“* (stejně jako v referenčním snímku a v L200 `Slide 56`), zatímco na plátně jsou tato klíčová slova upozaděna do `15px` štítku napravo od českého slova — což navíc u vertikálně vycentrované karty opticky vychyluje nadpis doleva pod středovým medailonem.
  3. Třída `.iq-status-pill` (`build_deck.py`, ř. 510: `color: var(--accent); background: var(--surface-3)`) má v kombinaci **`dark/red`** (`#f25022` na `#2c2c2c`) kontrast pouze **`3,95 : 1`** (pod limitem WCAG AA `4,5 : 1` pro `15px` písmo; `validate.js` kontroluje kontrast `--accent` jen ve světlém motivu na ř. 142, takže tuto vadu v tmavém motivu neodhalí).
- **Dopad:** Narušení vizuální gramatiky mezi úvodem (`S02`) a závěrem (`S16`), nesoulad mezi tím, co řečník vyslovuje a co dominuje kartě, a slabší čitelnost v červené/oranžové paletě.
- **Doporučená náprava:** Nepoužívat na `S16` třídu `.iq-status-pill`. Pod vycentrovaným medailonem vysázet symetrickou dvouřádkovou hlavičku pilíře přímo na pozadí karty `var(--surface-2)`:
  - Primární vycentrované `<h3>`: **`Observe`**, **`Govern`**, **`Secure`** (`25 px`, `font-weight: 720`, `color: var(--text)`) — přesně v souladu s předlohou, s `S02` (`Work IQ`…) i s řečnickou poznámkou.
  - Pod ním vycentrovaný český podtitulek `<span class="agent365-pillar-sub">` (**`Dohled`**, **`Správa`**, **`Zabezpečení`**; `14 px`, `text-transform: uppercase`, `letter-spacing: 0.1em`, `font-weight: 650`, `color: var(--text-muted)` s kontrastem **`7,66 : 1`** v Dark a **`6,56 : 1`** v Light napříč všemi paletami). Počet slov zůstává identický (`2` slova v záhlaví každé karty).

---

### `ACR-05` (`STŘEDNÍ`) — Věcné a stylistické zpřesnění českých textů pilířů na `S16` a přesná geometrie ikony `Secure`

- **Problém:**
  1. **Karta 1 (`Observe`) — ztráta vztahu vlastnictví (*its owner*):** Předloha říká *„See every agent, **its** owner, usage, behavior, and connections“*. Bezslovesný výčet v návrhu (`Každý agent, vlastník, využití, chování a propojení.`) klade v češtině slovo *vlastník* na stejnou úroveň jako *každý agent*, čímž se vytrácí klíčová pointa governance — že každý agent má přiřazeného **svého vlastníka**.
  2. **Titulek — kalk *„růst agentů“*:** Spojení *„růst agentů“* v češtině evokuje spíše zvětšování jednotlivých agentů než nárůst jejich počtu ve firmě (*agent growth* → *rozmach agentů* / *škálování agentů*).
  3. **Karta 3 (`Secure`) — vidová nejednotnost *„vyšetření“* vs. *„vyšetřování“*:** Dvojice podstatných jmen *ochrana* a *detekce* vyjadřuje trvalou provozní činnost, zatímco dokonavé *„vyšetření hrozeb“* působí jednorázově. Samotný storyboard v sekcích 1 a 4 správně používá nedokonavé **`vyšetřování hrozeb`** (stejný počet slov).
  4. **Ikona 3 (`Secure`) — tvar v předloze:** Storyboard popisuje ikonu `Secure` jako *„šestihranný bezpečnostní štít s centrálním dělením“*. V referenčním snímku (`clipboard.png` i L200 `Slide 56`) nejde o špičatý erbovní štít se svislou osou, nýbrž o **pravidelný šestiúhelník s vodorovnou horní a dolní hranou, protnutý šikmo zleva zdola doprava nahoru (`//`) dvojicí rovnoběžných mezer vytvářejících středový diagonální pruh**.
- **Dopad:** Drobný posun významu u pilíře `Observe`, méně přirozená čeština na závěrečném snímku a riziko, že implementátor nakreslí odlišný piktogram u `Secure`.
- **Doporučená náprava:**
  - Titulek: `Agent 365 mění rozmach agentů v provozní model` *(8 slov)*.
  - Karta 1 (`Observe` / `Dohled`): `Každý agent, jeho vlastník, využití, chování a propojení.` *(+1 slovo, 10 slov — při dodržení rozpočtu z `ACR-01` celkem stále `≤ 64` slov)*.
  - Karta 3 (`Secure` / `Zabezpečení`): `Ochrana identit a dat, detekce rizik, vyšetřování hrozeb.` *(0 slov navíc)*.
  - V popisu SVG ikony `Secure` výslovně uvést šestiúhelník s plochou základnou a šikmým dvojitým řezem `//`.

---

### `ACR-06` (`STŘEDNÍ`) — Hustota mluveného slova v okně `32:00–35:00`, chybějící kompresní pravidlo pro Q&A rezervu a návaznost na `S02`

- **Problém:**
  1. **Doslovné předčítání karet na úkor poctivého zasazení a Q&A rezervy:** V `docs/demo-runbook.md` (ř. 43) slouží blok `32:00–35:00` primárně jako **`Q&A / buffer (Protect the end time)`**, protože živý běh `karel-v4` (`Run 11`: `361,4 s` jen čekání na API) a ukázkou `Traces` (`30:00–32:00`) mohou reálně skončit v `32:30–33:00`. Navržený mluvený text `cue` u `S16` (`67` slov) přitom slovo od slova odříkává všech 15 bodů, které publikum už vidí na plátně, zatímco klíčové poctivé vymezení (*že v `miq-demo` dnes běží řízení přes Foundry OBO + `require_approval` + `Traces`, nikoli nasazený Agent 365*) nechává mimo hlavní mluvenou větu jen v `guardrail`. Přečtení obojího zabere s přechodem ze `S15` přes minutu a při mírném skluzu ukrojí prostor na dotazy.
  2. **Drobný nesoulad s poznámkou u `S02`:** Sekce 2 označuje `S01`–`S05` jako *(beze změny)*, ale stávající `cue` u `S02` v `build_deck.py` (ř. 1134–1135) říká *„zatímco L200 pokrývá i řídicí rovinu Microsoft Agent 365, v demu ukážeme řízení přes Entra OBO…“* — formulováno z doby, kdy prezentace žádný snímek o Agent 365 neměla.
- **Dopad:** Riziko přetažení stopáže `35:00` nebo mechanického čtení odrážek místo silného architektonického vyústění ze `S14` (`Traces`) a `S15` (`Karel`).
- **Doporučená náprava:**
  1. Zkrátit mluvené `cue` u `S16` na `~35 s` tak, aby **nepředčítalo podbody karet**, ale přímo navázalo na `S14`/`S15` a zabudovalo poctivou hranici přímo do mluvené pointy: *„U Karla jsme dohled v Traces, schvalování require_approval i delegovanou identitu OBO viděli na jednom pilotním agentovi v Microsoft Foundry. Jakmile ale firma provozuje desítky agentů napříč Copilot Studiem, Foundry, Fabricem a partnerskými SDK, projektová kontrola nestačí — cílovou řídicí rovinou Microsoftu je Agent 365 (Observe, Govern, Secure napojený na Entra, Purview, Defender a M365 Admin Center), který dnes v našem demo tenantu miq-demo nasazený není, ale uzavírá architekturu při přechodu do celopodnikového provozu.“*
  2. Do `presenter-guide.md` a `presenter-console.html` u `S15`–`S16` doplnit **nouzové kompresní pravidlo** (*pokud po `Traces` zbývají do `35:00` méně než 2 minuty: `S15` shrnout jednou větou za `15 s`, přepnout na `S16`, říct hlavní tezi za `20 s` a otevřít dotazy se svítícím `S16`*).
  3. V poznámce `cue` u `S02` (`build_deck.py`, ř. 1134) a v řádku `"Governance"` tabulky `_l200_vs_demo_rows` (ř. 1379) doplnit krátký odkaz na závěrečný `S16`.

---

### `ACR-07` (`STŘEDNÍ`) — Konkrétní integrační pasti v `build_deck.py` a falešně zelené aserce v `tests/test_presentation_deck.py`

- **Problém:**
  1. **Pád existujícího testu při doslovném převzetí `"ve 14:00"` v poznámce `S15`:** Sekce 4 storyboardu navrhuje text poznámky `S15`: *„…k obhajitelnému rozhodnutí **ve `14:00`** se třemi neodeslanými návrhy…“*. Test `test_built_package_is_offline_self_contained_with_presenter_artifacts` v `tests/test_presentation_deck.py` (ř. 234–241) posouvá `meeting_time="15:30"` a testuje `self.assertNotIn("ve 14:00", mod.render_presenter_guide(shifted_facts))` i `render_presenter_console(shifted_facts)`. Pokud v `_slide_presenter_notes` nebude použita interpolace `f"ve {facts.meeting_time}"`, unit test okamžitě spadne.
  2. **Falešně pozitivní test `assertIn("Agent 365", content)`:** Na řádku 224 `tests/test_presentation_deck.py` již dnes běží `self.assertIn("Agent 365", content)`, který prochází čistě díky tabulce `_l200_vs_demo_rows`. Bez cílených asercí přímo na `norm("S16")` a `notes_by_id["S16"]` by neúplná implementace `S16` prošla stávající kontrolou bez povšimnutí.
  3. **Pevně zadrátované řetězce `15` / `S01–S15` v `build_deck.py`:** Kromě samotného pole snímků a poznámek jsou pevné odkazy na `15` snímků v `render_presenter_guide` (ř. 1403, 1405, 1406, 1435, 1436, 1455) i v `render_presenter_console` (ř. 1471 `<title>`, ř. 1598 `<h1>`, ř. 1609 `aria-label="Snímky S01 až S15"`, ř. 1650 `<noscript>…S14, S15.</noscript>`).
- **Dopad:** Pád unit testu parametrizace času porady nebo zanechání zastaralých popisků `S01–S15` v HTML pultu a průvodci.
- **Doporučená náprava:**
  1. V poznámkách `S15` i `S16` důsledně interpolovat `{facts.meeting_time}` a `{facts.company_name}`, a `<noscript>` i rozsahy `S01–S16` v `build_deck.py` odvozovat dynamicky z `notes[0].id`..`notes[-1].id` a `len(notes)`.
  2. V `tests/test_presentation_deck.py` (TDD `Red → Green`) rozšířit `range(1, 16)` → `range(1, 17)` na ř. 158 i 218 a přidat explicitní aserce:
     - na `norm("S15")`: přítomnost `"Shrnutí případu Karel"` a nepřítomnost `"Závěr a diskuse"`;
     - na `norm("S16")`: přítomnost `"Agent 365"`, všech tří pilířů (`"Observe"`, `"Govern"`, `"Secure"`), závěrečné věty o důvěře a nepřítomnost `"Carlos"` / `"Caldova"`;
     - na `notes_by_id["S15"].window == "32:00–32:45"` a `notes_by_id["S16"].window == "32:45–35:00"` + ověření poctivé hranice (`"miq-demo"`) v `notes_by_id["S16"].guardrail`;
     - na výstupech `guide_md` a `console_html`: `assertNotIn("S01–S15", ...)` a `assertNotIn("15 snímků", ...)`.

---

## DROBNÉ NÁLEZY A DOPORUČENÍ (`DROBNÝ`)

### `ACR-08` (`DROBNÝ`) — Výška levého panelu v `presenter-console.html` při 16 tlačítcích a podmínka `scopeDetails.open`

- **Problém:** Levá navigace `#slide-nav` v `presenter-console.html` (`build_deck.py`, ř. 1518, 1532–1545, 1678) má pevnou šířku `270 px` (`~248 px` vnitřní šířky pro `13px` tučné písmo, tj. max. **`~32–33` znaků na řádek**). Formát `S16 · <short_label> (32:45–35:00)` spotřebuje `20` znaků jen na ID a časové okno. Delší `short_label` (např. `"Agent 365 / Q&A"` = `35` znaků celkem nebo `"Shrnutí případu"`) zalomí tlačítko na 2 řádky (`57 px` místo `37,5 px`) a na menším notebooku prezentujícího (`1440 × 900` minus lišty prohlížeče) odsune `S16` pod spodní okraj okna.
- **Doporučená náprava:** Držet `short_label` u `S15` i `S16` do **12 znaků** (např. `S15`: `"Shrnutí Karel"` → `"Karel závěr"`, `S16`: `"Agent 365"`), případně zjemnit rozestup `.slide-list` z `gap: 6px` na `gap: 5px` a `.slide-btn` na `padding: 7px 10px`. Rozbalení srovnávací tabulky v `render()` psát přes `scopeDetails.open = idx <= 1 || item.id === "S16";` (nikoli magickou konstantou `idx === 15`).

---

### `ACR-09` (`DROBNÝ`) — Čistota evidence v `ASSETS.md` a aktualizace součtů v `README.md`

- **Problém:**
  1. V `presentations/microsoft-iq-demo/ASSETS.md` je v tabulce scén (ř. 34) `assets/scene-s13-boardroom-ready.svg` označena jako `S15 (Závěr)` a sekce 3 (ř. 40) souhrnně tvrdí, že inline `<svg>` prvky jsou generovány přímo z `src/miq_demo/scenario.toml` — což pro 3 koncepční ikony Agent 365 na `S16` neplatí.
  2. Sekce 4 storyboardu zmiňuje evidenci *„původu referenčního snímku“* v `ASSETS.md`. Do verzovaného `ASSETS.md` ani `README.md` by se neměla dostat lokální uživatelská cesta k příloze v systému souborů ani jména z nezařazeného snímku (`Carlos` / `Caldova`).
- **Doporučená náprava:**
  1. V `ASSETS.md` přeznačit `scene-s13-boardroom-ready.svg` na `S15 (Shrnutí případu Karel)`, 3 autorské inline `<svg>` ikony na `S16` (`Observe`, `Govern`, `Secure`) uvést jako originální vektorovou kresbu repozitáře pod licencí MIT věcně ukotvenou v `Microsoft IQ - Customer Pitch Deck (L200).PPTX` (`Slides 56–60`, Microsoft Agent 365) + uživatelské kompoziční předloze (bez lokálních cest v systému souborů).
  2. V `presentations/microsoft-iq-demo/README.md` zaktualizovat všech 7 výskytů počtu snímků/stran na **16 snímků (`S01`–`S16`)** (`2` úvodní snímky Microsoft IQ + `13` snímků případu Karel + `1` platformní závěr Microsoft Agent 365) a **16 stran `16:9`** při tisku do PDF.