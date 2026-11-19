# Dílčí storyboard `v1` — Úvodní titulní snímek `S01` a závěrečné přemostění `S17` (rozšíření na 17 snímků `S01`–`S17`)

- **ID artefaktu:** `MIQ-20-STORYBOARD-TITLE-V1`
- **Stav:** Výchozí návrh dílčí revize (zmrazeno před nezávislou kritickou revizí `14-title-and-closing-critical-review.md`; předchozí artefakty `01`–`12` zůstávají beze změny)
- **Rozsah změny:**
  1. Doplnění **jednoho čistého titulního snímku `S01`** úplně na začátek před stávající úvod Microsoft IQ (původní `S01`–`S16` se posouvají na **`S02`–`S17`**, celkem **17 snímků**).
  2. Doslovný název celé prezentace (v `<title>`, metadatech i na `S01`): **`Od jednoho agenta k řízenému prostředí (Work IQ, Fabric IQ, Foundry IQ a Web IQ)`** — graficky rozložený na výrazný hlavní titul a podtitul se čtyřmi IQ při zachování celého znění i pořadí.
  3. Uvedení akce **`Frontier Transformation day`**, data **`26. 11. 2026`** (odvozeného z `facts.demo_date_cs`) a autentického **loga Microsoft** extrahovaného z `Microsoft IQ - Customer Pitch Deck (L200).PPTX` (`ppt/slideLayouts/slideLayout14.xml` → `ppt/media/image16.emf`, `3 540 B`, `SHA-256: 4cfc66fccd828c8771e9bc24673299c91934ba42c47497b32720cf79165a568c`), bez deformace proporcí, bez nových obsahových odboček a bez domyšleného jména řečníka.
  4. Na posledním snímku Agent 365 (**`S17`**, dříve `S16`) nahrazení hlavního nadpisu `<h2>` z `„Agent 365 mění rozmach agentů v provozní model“` přesně na **`„Agent 365 - od jednoho agenta k řízenému prostředí“`**, čímž vzniká přímý tematický oblouk mezi titulkou `S01` a závěrem `S17`.

---

## 1. Původ a zpracování autentického loga Microsoft

Při průzkumu všech 342 mediálních souborů v `Microsoft IQ - Customer Pitch Deck (L200).PPTX` (`SHA-256: 1e5fbc0c6fba9cb0fa04f580be820c91034aea1bddb55f98343970d3aca01965`, originál nedotčen):
- Rastrové soubory `ppt/media/image3.png` a `ppt/media/image52.png` jsou loga produktu *Microsoft Azure*, nikoli korporátní logo *Microsoft*.
- V rozložení `ppt/slideLayouts/slideLayout14.xml` (`cNvPr name="MS logo gray - EMF"`, `descr="Microsoft logo, gray text version"`) se nachází čistý vektorový soubor **`ppt/media/image16.emf`** (`3 540 B`, `SHA-256: 4cfc66fccd828c8771e9bc24673299c91934ba42c47497b32720cf79165a568c`), tvořený čtyřmi čtverci symbolu (`#F25022`, `#7FBA00`, `#00A4EF`, `#FFB900`) a vektorovými Bézierovými křivkami nápisu `Microsoft` (`#737373`) v okně `1576 × 336` (poměr stran `4,69 : 1`).
- Bezeztrátovým převodem záznamů `EMR_POLYPOLYGON16` a `EMR_MOVETOEX`/`EMR_POLYBEZIERTO16` vznikne referenční soubor `assets/logo-microsoft.svg` (`viewBox="0 0 1576 336"`). Při vložení na `S01` se zachovají přesné souřadnice i barvy čtyř čtverců (`#F25022`, `#7FBA00`, `#00A4EF`, `#FFB900`) a výplň vektorového nápisu `Microsoft` použije `var(--text)`, aby mělo logo plný kontrast na tmavém plátně (`#131314`), světlém plátně (`#f8f9fb`) i při tisku do PDF (`#fafafa`).

---

## 2. Návrh nového titulního snímku `S01` (`00:00–00:20`, promítáno před zahájením)

- **Role a sémantika:** `<section class="slide slide--title" id="S01">` (v přehledu `O` se automaticky označí štítkem `Title`). Nese **jediné `<h1>` v celém dokumentu** (`validate.js`: `one h1`); původní `S01` (nyní `S02`) mění své `<h1>` na `<h2 class="slide-title">`.
- **Kompozice a text na plátně:**
  1. **Horní značka:** autentické vektorové logo Microsoft (`height: 38px; width: auto`, přesný poměr `1576 : 336`, `role="img" aria-label="Microsoft"`).
  2. **Řádek události a data (`.cover-event`):**
     - `Frontier Transformation day · {facts.demo_date_cs}` → pro `DEMO_DATE=2026-11-26` vykreslí **`Frontier Transformation day · 26. 11. 2026`** (při posunu `--date` v testech se datum konzistentně posune spolu s ostatními snímky).
  3. **Hlavní titul + podtitul čtyř IQ v jediném `<h1>` (`.slide-title.cover-h1`):**
     ```html
     <h1 class="slide-title cover-h1">
       Od jednoho agenta k&nbsp;řízenému prostředí
       <span class="cover-iq-sub">(Work IQ, Fabric IQ, Foundry IQ a&nbsp;Web IQ)</span>
     </h1>
     ```
     - Hlavní část se sází velkým projekčním písmem (`62 px`, `font-weight: 720`, `line-height: 1.08`, 2 čisté řádky), podtitul `.cover-iq-sub` jako `display: block` pod ní (`28 px`, `font-weight: 500`, `color: var(--text-muted)`), přičemž `h1.textContent` i `slideLabel(S01)` zachovávají doslovné znění a pořadí **`Od jednoho agenta k řízenému prostředí (Work IQ, Fabric IQ, Foundry IQ a Web IQ)`**.
  4. **Spodní vizuální lišta čtyř autentických ikon IQ (`.cover-iq-strip`):** jemná horizontální linka a čtveřice čtvercových odznaků `.iq-icon-badge` s originálními ikonami `Work IQ`, `Fabric IQ`, `Foundry IQ` a `Web IQ` přesně v pořadí podtitulu (bez dalších textových popisků a bez fiktivního jména řečníka).
- **Počet slov na `S01`:** `8` (událost + datum) + `15` (`<h1>`) = **`23 slov`** (`≤ 65`).

---

## 3. Návrh úpravy závěrečného snímku `S17` (dříve `S16`)

- **Změna hlavního nadpisu `<h2>`:**
  - Původní: `Agent 365 mění rozmach agentů v provozní model`
  - Nový (doslova dle zadání): **`Agent 365 - od jednoho agenta k řízenému prostředí`** (`50` znaků, `font-size: 40px`, aby zůstal na **1 řádku** v `1136 px` šířky plátna a nezpůsobil přetečení v `@media print`).
- **Úprava navazující hlavičky pro zachování pointy předlohy a limitu `≤ 65 slov`:**
  - `.slide-eyebrow`: `Cílová řídicí rovina Agent 365` *(5 slov)*
  - `<h2 class="slide-title" style="font-size:40px;margin-bottom:6px">`: `Agent 365 - od jednoho agenta k řízenému prostředí` *(9 tokenů včetně pomlčky)*
  - `<p class="slide-lead" style="margin:0;font-size:21px;color:var(--text-muted)">`: `Od pilota Karel k flotile: IQ dodává kontext, Agent 365 provozní model.` *(12 slov — zachovává myšlenku *operating model* z předlohy a zároveň odlišuje pilota `Karel` od cílové flotily)*
  - Tři karty (`Dohled / Observe`, `Správa / Govern`, `Zabezpečení / Secure`: `10 + 8 + 10 = 28 slov`) a spodní pás důvěry (`11 slov`) zůstávají beze změny.
- **Celkový počet slov na `S17`:** `5 + 9 + 12 + 28 + 11 =` **`65 slov`** (`≤ 65`).

---

## 4. Dopad na číslování, 35minutový harmonogram a doprovodné soubory

1. **Přečíslování `S01`–`S17` (17 snímků, 17 stran PDF):**
   - `S01`: Titulní snímek (*Od jednoho agenta k řízenému prostředí…*, `00:00–00:20`)
   - `S02`: Koncepce Microsoft IQ (*AI agent je tak spolehlivý…*, `00:20–01:05`, změna `<h1>` → `<h2>`)
   - `S03`: Čtyři pilíře Microsoft IQ (`01:05–02:00`)
   - `S04`–`S06`: Rámec případu Karel, požár `K-200`, žebřík `v0`–`v4` (`02:00–04:00`, přechod do `karel-v0` zůstává přesně v **`04:00`** dle `docs/demo-runbook.md`!)
   - `S07`–`S15`: Stupně `v0`–`v4` a `Foundry Traces` (`04:00–32:00`, časy beze změny, fragmenty `.frag` nyní na **`S08`, `S12`, `S13`**)
   - `S16`: Shrnutí případu Karel (`32:00–32:45`)
   - `S17`: `Agent 365 - od jednoho agenta k řízenému prostředí` (`32:45–35:00`)
2. **Metadata a dokumentace:**
   - `<title>` v HTML decku, nadpis v `presenter-guide.md`, hlavička v `presenter-console.html`, `README.md` a `ASSETS.md` (včetně evidence `ppt/media/image16.emf` → `assets/logo-microsoft.svg` ve výluce z licence MIT).
