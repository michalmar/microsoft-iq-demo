# Nezávislá kritická revize storyboardu úvodu Microsoft IQ (`06-intro-critical-review.md`)

- **Revidovaný artefakt:** `/Users/mimarusa/Documents/PRJ/_COPILOT_/copilot-worktrees/microsoft-iq-demo/michalmar-ideal-tribble/presentations/microsoft-iq-demo/process/05-intro-storyboard-v1.md`
- **Primární referenční zdroje:**
  - `/Users/mimarusa/Downloads/Microsoft IQ - Customer Pitch Deck (L200).PPTX` (všech 64 snímků, XML geometrie tvarů a extrahovaná média v `/tmp/miq-pptx-inspect/`)
  - `/Users/mimarusa/Documents/PRJ/_COPILOT_/copilot-worktrees/microsoft-iq-demo/michalmar-ideal-tribble/presentations/microsoft-iq-demo/build_deck.py`
  - `/Users/mimarusa/Documents/PRJ/_COPILOT_/copilot-worktrees/microsoft-iq-demo/michalmar-ideal-tribble/docs/demo-runbook.md`
  - `/Users/mimarusa/Documents/PRJ/_COPILOT_/copilot-worktrees/microsoft-iq-demo/michalmar-ideal-tribble/src/miq_demo/connections.py`
  - `/Users/mimarusa/Documents/PRJ/_COPILOT_/copilot-worktrees/microsoft-iq-demo/michalmar-ideal-tribble/presentations/microsoft-iq-demo/process/03-storyboard-v2-and-dispositions.md`
  - `/Users/mimarusa/Documents/PRJ/_COPILOT_/copilot-worktrees/microsoft-iq-demo/michalmar-ideal-tribble/presentations/microsoft-iq-demo/ASSETS.md` a `LICENSE`
  - `/Users/mimarusa/Documents/PRJ/_COPILOT_/copilot-worktrees/microsoft-iq-demo/michalmar-ideal-tribble/tests/test_presentation_deck.py` a `/Users/mimarusa/.copilot/skills/html-docs/assets/validate.js`
- **Režim revize:** Nezávislý kritický oponent (100 % pouze ke čtení)

---

## Celkové shrnutí

Návrh `05-intro-storyboard-v1.md` správně identifikuje hlavní myšlenku L200 pitch decku (*agent potřebuje kontext a důvěru, nikoli jen větší model*) a poctivě dohledává původ čtyř ikon pilířů v XML archivu PPTX (včetně skutečnosti, že `Web IQ` na `Slide 12` není rastrový ani samostatný `.svg` soubor, nýbrž vektorová `<a:custGeom>` cesta `Graphic 7`).

**V navržené podobě však storyboard nemůže postoupit do implementace — obsahuje 5 závažných (blokujících) vad (`ICR-01` až `ICR-05`), 4 střední technické a kompoziční problémy (`ICR-06` až `ICR-09`) a 2 drobné nedodělky (`ICR-10`, `ICR-11`):**

1. **Tvrdý pád testů a přetečení plátna (`ICR-01`):** Navržené snímky `S02` (**79 slov**) a `S03` (**109 slov**) výrazně překračují tvrdý limit `≤ 65 slov` vymáhaný jak `tests/test_presentation_deck.py`, tak `html-docs/assets/validate.js` (autor v návrhu podhodnotil počty slov, protože nezapočítal eyebrow, nadpisy, záhlaví tabulky a popisky v SVG).
2. **Trojitá repetice a zmatečné přehození pořadí pilířů (`ICR-02`):** Během prvních ~4,5 minuty posluchač čte tutéž čtveřici IQ třikrát (`S02`, `S03`, `S06`), přičemž mezi `S03` (`Work → Fabric → Foundry → Web`) a `S06` (`Fabric → Foundry → Web → Work`) se pořadí bez vysvětlení otočí.
3. **Věcné zkreslení L200 vs. reality dema (`ICR-03`):** `S03` nesprávně lepí plošný štítek `Preview` na celé `Fabric IQ` včetně GA základů `OneLake` a sémantických modelů, zatímco u `Foundry IQ` návrh na `S02` slibuje hledání *„s oprávněními“* a na `S03` zamlčuje klíčový architektonický fakt našeho dema — že `kb-contoso-moravia` běží pod sdílenou `ProjectManagedIdentity`, nikoli pod OBO identitou uživatelky Jany. Chybí také zasazení `Microsoft Agent 365` (`Slide 56–60, 63`) a přesné vymezení brány `require_approval` u `Work IQ`.
4. **Rozbití 35minutového runbooku a selhání testu `Cutoff 30:00` (`ICR-04`):** Posun všech živých oken o `+1:00` (`Cutoff 31:00`) vytváří přímý rozpor s kanonickým `docs/demo-runbook.md` a shodí test v `tests/test_presentation_deck.py` (ř. 222).
5. **Licenční kolize MIT vs. ochranné známky Microsoftu (`ICR-05`):** Vložení originálních ikon Microsoftu z interního/zákaznického L200 PPTX (`Slide 1: THIS SLIDE IS FOR INTERNAL USE ONLY`) do `karel-microsoft-iq-prezentace.html` bez úpravy komentářové MIT hlavičky (`_mit_html_banner()`) by zdánlivě sublicencovalo loga Microsoftu pod MIT licencí třetí osoby.

---

## ZÁVAŽNÉ NÁLEZY (`ZÁVAŽNÝ` — Blokující pro implementaci)

### `ICR-01` (`ZÁVAŽNÝ`) — Překročení limitu `≤ 65 slov` na `S02` (`79 slov`) a `S03` (`109 slov`) shodí `pytest` i `validate.js` a způsobí přetečení plátna `1280 × 720`

- **Problém:** `05-intro-storyboard-v1.md` deklaruje odhady `S01 ≤ 56 slov`, `S02 ≤ 58 slov` a `S03 ≤ 62 slov`. Ve skutečnosti jak `SlideExtractor` v `/Users/mimarusa/Documents/PRJ/_COPILOT_/copilot-worktrees/microsoft-iq-demo/michalmar-ideal-tribble/tests/test_presentation_deck.py` (ř. 145–150), tak `/Users/mimarusa/.copilot/skills/html-docs/assets/validate.js` (ř. 246: `words(await current.textContent()) <= 65`) počítají **veškerý text uvnitř `<section class="slide">`** — tedy včetně `.slide-eyebrow`, `<h1>`/`<h2>`, všech `<svg><text>` uzlů, záhlaví tabulky, odznaků dostupnosti i spodních lišt. Přesný přepočet navržených textů dává:
  - **`S01`:** **61 slov** (téměř nulová rezerva; jakékoliv doplnění štítků do SVG překročí 65 slov, a navíc vrstvení `.slide-eyebrow` + hero `<h1>` + třípatrové SVG + spodní lišta na vnitřní výšce plátna `604 px` ohrožuje čitelnostní limit `--fit >= 0.85` a neklipování `scrollHeight <= clientHeight + 1` ve `validate.js` ř. 238 a 242).
  - **`S02`:** **79 slov** (+22 % nad povolený strop `65 slov`).
  - **`S03`:** **109 slov** (+68 % nad povolený strop `65 slov`).
  - **Skrytá past i pro navazující snímky:** Stávající snímek schodiště (`S03`, v návrhu `S06`) má dnes **57 slov** a architektonický snímek (`S12`, v návrhu `S15`) má **60 slov**. Pokud by do nich implementátor vložil 4× resp. 3× inline `<svg>` obsahující `<title>Work IQ</title>` apod., ani `SlideExtractor`, ani `validate.js` v režimu `deck` (`current.textContent()`) uzly `<title>`/`<desc>` neodstraňují — počet slov na architektonickém snímku stoupne na **66+ slov** a shodí testy!
- **Dopad:** Okamžité selhání `test_slides_preserve_progressive_disclosure_and_word_budget`, selhání `validate.js` a vizuální zhuštění písma pod projekční čitelnost.
- **Doporučená náprava:**
  1. Zredukovat úvod ze 3 přehlcených snímků na **2 čisté snímky (`S01`–`S02`)**, každý s reálným počtem `≤ 52 slov` měřeným přes `SlideExtractor` (včetně eyebrow, nadpisu a veškerého textu v SVG/kartách).
  2. Detailní srovnávací matici L200 vs. Karel přesunout z projekčního plátna do `presenter-guide.md` a `presenter-console.html` (projekční plátno má nést jednu hlavní myšlenku na snímek, nikoli 12buněčnou referenční tabulku).
  3. Do inline `<svg>` na snímcích nikdy nevkládat `<title>` ani `<desc>` vedle již vypsaného textu (viz řešení přes `<img>` v `ICR-06`).

---

### `ICR-02` (`ZÁVAŽNÝ`) — Trojitá repetice čtyř pilířů během prvních 4,5 minuty a nezdůvodněný obrat jejich pořadí mezi úvodem a schodištěm dema

- **Problém:** Posluchač v navrženém sledu čte kompletní výčet čtyř pilířů **třikrát v rozmezí necelých pěti minut**:
  1. `S02` (`01:00–02:00`): 4 karty v pořadí **`Work IQ → Fabric IQ → Foundry IQ → Web IQ`**.
  2. `S03` (`02:00–03:00`): 4 řádky tabulky znovu v pořadí **`Work IQ → Fabric IQ → Foundry IQ → Web IQ`**.
  3. `S06` (`04:20–05:00`, dříve `S03`): schodiště `karel-v0` až `karel-v4`, kde se tytéž 4 pilíře vypíší potřetí, ale náhle v úplně jiném pořadí **`Fabric IQ (v1) → Foundry IQ (v2) → Web IQ (v3) → Work IQ (v4)`**!
  V `ppt/slides/slide12.xml` jsou skupiny skutečně rozloženy zleva doprava `Work IQ (x=689935) → Fabric IQ (x=3585793) → Foundry IQ (x=6206935) → Web IQ (x=9012503)` (a v tomto pořadí jdou i kapitoly L200 `Slide 15 → 26 → 40 → 51`, zatímco rozcestníky `Slide 14, 25, 39, 50` používají mřížku 2×2 `Foundry | Fabric / Work | Web`). V příběhu Karel je však `Work IQ` záměrně ponecháno až na vrchol `v4`, protože právě živá lidská komunikace v M365 zvrátí zdánlivě hotový datově-smluvně-webový plán z `v3`. Bez vysvětlení působí skok mezi pořadím na `S02`/`S03` a `S06` jako nekonzistence autora.
- **Dopad:** Únava publika před prvním živým dotazem a kognitivní zmatek, proč se první pilíř z úvodu stává v demu až posledním krokem.
- **Doporučená náprava:**
  1. **Vypustit samostatný maticový snímek `S03`** a nechat pilíře zaznít pouze **dvakrát, pokaždé s odlišnou funkcí**:
     - Poprvé na **`S02` (*Čtyři pilíře Microsoft IQ*)** v 2×2 mřížce s autentickými ikonami v kanonickém pořadí L200 `Slide 12` (`Work IQ`, `Fabric IQ`, `Foundry IQ`, `Web IQ`) — čisté vysvětlení *„co který pilíř znamená obecně“* + decentní štítek dostupnosti dle L200 (`GA` / `Ontologie Preview` / `Preview` / `Vybraní zákazníci`).
     - Podruhé na **`S05` (dříve `S03`, *Pět verzí agenta Karla*)**, kde se tytéž 4 ikony objeví přímo na stupních `karel-v1` až `karel-v4` jako přechod do našeho experimentu.
  2. Do řečnických poznámek k `S05` (v `presenter-guide.md` a `presenter-console.html`) přidat explicitní dramaturgickou větu: *„V oficiálním přehledu Microsoft začíná u lidí — Work IQ. V naší živé zkoušce ale schválně začneme tvrdými čísly ve Fabric IQ, smlouvami ve Foundry IQ a webem ve Web IQ, abyste viděli, jak racionálně a přitom nebezpečně špatně agent rozhodne, dokud mu v posledním kroku v4 nepřipojíme živou lidskou realitu z Work IQ.“* Tím se změna pořadí promění z chyby v silnou pointu.

---

### `ICR-03` (`ZÁVAŽNÝ`) — Věcné zkreslení dostupnosti v L200 PPTX a zamlčený architektonický rozdíl oprávnění u `Foundry IQ` a `Work IQ` v našem demu

- **Problém:** Detailní porovnání `05-intro-storyboard-v1.md` s `/Users/mimarusa/Downloads/Microsoft IQ - Customer Pitch Deck (L200).PPTX`, `/Users/mimarusa/Documents/PRJ/_COPILOT_/copilot-worktrees/microsoft-iq-demo/michalmar-ideal-tribble/src/miq_demo/connections.py` a `/Users/mimarusa/Documents/PRJ/_COPILOT_/copilot-worktrees/microsoft-iq-demo/michalmar-ideal-tribble/docs/demo-runbook.md` odhalilo pět věcných nepřesností:
  1. **`Foundry IQ` — oprávnění uživatele v L200 vs. `ProjectManagedIdentity` v demu Karel:** Na `S02` návrh píše *„Řízené znalostní báze nad smlouvami, směrnicemi a interními dokumenty s oprávněními“* (což odpovídá L200 `Slide 40, 43, 45`: *Respect user access permissions — Users only see what they are allowed to*). Na `S03` však ve sloupci *V živém demu Karel dnes* stojí pouze `kb-contoso-moravia v Azure AI Search (5 českých dokumentů)` a **zcela chybí přiznání**, že v našem demu (`src/miq_demo/connections.py` ř. 60–68, stejně jako stávající architektura na `S12`) je `Foundry IQ` připojeno přes **`ProjectManagedIdentity` (`isSharedToAll: True`)**, nikoli přes osobní OBO token uživatelky Jany (`UserEntraToken`, který v demu používají jen `Fabric IQ` a `Work IQ`)! Zároveň `README.md` (ř. 42) dokumentuje i autorizovaný fallback (přímo nahraný Search index téže pětice dokumentů). Slibovat na `S02` „s oprávněními“ bez vyjasnění sdílené identity projektu v našem demu porušuje požadavek poctivého odlišení L200 od dema.
  2. **`Fabric IQ` — nepravdivý plošný štítek `Preview` nad `OneLake` (`S03`):** `S03` píše `Fabric IQ | Preview: OneLake, ontologie, provozní akce`. V L200 PPTX (`Slides 26–34`) však `Slide 26` žádný plošný štítek `Preview` nenese; **`OneLake` (`Slide 28`)** i **`Semantic Models` (`Slide 29`: 35M+ uživatelů, 20M+ modelů)** jsou plně produkční (GA) pilíře Microsoft Fabric. Označení `Public preview` v L200 platí specificky pro **`Ontology` / `Ontologies in Fabric IQ` (`Slides 30 & 34`)**. A na straně našeho dema (`README.md` ř. 40) je v preview konkrétně **Fabric Data Agent (`Preview-runtime`)**, zatímco 7 Delta tabulek v Lakehouse a Direct Lake sémantický model jsou GA položky čtené pod OBO identitou Jany (bez jakýchkoli provozních zápisových akcí).
  3. **`Work IQ` — návrat zjednodušení „čtení M365 (0× zápis)“ (`S03` vs. `CR-06`):** Formulace `čtení M365 přes MCP pod identitou uživatelky (0× zápis)` sugeruje, že konektor v demu je pouze pro čtení. Ve skutečnosti `src/miq_demo/connections.py` (ř. 25: `WORKIQ_TOOLS = ("do_action", "get_schema", "fetch")`) nástroj `do_action` vystavuje, ale uzamyká jej schvalovací bránou **`require_approval = "always"`** (proto je počet neodsouhlasených zápisů `0×`). Navíc `docs/demo-runbook.md` (ř. 168) uvádí reálné omezení, že Work IQ v tenantu nepřečetlo `automaticRepliesSetting` (OOO), takže čerpá z e-mailu, Teams a kalendáře. V L200 má `Work IQ` na `Slide 15` štítek `Generally available` a `Slide 23` zmiňuje tři GA protokoly (`A2A, MCP, REST`), zatímco `Slides 18–19` člení Work IQ APIs na `Chat, Context, Tools, Workspaces`.
  4. **`S01` vs. `Slide 11` a `Slides 54–63` (vynechané *akce*, smíchání kurátorovaných znalostí s webem a absence *Microsoft Agent 365*):** `Slide 11` (*Your people. Your agents. Your IQ.*) definuje 3 domény vnitrofiremního IQ jako `1. Teams, roles, and workflows`, `2. State and actions of the business` (v překladu *„Stav a chod byznysu“* na `S01` vypadlo podstatné slovo **akce**) a `3. Curated knowledge` (`S01` do něj míchá veřejný web formulací *„Ověřené znalosti a web“*, přestože web není kurátorovaná interní znalost a L200 jej uvádí až na `Slide 12` jako vnější 4. pilíř). Spodní lišta `S01` navíc redukuje `Slide 54` (*Trust is the foundation*: oprávnění/politiky, plná dohledatelnost rozhodnutí a centrální governance) na *„Respektuje oprávnění Entra a Purview“* a nikde v poznámkách lektora nezmiňuje **Microsoft Agent 365** (`Slides 56–60, 63`: *Observe / Govern / Secure — control plane for agents*), ačkoliv jej návrh v sekci 5 sám zařadil do kontrolního seznamu.
  5. **`Web IQ` (`Slide 51`) — vypuštění pátého API `Browse`:** `Slide 51` (*Available for select Azure Customers*) explicitně uvádí 5 grounding API: **`Web | News | Images | Video | Browse`**. Návrh `Browse` vypouští, ačkoliv v našem demu (`docs/demo-runbook.md` ř. 153) právě chování `Browse` (`liveCrawl=fallback`, protože klíč odmítá `liveCrawl=force`) a záložní `WEB_PROVIDER=bing` tvoří reálnou technickou hranici.
- **Dopad:** Technické publikum (architekti Fabric/Foundry/M365) okamžitě odhalí nepřesnost „OneLake = Preview“ i rozpor mezi tvrzením o oprávněních u `Foundry IQ` na začátku a diagramem `ProjectManagedIdentity` na závěrečném architektonickém snímku.
- **Doporučená náprava:**
  1. Na `S01` držet přesnou trojici z `Slide 11` (*1. Lidé, role a spolupráce · 2. Stav a akce byznysu · 3. Kurátorované znalosti (+ vnější kontext)*) a vrstvu důvěry formulovat věrně podle `Slide 54` (*Oprávnění · Dohledatelnost · Governance*).
  2. Na `S02` u `Fabric IQ` uvést přesný štítek `GA základ · Ontologie Preview` (nikoli plošné `Preview`), u `Foundry IQ` napsat *„Řízené znalostní báze nad smlouvami, směrnicemi a dokumenty“* (`Preview`) bez zavádějícího slibu OBO oprávnění v demu, u `Work IQ` `GA` a u `Web IQ` `Vybraní zákazníci Azure`.
  3. Kompletní, 100% poctivou srovnávací tabulku **„L200 pitch deck vs. realita dema Karel“** (včetně `ProjectManagedIdentity` u `Foundry IQ`, `Preview-runtime` u Fabric Data Agenta, `require_approval = always` + nepodporovaného `automaticRepliesSetting` u `Work IQ`, `Browse` + `liveCrawl=fallback` / `WEB_PROVIDER=bing` u `Web IQ` a `Microsoft Agent 365` v L200 vs. `OBO + require_approval + Foundry Traces` v demu) vložit do **`presenter-guide.md` a `presenter-console.html`** u `S02` a stručně připomenout na architektonickém snímku `S14` (dříve `S12`).

---

### `ICR-04` (`ZÁVAŽNÝ`) — Posun harmonogramu o `+1:00` (`Cutoff 31:00`) rozbíjí soulad s `docs/demo-runbook.md` a shodí test v `tests/test_presentation_deck.py`

- **Problém:** Sekce 6 `05-intro-storyboard-v1.md` posouvá všechna živá okna v `presenter-guide.md` a `presenter-console.html` o `+1:00` (`karel-v0` na `05:00–07:00`, `karel-v1` na `07:00–13:00`, ..., `karel-v4` na `24:00–31:00` s **`Cutoff 31:00`**, `Traces` na `31:00–33:00`, `Q&A` na `33:00–35:00`). To způsobuje dva přímé konflikty:
  1. Kanonický `/Users/mimarusa/Documents/PRJ/_COPILOT_/copilot-worktrees/microsoft-iq-demo/michalmar-ideal-tribble/docs/demo-runbook.md` (ř. 34–45) předepisuje pevná okna **`00:00–04:00` (úvod a sázky), `04:00–06:00` (`v0`), `06:00–12:00` (`v1`), `12:00–18:00` (`v2`), `18:00–23:00` (`v3`), `23:00–30:00` (`v4`), `30:00–32:00` (`Traces`), `32:00–35:00` (`Shrnutí a rezerva`)**. Odchýlením pultu od runbooku vzniknou dva neslučitelné jízdní řády a zároveň se zkrátí kritická závěrečná rezerva z 3 minut na 2 minuty.
  2. `/Users/mimarusa/Documents/PRJ/_COPILOT_/copilot-worktrees/microsoft-iq-demo/michalmar-ideal-tribble/tests/test_presentation_deck.py` (ř. 222) výslovně testuje:
     `self.assertIn("Cutoff 30:00", content, f"{doc_name} missing full 30:00 cutoff for karel-v4")`.
- **Dopad:** Selhání automatizovaných testů a rozkolísání časové kázně lektora při živém vystoupení.
- **Doporučená náprava:** **Zachovat kanonické okno `00:00–04:00` (`240 s`) pro celý úvod + zasazení příběhu a neposouvat žádné živé okno (`04:00` až `35:00`)!** S redukcí úvodu na **2 snímky (`S01`–`S02`)** před 3 dosavadními úvodními snímky příběhu (`S03` Zlín, `S04` K-200, `S05` schodiště `v0–v4`) vychází na 5 bezfragmentových snímků komfortních **`~48 s` na snímek**:
  - `S01` (*Proč Microsoft IQ — kontext a důvěra*): `00:00–00:50` (`50 s`)
  - `S02` (*Čtyři pilíře Microsoft IQ*): `00:50–01:50` (`60 s`)
  - `S03` (*Contoso Moravia, Zlín — zastavená linka*): `01:50–02:35` (`45 s`)
  - `S04` (*Proč jeden chybějící K-200 zastaví montáž*): `02:35–03:15` (`40 s`)
  - `S05` (*Pět verzí agenta Karla — stejný prompt, víc kontextu*): `03:15–04:00` (`45 s`)
  - `S06` (`karel-v0` živě): start přesně v **`04:00`**, `Cutoff 06:00`, ..., `karel-v4` **`Cutoff 30:00`**, `Traces` `30:00–32:00`, `Shrnutí a rezerva` `32:00–35:00` — **100% soulad s `docs/demo-runbook.md` i `test_presentation_deck.py`!**

---

### `ICR-05` (`ZÁVAŽNÝ`) — Licenční a známkoprávní konflikt při vložení originálních ikon Microsoftu do HTML s hlavičkou MIT licence

- **Problém:** Zdrojový soubor `/Users/mimarusa/Downloads/Microsoft IQ - Customer Pitch Deck (L200).PPTX` nese na `Slide 1` označení *„THIS SLIDE IS FOR INTERNAL USE ONLY“* a extrahované ikony (`image79.png`, `image78.svg`, `image77.png` / `image118.svg`, vektor `Graphic 7`) jsou loga a ochranné známky společnosti Microsoft Corporation. Naproti tomu `/Users/mimarusa/Documents/PRJ/_COPILOT_/copilot-worktrees/microsoft-iq-demo/michalmar-ideal-tribble/presentations/microsoft-iq-demo/build_deck.py` (`_mit_html_banner()`, ř. 195–206) vkládá na začátek `karel-microsoft-iq-prezentace.source.html` i samonosného `karel-microsoft-iq-prezentace.html` (kam `bundle_standalone_html` zakóduje všechna aktiva z `assets/` jako base64 `data:` URI) plný text licence MIT (`Copyright (c) 2026 Tomáš Kubica ... Permission is hereby granted, free of charge ... to use, copy, modify, merge, publish, distribute, sublicense, and/or sell...`). Ani Tomáš Kubica, ani autor repozitáře nemohou udělit třetím stranám oprávnění prodávat či sublicencovat produktová loga Microsoftu pod MIT. Přitom `tests/test_presentation_deck.py` (ř. 213–214) oprávněně kontroluje zachování autorské hlavičky `html-docs` (`"Copyright (c) 2026 Tomáš Kubica"` a `"THE SOFTWARE IS PROVIDED"`).
- **Dopad:** Právně vadné licenční označení distribuovaného samonosného HTML souboru i evidence aktiv v `ASSETS.md`.
- **Doporučená náprava:**
  1. V `_mit_html_banner()` v `build_deck.py` ponechat plné znění MIT licence pro prezentační runtime/šablonu `html-docs` (takže stávající test projde beze změny), ale bezprostředně pod něj v témže komentáři přidat **výslovnou výluku ochranných známek a ikon Microsoftu** (*„TRADEMARK & ICON NOTICE: Embedded Microsoft, Microsoft 365 / Work IQ, Microsoft Fabric / Fabric IQ, Azure AI Foundry / Foundry IQ, and Web IQ icons and trademarks are the property of Microsoft Corporation (All rights reserved). They are excluded from the MIT License above and included solely for demonstration purposes.“*).
  2. V `/Users/mimarusa/Documents/PRJ/_COPILOT_/copilot-worktrees/microsoft-iq-demo/michalmar-ideal-tribble/presentations/microsoft-iq-demo/ASSETS.md` vytvořit samostatnou kapitolu **„Oficiální ikony pilířů Microsoft IQ (vyňato z licence MIT)“** s přesnou tabulkou původu v L200 PPTX (číslo snímku, XML element, cesta v `ppt/media/`, SHA-256 / rozměry) a výlukou z MIT.

---

## STŘEDNÍ NÁLEZY (`STŘEDNÍ` — Technické chyby ikon, DOM validace a testů)

### `ICR-06` (`STŘEDNÍ`) — Navržené `alt=""` shodí `validate.js`, opakované inline `<svg>` vytvoří duplicitní `id` v DOM a `bundle_standalone_html` neumí zabalit `<svg><image href="...">`

- **Problém:** V sekci 3 `05-intro-storyboard-v1.md` se navrhuje: *„Dekorativní výskyty vedle již vypsaného názvu pilíře ponesou `aria-hidden="true"` (případně `alt=""`)“* a zároveň vkládání SVG ikon s prefixovanými ID (`fabric-a`..`fabric-i`). Při ověření proti `/Users/mimarusa/.copilot/skills/html-docs/assets/validate.js` a `build_deck.py` vyplouvají na povrch tři technické kolize:
  1. **`alt=""` shodí `validate.js` (ř. 336):** Skript kontroluje každý element `<img>` podmínkou `img.alt.trim().length > 3 && img.width > 0 && img.height > 0`. Jakýkoli `<img alt="">` končí chybou `AssertionError: all images resolve`!
  2. **Duplicitní `id` v DOM (`validate.js` ř. 322–325):** Všechny snímky `.slide` žijí v jediném DOM stromu. `ppt/media/image78.svg` obsahuje 22 atributů `id` (`svg5`, `defs2`, `a`–`i`, `layer1`, `g968`, `path824`–`path840`) a `ppt/media/image118.svg` 5 atributů `id` (`paint0_linear_1152_37092`..`paint3`, `clip0_1152_37092`). Pouhé jednorázové přejmenování na `fabric-a` **nestačí**, pokud se SVG vloží inline na více snímcích (`S02`, `S05`, `S14`) — v DOM vzniknou duplicitní `id` a `validate.js` (`check("unique ids", ...)`) spadne!
  3. **Mezera v `bundle_standalone_html` (`build_deck.py` ř. 1426):** Bundler dnes nahrazuje pouze regulární výraz `r'src="(assets/[^"]+\.(?:svg|png))"'`. Pokud se ikony na schodišti (`S05`) nebo v architektuře (`S14`) vloží dovnitř velkého SVG diagramu přes `<image href="assets/icon-fabric-iq.svg" .../>`, `karel-microsoft-iq-prezentace.html` zůstane se závislostí na externím souboru v `assets/` a přestane být samonosný mimo složku!
- **Dopad:** Pád `validate.js` a rozbitá přenositelnost `karel-microsoft-iq-prezentace.html` při přesunu mimo repozitář.
- **Doporučená náprava:**
  1. V HTML kartách (`S02`) vkládat všechny 4 ikony jako `<img src="assets/icon-..." alt="Ikona Work IQ" width="..." height="...">` (vždy `alt.trim().length > 3` a nenulové `width`/`height`; vnitřní `id` v SVG souborech jsou pak v `<img>` zcela izolované od DOM dokumentu).
  2. Pro výskyty uvnitř inline `<svg>` diagramů (`S05`, `S14`) použít buď HTML/CSS kartu nad/vedle diagramu, nebo `<image href="assets/icon-..." .../>` **společně s rozšířením `bundle_standalone_html` v `build_deck.py`**, aby kromě `src="assets/..."` inlinoval na `data:` URI také `href="assets/..."` (a doplnit na to test v `test_presentation_deck.py`, že v standalone HTML nezůstal žádný řetězec `assets/icon-`).

---

### `ICR-07` (`STŘEDNÍ`) — Vizuální nejednotnost sady ikon (`image118.svg` vs. `image77.png`), nečtvercové proporce (`500 × 550` u `Work IQ`) a splynutí bílého vrcholu `Foundry IQ` na bílém odznaku

- **Problém:** Přímá kontrola XML snímků a pixelových dat v L200 PPTX odhalila čtyři geometrické a kontrastní pasti:
  1. **Míchání dvou různých sad ikon u `Foundry IQ`:** Na přehledovém `Slide 12` (i na rozcestnících `Slide 14, 25, 39, 50`) používá Microsoft čtvercovou 3D ikonu `ppt/media/image77.png` (`500 × 500 px`, `183 452 B`, na snímku `cx="629846" cy="629846"`, poměr `1:1`), která vizuálně tvoří jednu rodinu s plastickou 3D stuhou `image79.png` (`Work IQ`) a `image78.svg` (`Fabric IQ`). Naproti tomu `ppt/media/image118.svg` ze `Slide 40` má plochou vektorovou kresbu (`viewBox="0 0 18 18"`, ořez `15,0044 × 16`), na samotném `Slide 40` a `43` je v PPTX vodorovně roztažená v poměru `cx/cy = 1,184 : 1`, a hlavně obsahuje přímou plochu `fill="#FFFFFF"` i přechod končící na `#FFFFFF` (`paint0_linear_1152_37092`). Na navrženém „světle porcelánovém“ (téměř bílém) odznaku horní bílý záhyb stuhy `image118.svg` i světlé odlesky `#FFFFFF` v `image78.svg` opticky zmizí! *(Pozn.: Na `Slide 34` existuje ještě `ppt/media/image120.svg` s popisem `descr="Fabric IQ logo"` — 3 zelené kosočtverce ontologií — ale pro hlavní pilíř `Fabric IQ` používá L200 na `Slide 12, 26, 63` důsledně `image78.svg`, takže volba `image78.svg` pro `Fabric IQ` je správná.)*
  2. **Nečtvercový poměr stran `image79.png` (`Work IQ`):** Dekódování PNG kanálu alfa potvrzuje, že jak plátno, tak neprůhledná kresba mají přesně **`500 × 550 px`** (poměr šířka:výška = **`0,9091 : 1`**, shodně s `cx="572588" cy="629846"` na `Slide 12`) a `0,0 %` tmavých pixelů (`luminance < 55`). Pokud v HTML dostane čtvercové rozměry `56 × 56` bez zachování poměru `10 : 11`, zdeformuje se o 10 % do šířky.
  3. **Nepřesný odhad `viewBox` u `Graphic 7` (`Web IQ`):** V `ppt/slides/slide12.xml` (`Group 5` → `Graphic 7`, `<a:path w="190545" h="190480">`, 71 segmentů, `<a:solidFill><a:schemeClr val="accent1"/></a:solidFill>` = `#0078D4`, `<a:ln><a:noFill/></a:ln>`) je skutečný rozsah souřadnic bodů **`x = -1300 .. 191844`** (šířka **`193 144`**, nikoli odhadovaných `-1500` a `193 500`) a **`y = 0 .. 190481`**.
- **Dopad:** Deformace ikony `Work IQ`, nejednotná kresebná stylizace čtveřice na `S02` a vybledlé bílé hrany ikon v Light režimu i při tisku do PDF.
- **Doporučená náprava:**
  1. Pro 100% vizuální jednotu se čtveřicí ze `Slide 12` použít u `Foundry IQ` primárně originální **`ppt/media/image77.png` (`500 × 500 px`, beze změny bajtů)** — 183 KB je v lokálním HTML souboru zanedbatelných, ikona má autentický 3D povrch shodný s `Work IQ` a nemá plochý `#FFFFFF` výřez splývající s pozadím (případně `image118.svg` archivovat jen jako doplňkovou referenci).
  2. Odznak `.iq-icon-badge` nebarvit čistě bíle, ale jemným chladným tónem **`#E9EFF7`** s `1px` rámečkem `#CBD5E1` (v Dark i Light režimu i v `@media print`), na kterém mají dostatečný kontrast jak bílé vrcholy stuh, tak tmavé indigo a modrá `#0078D4` u `Web IQ`.
  3. U `icon-work-iq.png` nastavit přesné proporcionální atributy (např. `width="40" height="44"` nebo `width="50" height="55"` s `object-fit: contain` uvnitř čtvercového badge `64 × 64 px`) a u `icon-web-iq.svg` použít přesný centrovaný `viewBox="-1300 0 193144 190481"` s `fill="#0078D4"`.

---

### `ICR-08` (`STŘEDNÍ`) — Nevyčíslený dopad přečíslování snímků na smluvní a anti-spoiler aserce v `tests/test_presentation_deck.py`

- **Problém:** `05-intro-storyboard-v1.md` konstatuje přečíslování na `S01`–`S16`, ale neřeší 5 konkrétních skupin testů v `/Users/mimarusa/Documents/PRJ/_COPILOT_/copilot-worktrees/microsoft-iq-demo/michalmar-ideal-tribble/tests/test_presentation_deck.py`, které jsou pevně vázané na indexy snímků:
  1. `expected_ids` (ř. 91) a smyčka v `test_presenter_guide_and_console_include_all_slides_and_fallback_disclosure` (ř. 219) kontrolují pevný rozsah `S01`–`S13`.
  2. `frag_by_slide` (ř. 166) vymáhá přesnou mapu krokovacích fragmentů `{"S05": 2, "S09": 2, "S10": 1}` — při doporučených **2 úvodních snímcích (`15 snímků S01–S15`)** se tato mapa posouvá o `+2` na **`{"S07": 2, "S11": 2, "S12": 1}`**.
  3. **Anti-leak (anti-spoiler) brány (ř. 176–184):**
     - Snímky před `v1` (při 2 intro snímcích **`S01`–`S06`**) nesmějí obsahovat `21,62`, `21 620 000` ani `Blesk Elektro`.
     - Snímky před `v2` (**`S01`–`S07`**) nesmějí obsahovat `10 000 ks` ani `92 000 EUR`.
     - Snímky před `v4` (**`S01`–`S10`**) nesmějí obsahovat `6 000 ks`, `4. 12.` ani `55 200`.
     To zároveň ukládá přísné pravidlo, že ani nové úvodní snímky `S01`–`S02` nesmějí na projekční ploše prozradit žádné z výsledkových čísel dema!
  4. Pozitivní obsahové aserce `by_id["S01"]` a `by_id["S04"]` až `by_id["S13"]` (ř. 187–207) se všechny posouvají o `+2`.
- **Dopad:** Rozbití celé testovací sady při přečíslování bez souběžné a přesně zmapované aktualizace testů.
- **Doporučená náprava:** V revidovaném storyboardu (`v2`) uvést tabulku mapování **15 snímků (`S01`–`S15`)** s posunem `+2` oproti dnešním `S01`–`S13`, **nepřejmenovávat** soubory scén `assets/scene-s01-zlin-halt.svg` až `scene-s13-boardroom-ready.svg` na disku (aby nevznikl zbytečný šum v gitu) a v `tests/test_presentation_deck.py` aktualizovat indexy o `+2` spolu s novými asercemi pro `S01`–`S02` (přítomnost 4 ikon, `≤ 65 slov`, anti-spoiler brána, zachování `Cutoff 30:00` a přítomnost licenční výluky pro Microsoft ikony).

---

### `ICR-09` (`STŘEDNÍ`) — Ztráta uvítacího titulního plakátu před začátkem přednášky (`Tab 1` v `docs/demo-runbook.md`) a pravidlo jediného `<h1>`

- **Problém:** Podle `/Users/mimarusa/Documents/PRJ/_COPILOT_/copilot-worktrees/microsoft-iq-demo/michalmar-ideal-tribble/docs/demo-runbook.md` (ř. 25) svítí `S01` na projektoru v sále už před příchodem publika. Pokud `S01` vypadá tak, jak navrhuje `05-intro-storyboard-v1.md` (technický třípatrový blokový diagram s očíslovaným seznamem `1. Lidé... 2. Stav... 3. Ověřené znalosti...` a abstraktním titulkem bez názvu přednášky), příchozí publikum nevidí název session a vyčerpá si obsah prvního výkladového snímku ještě před úvodním slovem řečníka. Zároveň platí invariant `h1_count == 1` v celém dokumentu (`test_presentation_deck.py` ř. 161, `validate.js` ř. 317).
- **Dopad:** Slabší první dojem v sále před zahájením a ztráta jasného ukotvení tématu vystoupení na prvním snímku.
- **Doporučená náprava:**
  1. Na novém **`S01`** uvést v `.slide-eyebrow` jasný název vystoupení (`Microsoft IQ · Živá ukázka s agentem Karlem`), použít jediné `<h1 class="hero-h1">` s ústřední myšlenkou z L200 `Slide 11` (*„AI agent je tak chytrý, jak chytrý má kontext“*) a pod ním čistý, vizuálně velkorysý diagram *Vaši lidé ↔ Vaši agenti* nad 3 doménami firemní inteligence a základnou důvěry (do ~48 slov, bez zahlcujících podbodů v závorkách).
  2. Na **`S03` (dříve `S01` — Zlín, zastavená linka)** změnit pouze HTML značku `<h1>` na `<h2 class="hero-h1">` — protože CSS styl v `build_deck.py` (ř. 324) cílí na třídu `.hero-h1`, vizuální dramatický předěl do příběhu Contoso Moravia zůstane na pixel identický a dokument dodrží invariant jediného `<h1>`.

---

## DROBNÉ NÁLEZY (`DROBNÝ` — Konzistence tisku a dokumentace)

### `ICR-10` (`DROBNÝ`) — Pevné odkazy na „13 snímků `S01`–`S13`“ v `presentations/microsoft-iq-demo/README.md` a `ASSETS.md`

- **Problém:** `/Users/mimarusa/Documents/PRJ/_COPILOT_/copilot-worktrees/microsoft-iq-demo/michalmar-ideal-tribble/presentations/microsoft-iq-demo/README.md` na 7 místech uvádí `13 snímků S01–S13`, `13 stran` při exportu do PDF a krokování `.frag` na `S05, S09, S10`; `ASSETS.md` rovněž odkazuje na staré indexy snímků.
- **Dopad:** Rozpor mezi průvodní dokumentací složky a skutečným počtem snímků po rozšíření.
- **Doporučená náprava:** Aktualizovat počty snímků/stran (`15 snímků S01–S15` při doporučené dvacetivteřinově úspornější 2snímkové variantě) a indexy `.frag` snímků (`S07, S11, S12`) v `README.md` i v tabulkách `ASSETS.md`.

---

### `ICR-11` (`DROBNÝ`) — Kontrast odznaků ikon při tisku do PDF (`@media print` ve `validate.js`)

- **Problém:** `/Users/mimarusa/.copilot/skills/html-docs/assets/validate.js` (ř. 291–300) automaticky přepíná dokument do `@media print` (`--bg: #fafafa`), ověřuje nulové přetečení a kontroluje, že počet vygenerovaných PDF stran přesně odpovídá počtu `.slide`. Pokud by odznak ikony (`.iq-icon-badge`) spoléhal na tmavé pozadí karty nebo poloprůhledné `rgba(...)` ze screen režimu, při tisku do PDF splynou světlé hrany ikon `Fabric IQ` a `Foundry IQ` s papírem `#fafafa`.
- **Dopad:** Zhoršená čitelnost ikon v PDF handoutu exportovaném tlačítkem `PDF`.
- **Doporučená náprava:** V CSS definovat pro `.iq-icon-badge` explicitní tiskově bezpečné pozadí (`background: #E9EFF7; border: 1px solid #CBD5E1; print-color-adjust: exact; -webkit-print-color-adjust: exact;`), které funguje konzistentně v Dark režimu, Light režimu i v `@media print`.

---

## Souhrnná matice nálezů pro revizi storyboardu (`v2`)

| ID | Závažnost | Oblast | Jádro nálezu | Požadovaná úprava před implementací |
|---|---|---|---|---|
| **`ICR-01`** | **ZÁVAŽNÝ** | Hustota textu a validace | `S02` má reálně **79 slov**, `S03` **109 slov** (`SlideExtractor` i `validate.js` vyžadují `≤ 65 slov`); `<svg><title>` na dalších snímcích se rovněž počítá do slov | Zúžit úvod na **2 snímky (`S01`–`S02`)** s `≤ 52 slovy` na snímek; matici L200 vs. demo přesunout do `presenter-guide.md` / `presenter-console.html` |
| **`ICR-02`** | **ZÁVAŽNÝ** | Dramaturgie a pořadí pilířů | Trojitá repetice 4 pilířů (`S02`, `S03`, `S06`) a nevysvětlené otočení pořadí `Work→Fabric→Foundry→Web` vs. `Fabric→Foundry→Web→Work` | Sloučit představení pilířů do `S02` (2×2 karty dle `Slide 12`) a v poznámkách u `S05` (schodiště `v0–v4`) explicitně vysvětlit, proč si `Work IQ` necháváme jako finále `v4` |
| **`ICR-03`** | **ZÁVAŽNÝ** | Věcná přesnost L200 vs. demo | Plošné `Preview` nad `OneLake` u `Fabric IQ`; zamlčená `ProjectManagedIdentity` u `Foundry IQ` oproti slibu oprávnění; zjednodušení `do_action` u `Work IQ`; chybějící `Browse` u `Web IQ` a `Agent 365` v governance kontextu | Opravit štítky na `S01`–`S02` dle L200 (`Slide 11, 15, 28–34, 40–45, 51, 54, 63`) a kompletní poctivé odlišení od dema uvést v řečnickém pultu a poznámkách |
| **`ICR-04`** | **ZÁVAŽNÝ** | Stopáž 35:00 a runbook | Posun živých oken o `+1:00` (`Cutoff 31:00`) porušuje `docs/demo-runbook.md` a shodí test `Cutoff 30:00` v `test_presentation_deck.py` (ř. 222) | Vejít 2 úvodní snímky + 3 snímky příběhu (`S01`–`S05`) do kanonického okna **`00:00–04:00`** (`~48 s`/snímek) a zachovat všechna živá okna `04:00`–`35:00` beze změny |
| **`ICR-05`** | **ZÁVAŽNÝ** | Licence a ochranné známky | Vložení proprietárních ikon Microsoftu z L200 PPTX do standalone HTML pod neomezenou MIT hlavičkou `_mit_html_banner()` | V `_mit_html_banner()` a `ASSETS.md` zachovat MIT pro `html-docs`, ale výslovně vyjmout loga a ochranné známky Microsoftu z licence MIT |
| **`ICR-06`** | **STŘEDNÍ** | HTML/DOM a standalone bundler | `alt=""` shodí `validate.js` (ř. 336: `alt.trim().length > 3`); opakované inline SVG vytvoří duplicitní `id`; `bundle_standalone_html` nebalí `<image href="assets/...">` | Používat `<img>` s popisným `alt` (`> 3` znaky), izolovat SVG ID a rozšířit `bundle_standalone_html` i na `href="assets/..."` |
| **`ICR-07`** | **STŘEDNÍ** | Geometrie a kontrast ikon | `image118.svg` má plochý styl a `#FFFFFF` vrchol splývající s bílým odznakem; `image79.png` má poměr `500×550` (`0,9091:1`); `Graphic 7` má přesný rozsah `x=-1300..191844, y=0..190481` | Preferovat `image77.png` (`500×500`) pro vizuální jednotu se `Slide 12`, použít tónovaný podklad `#E9EFF7`, zachovat poměr `10:11` u `Work IQ` a přesný `viewBox` u `Web IQ` |
| **`ICR-08`** | **STŘEDNÍ** | Regresní testy `pytest` | Přečíslování posouvá `expected_ids`, `frag_by_slide`, anti-leak hranice i pozitivní aserce v `test_presentation_deck.py` | Zmapovat posun `+2` (`S01`–`S15`), nepřejmenovávat `assets/scene-s*.svg` a aktualizovat `test_presentation_deck.py` včetně anti-spoiler kontroly na `S01`–`S02` |
| **`ICR-09`** | **STŘEDNÍ** | Uvítací snímek a `<h1>` | Technický diagram na `S01` bez názvu session nefunguje jako uvítací plátno před přednáškou (`Tab 1`); v celém HTML smí být jen jedno `<h1>` | Dát na `S01` eyebrow s názvem session + jediné `<h1 class="hero-h1">` a na `S03` (Zlín) změnit tag na `<h2 class="hero-h1">` |
| **`ICR-10`** | **DROBNÝ** | Dokumentace složky | `presentations/microsoft-iq-demo/README.md` a `ASSETS.md` natvrdo zmiňují `13 snímků S01–S13` | Aktualizovat počty snímků, stran PDF a indexy `.frag` v `README.md` a `ASSETS.md` |
| **`ICR-11`** | **DROBNÝ** | Tisk do PDF | Světlé okraje ikon v `@media print` mohou splynout s `#fafafa` | Nastavit u `.iq-icon-badge` pevný podklad `#E9EFF7`, `1px` rámeček a `print-color-adjust: exact` |