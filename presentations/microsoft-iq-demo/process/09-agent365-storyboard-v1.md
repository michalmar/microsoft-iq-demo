# Dílčí storyboard rozšíření závěru o Microsoft Agent 365 (v1 — návrh před kritickou revizí)

- **Projekt / Demo:** Microsoft IQ — doplnění závěrečného platformního snímku **Microsoft Agent 365** (`michalmar/microsoft-iq-demo#20`)
- **Datum návrhu:** 2026-11-16
- **Navazuje na zamražené procesní artefakty (beze změn):**
  - `01-storyboard-v1.md` .. `04-presentation-mode-verification.md` (původní 13snímková prezentace)
  - `05-intro-storyboard-v1.md` .. `08-extended-presentation-verification.md` (rozšíření o úvod Microsoft IQ na 15 snímků `S01`–`S15`)
- **Stav dokumentu:** `v1 — zamražený první návrh dílčího rozšíření pro nezávislou kritickou revizi` *(před zahájením úprav produkčních souborů)*

---

## 1. Zdrojové ukotvení a cíl úpravy

### Uživatelské zadání a referenční předloha
- **Požadavek uživatele:** Doplnit na úplný konec prezentace jeden závěrečný snímek pro **Microsoft Agent 365**, který uzavře příběh rovinou **governance & security** a bude graficky vysázen v našem vizuálním stylu.
- **Primární vizuální a obsahová reference:** přiložený snímek *„Agent 365 turns agent growth into an operating model“*:
  1. **Hlavní teze:** přechod od *„postavili jsme agenty“* k *„dokážeme odpovědně provozovat flotilu agentů“* — *Agent 365 turns agent growth into an operating model*. (Nesouvisející jména *Carlos / Caldova* ani portrét z referenčního snímku se nepřebírají.)
  2. **Tři pilíře provozního modelu:**
     - **Observe:** přehled o každém agentovi, jeho vlastníkovi, využití, chování a propojeních (*See every agent, its owner, usage, behavior, and connections*).
     - **Govern:** onboarding, přístupy, pravidla, audit a řízení životního cyklu (*Apply onboarding, access, policy, audit, and lifecycle controls*).
     - **Secure:** ochrana identit a dat, detekce rizik a vyšetřování hrozeb (*Protect identities and data, detect risk, and investigate threats*).
  3. **Závěrečná teze:** *Every agent visible. Every agent accountable. Every agent ready to earn trust.*
- **Křížová shoda s L200 PPTX (`Slides 56–63`):** V dříve ověřeném `Microsoft IQ - Customer Pitch Deck (L200).PPTX` tvoří `Microsoft Agent 365` (*The control plane for agents: Observe · Govern · Secure*, napojený na Microsoft Entra, Purview, Defender a M365 Admin Center) oficiální řídicí rovinu nad vrstvou `Microsoft IQ`.

### Poctivá hranice vůči našemu demu Karel (nepřekračovat fakta)
- V našem živém demu (`Contoso Moravia a.s.`, `karel-v0` až `karel-v4`) běží řízení jednoho konkrétního agenta přes **delegovanou identitu Entra (`OBO`)**, **Managed Identity projektu**, schvalovací bránu **`require_approval: always` (`0×` zápis do M365)** a auditní stopu **`Foundry Traces`**.
- **Microsoft Agent 365** není v našem demo tenantu samostatně nasazován ani předváděn naživo; na snímku **`S16`** vystupuje poctivě jako **platformní závěr a cílový provozní model**, když firma přechází od prvního úspěšného agenta (Karel) k desítkám agentů napříč podnikem. Tenant, agenti ani runtime se nemění.

---

## 2. Dramaturgická návaznost (`S01`–`S16`) a 35minutový časový rozpočet

Prezentace se rozšiřuje z **15 snímků (`S01`–`S15`)** na **16 snímků (`S01`–`S16`)**, aniž by se jakkoli posunula živá okna `04:00–32:00` v `docs/demo-runbook.md`:

| Časové okno | Trvání | Snímky | Úloha v celkovém oblouku |
|---|---|---|---|
| `00:00–04:00` | 4 min | `S01`–`S05` *(beze změny)* | Úvod do Microsoft IQ (`S01`–`S02`, vize + 4 pilíře kontextu) a zasazení krize `Contoso Moravia` + žebříku `v0–v4` (`S03`–`S05`) |
| `04:00–30:00` | 26 min | `S06`–`S13` *(beze změny, Cutoff `30:00`)* | Živé běhy `karel-v0` až `karel-v4` v Playgroundu pod identitou Jany Králové + 3 neodeslané návrhy |
| `30:00–32:00` | 2 min | `S14` *(beze změny)* | Architektura 4 konektorů a auditní kontrast `v0` vs. `v4` ve `Foundry Traces` |
| `32:00–32:45` | 45 s | **`S15`** *(upraveno jen záhlaví a předávací poznámka)* | **Shrnutí případu Karel:** *Model píše česky už ve v0. Rozhodnutí přináší až kontext.* (`.slide-eyebrow` upraveno z *„Závěr a diskuse“* na `Microsoft IQ · Shrnutí případu Karel`) |
| `32:45–35:00` | 2 min 15 s (`45 s` výklad + `1 min 30 s` Q&A / rezerva) | **`S16`** *(nový závěrečný snímek)* | **Platformní závěr a Q&A — Microsoft Agent 365:** *IQ dodává kontext. Agent 365 mění růst agentů v provozní model.* Zůstává svítit na plátně během dotazů až do pevného konce `35:00`. |

Vytvoří se symetrický rámec celé prezentace:
- **Začátek (`S01`–`S02`):** **Microsoft IQ** — odkud agenti berou sjednocený podnikový kontext.
- **Střed (`S03`–`S15`):** **Případ Karel** — hmatatelný důkaz na jednom rozhodnutí ve Zlíně.
- **Konec (`S16`):** **Microsoft Agent 365** — jak z jednoho agenta udělat bezpečně řízený podnikový provoz (*governance & security*).

---

## 3. Návrh nového závěrečného snímku `S16` (kompozice, styl, ikony, rozpočet slov)

### Kompozice a vizuální styl (`html-docs` tokeny, 0 cizích screenshotů)
- Snímek `S16` využívá čistou architektonickou sazbu v systému `html-docs` (`1280 × 720`, `Dark` i `Light` motiv, všech 8 akcentních palet, tisk `PDF` na 16 stran `16:9`):
  1. **Hlavička (`.slide-head`):**
     - `.slide-eyebrow`: `Microsoft Agent 365 · Platformní závěr a diskuse`
     - `<h2 class="slide-title">`: `IQ dodává kontext. Agent 365 mění růst agentů v provozní model.`
  2. **Třísloupcová mřížka pilířů (`.agent365-grid` — 3 karty vedle sebe):**
     - Každá karta má povrch `var(--surface-2)`, rámeček `1px solid var(--border-strong)` se zvýrazněnou horní hranou `3px solid var(--accent)`, zaoblení `var(--radius-sm)` a vycentrovanou vertikální osu (přímá ozvěna referenční kompozice převedená do našeho design systému).
     - V čele každé karty je kruhový medailon (`.agent365-medallion`, `68 × 68 px`, `background: var(--accent-soft)`, `border: 1.5px solid var(--accent-border)`) s originální autorskou vektorovou ikonou (`<svg aria-hidden="true">`) kreslenou proměnnými `var(--accent)` a `var(--text)`:
       - **Observe (Dohled):** okno telemetrie se třemi sloupci aktivity a signálů.
       - **Govern (Správa):** řídicí karta pravidel s ozubeným kolem životního cyklu.
       - **Secure (Zabezpečení):** šestihranný bezpečnostní štít s centrálním dělením ochrany identit a dat.
     - Pod medailonem následuje český název pilíře doplněný anglickým štítkem z reference v `.iq-status-pill` (`Dohled` + `Observe`, `Správa` + `Govern`, `Zabezpečení` + `Secure`) a stručný český popis pokrývající všechny body předlohy.
  3. **Závěrečný zaoblený pás důvěry (`.agent365-trust-bar` přes celou šířku dole):**
     - Zaoblený pruh (`border-radius: 999px`, `background: var(--accent-soft)`, `border: 2px solid var(--accent)`) nesoucí trojdílné vyústění z reference:
       **`Každý agent viditelný. Každý agent odpovědný. Každý agent připravený získat důvěru.`**
  4. **Krokování (`.frag`):** `0` fragmentů — v závěrečné minutě a během Q&A musí být celý snímek okamžitě čitelný bez dalšího proklikávání.

### Přesné znění projekčního textu `S16` a kontrola počtu slov (`≤ 65 slov`)
- `.slide-eyebrow`: `Microsoft Agent 365 · Platformní závěr a diskuse` *(8 slov)*
- `<h2>`: `IQ dodává kontext. Agent 365 mění růst agentů v provozní model.` *(11 slov)*
- **Karta 1:** `Dohled` · `Observe` — `Každý agent, vlastník, využití, chování a propojení.` *(9 slov)*
- **Karta 2:** `Správa` · `Govern` — `Onboarding, přístupy, pravidla, audit a životní cyklus.` *(9 slov)*
- **Karta 3:** `Zabezpečení` · `Secure` — `Ochrana identit a dat, detekce rizik, vyšetření hrozeb.` *(10 slov)*
- **Spodní pás:** `Každý agent viditelný. Každý agent odpovědný. Každý agent připravený získat důvěru.` *(11 slov)*
- **Celkem na snímku `S16`:** **`58 slov`** (s bezpečnou rezervou pod limitem `≤ 65 slov`).

---

## 4. Řečnické poznámky a dopad na doprovodné výstupy

### Řečnická poznámka u `S15` (`32:00–32:45`)
- Uzavře konkrétní případ `Contoso Moravia`: ze slepého `v0` k obhajitelnému rozhodnutí ve `14:00` se třemi neodeslanými návrhy a stopou ve `Foundry Traces`. Poslední větou přemostí na `S16`: *„Karel je ale jen první agent. Jakmile jich ve firmě poběží desítky, potřebujete ke kontextu Microsoft IQ i provozní model pro jejich správu a bezpečnost.“*

### Řečnická poznámka u `S16` (`32:45–35:00`)
- **Co říct (`45 s` + Q&A do `35:00`):** *„Microsoft IQ dává agentům podnikový kontext; Microsoft Agent 365 mění růst počtu agentů v odpovědný provozní model. Stojí na třech pilířích: Observe (přehled o každém agentovi, jeho vlastníkovi, využití, chování a napojeních), Govern (řízený onboarding, přístupy, politiky, audit a celý životní cyklus) a Secure (ochrana identit a dat v návaznosti na Entra, Purview a Defender, detekce rizik a vyšetřování hrozeb). Každý agent je tak viditelný, odpovědný a připravený získat důvěru.“*
- **Hranice kontextu (`guardrail`):** Výslovně uvádějte `Agent 365` jako cílovou platformní řídicí rovinu Microsoftu (navazující na L200 deck), nikoli jako součást dnes nasazeného a ověřeného demo prostředí `miq-demo` (kde dnes ukazujeme OBO identitu Jany, `require_approval: always` a `Foundry Traces`). Stejně tak při dotazech na stav přípravy platí: `#17` ověřeno, `#14` a `#19` + generálka zůstávají otevřené.

### Aktualizované soubory po schválení revize
- `presentations/microsoft-iq-demo/build_deck.py` → generuje `S01`–`S16` v `karel-microsoft-iq-prezentace.source.html`, `karel-microsoft-iq-prezentace.html`, `presenter-guide.md` a `presenter-console.html` (včetně automatického rozbalení tabulky *L200 vs. demo* v pultu na `S01`, `S02` a nově i `S16`, kde se přímo hodí řádek *Governance / Agent 365*!).
- `presentations/microsoft-iq-demo/ASSETS.md` a `README.md` → aktualizovány na 16 snímků (`S01`–`S16`, 16 stran tisku PDF) a evidenci 3 autorských SVG ikon `Observe / Govern / Secure` + původ referenčního snímku.
- `tests/test_presentation_deck.py` → rozšířen přes TDD (`Red → Green`) o kontroly `S16`.
