# Upravený dílčí storyboard závěru Microsoft Agent 365 (v4, S01–S16) a vypořádání kritické revize

- **Projekt / Demo:** Microsoft IQ — doplnění závěrečného platformního snímku **Microsoft Agent 365** (`michalmar/microsoft-iq-demo#20`)
- **Zamražené předchozí artefakty (beze změn):**
  - `01-storyboard-v1.md` .. `04-presentation-mode-verification.md`
  - `05-intro-storyboard-v1.md` .. `08-extended-presentation-verification.md`
  - `09-agent365-storyboard-v1.md` (první návrh doplnění `S16`)
  - `10-agent365-critical-review.md` (nezávislá kritická revize `ACR-01` až `ACR-09`)
- **Stav dokumentu:** `v4 — schválená výrobní předloha pro 16snímkovou prezentaci S01–S16` (**0 nevyřešených závažných nálezů**, všech 9 zjištění `ACR-01`–`ACR-09` explicitně vypořádáno před zahájením úprav produkčních souborů)

---

## 1. Kompletní vypořádání připomínek z kritické revize (`ACR-01` až `ACR-09`)

| ID | Závažnost | Shrnutí nálezu kritika | Rozhodnutí | Konkrétní provedená změna ve storyboardu `v4` |
|---|---|---|---|---|
| `ACR-01` | **ZÁVAŽNÝ** | Z projekčního textu `S16` vypadl transformační podtitul předlohy a přímo na snímku (i v PDF exportu) chybělo viditelné rozlišení, že `Agent 365` je cílová řídicí rovina pro flotilu agentů, nikoli součást dnes běžícího dema `miq-demo`. | **Zapracováno** | Obnovena dvouvrstvá hlavička přesně v duchu předlohy i `S01`: `.slide-eyebrow` nese **`Cílová řídicí rovina Agent 365`**, jednořádkové `<h2 class="slide-title">` zní **`Agent 365 mění rozmach agentů v provozní model`** a pod ním stojí `<p class="slide-lead">`: **`Od pilota Karel k flotile: IQ dodává kontext, Agent 365 bezpečné řízení.`** Tím je i na samotném plátně a v PDF jasné přemostění od jednoho pilota ke správě celopodnikové flotily agentů. |
| `ACR-02` | **ZÁVAŽNÝ** | Medailon `.agent365-medallion` s `var(--accent-soft)` má vůči kartě `var(--surface-2)` kontrast jen `1,04–1,11 : 1` (v tmavém motivu je tmavší než karta) a chybí `print-color-adjust: exact`. | **Zapracováno** | Medailon (`.agent365-medallion`) používá `background: radial-gradient(circle at 30% 25%, color-mix(in srgb, var(--accent) 28%, var(--surface)), color-mix(in srgb, var(--accent) 14%, var(--surface))); border: 1.8px solid var(--accent);` s `print-color-adjust: exact; -webkit-print-color-adjust: exact;` (totéž na `.agent365-trust-bar`). Ikony jsou kresleny čistou vektorovou geometrií `var(--text)` / `var(--accent)` se skutečně průhlednými mezerami (nikdy `fill="var(--bg)"`). |
| `ACR-03` | **ZÁVAŽNÝ** | Riziko pádu `printChecks()` ve `validate.js` (kontroluje `S02`–`S16` s `--fit: 1` na `≤ 604 px`), zalomení `.agent365-trust-bar` při zděděných `26 px` a počítání `<svg><title>` / duplicitních `id`. | **Zapracováno** | 1) `.agent365-trust-bar` má explicitně `font-size: 20px; font-weight: 650; line-height: 1.35; padding: 14px 24px; margin-top: 18px` — celých `83` znaků sedí čistě na **1 řádku**. 2) Vertikální rozpočet `S16` je držen pod `530 px` (`< 604 px` při `--fit: 1`). 3) Všechny 3 `<svg aria-hidden="true">` jsou bez `<title>`, `<desc>` i bez jakýchkoli atributů `id`. |
| `ACR-04` | **STŘEDNÍ** | Znovupoužití `.iq-status-pill` pro překlady `Observe / Govern / Secure` mění sémantiku prvku oproti `S02`, vychyluje středovou osu a v `dark/red` má kontrast jen `3,95 : 1`. | **Zapracováno** | Na `S16` se `.iq-status-pill` nepoužívá. Každá karta má symetricky vycentrované české primární `<h3 class="agent365-pillar-name">` (**`Dohled`**, **`Správa`**, **`Zabezpečení`**, `25 px`, `var(--text)`) a pod ním vycentrovaný kanonický produktový podtitulek `<span class="agent365-pillar-sub">` (**`Observe`**, **`Govern`**, **`Secure`**, `14 px`, `uppercase`, `var(--accent)` přímo na `var(--surface-2)`). |
| `ACR-05` | **STŘEDNÍ** | Chybějící *„jeho“* / *„přehled o“* v `Observe`, kalk *„růst agentů“*, vid *„vyšetření“* místo *„vyšetřování hrozeb“* a přesný tvar šestiúhelníku se šikmým řezem `//` u `Secure`. | **Zapracováno** | Upraveno na: *„Agent 365 mění **rozmach agentů** v provozní model“*, u `Dohled / Observe`: *„**Přehled o každém agentovi, vlastníkovi**, využití, chování, propojeních.“*, u `Zabezpečení / Secure`: *„Ochrana identit a dat, detekce rizik, **vyšetřování hrozeb**.“* Ikona `Secure` je navržena přesně podle předlohy jako pravidelný šestiúhelník s vodorovnou horní a dolní základnou a dvojitým šikmým průřezem `//`. |
| `ACR-06` | **STŘEDNÍ** | Doslovné předčítání 15 položek v poznámce `S16`, chybějící kompresní pravidlo při skluzu `v4`/`Traces` a neprovázaná poznámka u `S02`. | **Zapracováno** | 1) Mluvené `cue` u `S16` (`~35 s`) nepředčítá podbody karet, ale staví most od jednoho pilota v `miq-demo` (`OBO` + `require_approval` + `Traces`) k celopodnikové rovině `Agent 365` (s přímým mluveným vymezením, že v `miq-demo` dnes nasazen není). 2) Doplněno kompresní pravidlo pro případ `< 2 min` do `35:00` (`15 s` na `S15` + `20 s` na `S16` → Q&A). 3) Poznámka `S02` i řádek `"Governance"` v tabulce L200 odkazují na závěrečný `S16`. |
| `ACR-07` | **STŘEDNÍ** | Riziko pádu testu `shifted_facts` (`15:30`) při pevném `"ve 14:00"` v `S15`, falešně zelené `assertIn("Agent 365")` a pevné řetězce `S01–S15` / `15` v `build_deck.py`. | **Zapracováno** | V poznámkách `S15`–`S16` je důsledně interpolováno `{facts.meeting_time}` a `{facts.company_name}`, v `render_presenter_guide` i `render_presenter_console` se rozsah `S01–S16` a počet snímků (`16`) počítají dynamicky z `notes`, a v `tests/test_presentation_deck.py` jsou přidány cílené TDD testy přímo na `S15` a `S16`. |
| `ACR-08` | **DROBNÝ** | Délka `short_label` v `270px` levém sloupci `presenter-console.html` při 16 tlačítcích a rozbalování `#l200-scope-details`. | **Zapracováno** | Krátké štítky drží 1 řádek (`S15`: `"Karel závěr"`, `S16`: `"Agent 365"`), `.slide-list` má `gap: 5px` a `.slide-btn` `padding: 7px 10px`, a srovnávací tabulka se automaticky rozbaluje pro `idx <= 1 || item.id === "S16"`. |
| `ACR-09` | **DROBNÝ** | Čistota evidence v `ASSETS.md` (odlišení 3 autorských SVG ikon na `S16` od datových grafů, bez lokálních cest k přílohám) a aktualizace počtů na `16` v `README.md`. | **Zapracováno** | `ASSETS.md` má samostatnou přesnou evidenci 3 autorských MIT SVG ikon na `S16` (`Observe`, `Govern`, `Secure`) ukotvených v L200 `Slides 56–60` (bez lokálních cest a jmen `Carlos`/`Caldova`), `scene-s13-boardroom-ready.svg` nese popisek `S15 (Shrnutí případu Karel)` a `README.md` uvádí všude **16 snímků (`S01`–`S16`)** a **16 stran PDF**. |

---

## 2. Schválená výrobní předloha snímků `S15` a `S16`

### Úprava přechodového snímku `S15` (`32:00–32:45`, `45 s`)
- `.slide-eyebrow`: `Microsoft IQ · Shrnutí případu Karel` *(nahrazuje původní „Microsoft IQ · Závěr a diskuse“)*
- Vizuál (`scene-s13-boardroom-ready.svg`), nadpis i 3 odrážky zůstávají beze změny; řečnická poznámka na konci přemostí od jednoho pilota v `Contoso Moravia` k celopodnikovému provozu agentů na `S16`.

### Nový závěrečný snímek `S16` (`32:45–35:00`, `45 s` výklad + `1 min 30 s` Q&A / rezerva, `0` fragmentů)
- **Hlavička (`.slide-head`):**
  - `.slide-eyebrow`: `Cílová řídicí rovina Agent 365` *(5 slov)*
  - `<h2 class="slide-title" style="font-size:44px;margin-bottom:6px">`: `Agent 365 mění rozmach agentů v provozní model` *(8 slov)*
  - `<p class="slide-lead" style="margin:0;font-size:21px;color:var(--text-muted)">`: `Od pilota Karel k flotile: IQ dodává kontext, Agent 365 bezpečné řízení.` *(12 slov)*
- **Tři karty pilířů (`.agent365-grid`, `repeat(3, minmax(0, 1fr))`, `border-radius: var(--radius)`):**
  1. **Karta 1** (ikona telemetrického okna se 3 sloupci aktivity):
     - `<h3>Dohled</h3>` + `<span class="agent365-pillar-sub">Observe</span>` *(2 slova)*
     - `<p>Přehled o každém agentovi, vlastníkovi, využití, chování, propojeních.</p>` *(8 slov)*
  2. **Karta 2** (ikona řídicího panelu s bloky pravidel a ozubeným kolem):
     - `<h3>Správa</h3>` + `<span class="agent365-pillar-sub">Govern</span>` *(2 slova)*
     - `<p>Onboarding, přístupy, pravidla, audit, životní cyklus.</p>` *(6 slov)*
  3. **Karta 3** (ikona pravidelného šestiúhelníku se šikmým dvojitým řezem `//`):
     - `<h3>Zabezpečení</h3>` + `<span class="agent365-pillar-sub">Secure</span>` *(2 slova)*
     - `<p>Ochrana identit a dat, detekce rizik, vyšetřování hrozeb.</p>` *(8 slov)*
- **Závěrečný zaoblený pás důvěry (`.agent365-trust-bar`, `font-size: 20px`, 1 řádek):**
  - `Každý agent viditelný. Každý agent odpovědný. Každý agent připravený získat důvěru.` *(11 slov)*
- **Ověřený celkový počet slov na `S16`:** `5 + 8 + 12 + 10 + 8 + 10 + 11 =` **`64 slov`** (`≤ 65 slov` v `validate.js` i `test_presentation_deck.py`).
