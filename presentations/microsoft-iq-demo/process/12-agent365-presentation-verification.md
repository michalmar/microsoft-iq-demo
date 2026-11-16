# Záznam koncového ověření rozšířené prezentace s Microsoft Agent 365 (`S01`–`S16`)

- **Ověřovaný samonosný artefakt:** `presentations/microsoft-iq-demo/karel-microsoft-iq-prezentace.html` (testován v izolované dočasné složce mimo repozitář bez adresáře `assets/` v offline kontextu prohlížeče `context.setOffline(true)`)
- **Ověřované doprovodné výstupy:** `presentations/microsoft-iq-demo/presenter-guide.md`, `presentations/microsoft-iq-demo/presenter-console.html`, `presentations/microsoft-iq-demo/ASSETS.md`, `presentations/microsoft-iq-demo/README.md`
- **Referenční předloha:** schválený dílčí storyboard `11-agent365-storyboard-v4-and-dispositions.md` (`v4`, `16` snímků `S01`–`S16`), L200 Customer Pitch Deck (`Slide 54`, `Slide 56`–`63`) a harmonogram `docs/demo-runbook.md` (`35:00`)

---

## 1. Automatizovaná validace `html-docs` (`validate.js` + `sync-head.js`)

1. **`sync-head.js --check presentations/microsoft-iq-demo/karel-microsoft-iq-prezentace.source.html`:** `PASS` (kanonický bootstrap `appearance.js` + `tokens.css` 100 % synchronní).
2. **`validate.js <isolated-dir>/karel-microsoft-iq-prezentace.html`:**
   - **Výsledek:** **`1511 / 1511` kontrol PASS** (`exit code 0`).
   - **Všech 8 barevných kombinací (`1440 × 900`):** `light/blue`, `light/red`, `light/green`, `light/yellow`, `dark/blue`, `dark/red`, `dark/green`, `dark/yellow` — **PASS** (kontrast textu i medailonů, žádné přetečení, `≤ 65` slov na všech 16 snímcích).
   - **Tiskový režim (`@media print`):** **`PASS print slides: 16 page(s)`** (včetně nového snímku `S16` s přirozenou výškou při `--fit: 1` pod limitem `604 px`, zachovaným podbarvením medailonů a spodního pásu přes `print-color-adjust: exact`).
   - **Offline (`setOffline(true)`), `prefers-reduced-motion: reduce`, `javaScriptEnabled: false`:** **PASS**.

---

## 2. Průchod celou prezentací v prezentačním režimu (`Playwright` + vizuální kontrola PNG)

Proveden kompletní krokový průchod `S01` → `S16` klávesou `ArrowRight` v offline režimu na projekčním rozlišení **`1920 × 1080`** i notebookovém rozlišení **`1440 × 900`**, následně kontrola modalu přehledu snímků (`O`), přepnutí motivů a řečnického pultu (`1440 × 820`):

- **Celkem stavů průchodu:** **22 stavů** (`16` snímků `S01`–`S16` + po `2` krocích `.frag` na `S07`, `S11`, `S12`; `S16` má `0` fragmentů a zobrazí se okamžitě celý).
- **Měřítko `--fit`:** na všech 16 snímcích (`S01` až `S16`) je `--fit = 1` v obou rozlišeních (`1920 × 1080` i `1440 × 900`) — žádné nouzové zmenšování písma.
- **Vizuální a geometrická kontrola snímku `S16` (`1920 × 1080`, `dark/blue`, `light/blue`, `dark/red`):**
  - Nadpis `<h2>` (*„Agent 365 mění rozmach agentů v provozní model“*): výška `75,2 px` (`50,2 px` na plátně `1280 × 720`) — čistě **1 řádek**, bez kolize české diakritiky (`ě`, `ů`).
  - Podtitul `.slide-lead` (*„Od pilota Karel k flotile: IQ dodává kontext, Agent 365 bezpečné řízení.“*): výška `47,3 px` (`31,5 px` na plátně) — čistě **1 řádek**, viditelně ukotvuje posun od jednoho pilota k řízení flotily přímo na snímku.
  - Tři karty pilířů (`Dohled / Observe`, `Správa / Govern`, `Zabezpečení / Secure`, zaoblení `var(--radius)`): shodná výška všech tří karet, vycentrované kruhové medailony s výrazným obrysem `var(--accent)` a 3 autorskými vektorovými `<svg>` piktogramy (okno se 3 sloupci u `Observe`, řídicí bloky s ozubeným kolem u `Govern`, pravidelný šestiúhelník se šikmým dvojitým průřezem `//` u `Secure`).
  - Spodní pás `.agent365-trust-bar` (*„Každý agent viditelný. Každý agent odpovědný. Každý agent připravený získat důvěru.“*): výška `88,5 px` (`59 px` na plátně), spodní hrana `821,5 px` z `1080 px` (`547,6 px` ze `720 px`) — čistě **1 řádek** s velkorysou spodní rezervou nad čítačem `16 / 16`.
  - Ověřena nepřítomnost nesouvisejících jmen `Carlos` / `Caldova` i portrétu z referenčního snímku.
- **Přehled snímků (`O`):** zobrazuje všech **16 položek (`1`–`16`)** včetně zvýrazněného `16 Agent 365 mění rozmach agentů v provozní model`.
- **Řečnický pult (`presenter-console.html`, `1440 × 820`):** všech **16 tlačítek** (`S01` až `S16 · Agent 365 (32:45–35:00)`) sedí na **1 řádku** (`wrappedButtons: []`), srovnávací tabulka `#l200-scope-details` se na `S16` automaticky rozbalí (`scopeOpenOnS16: true`) a v okně `32:00–35:00` navazuje `S15` (`32:00–32:45`) plynule na `S16` (`32:45–35:00`) včetně kompresního pravidla pro případ skluzu.

---

## 3. Poctivé vymezení rozsahu a známých omezení

- **Microsoft Agent 365 jako platformní závěr:** `Agent 365` je na `S16` i v řečnickém průvodci prezentován výhradně jako cílová celopodniková řídicí rovina pro flotilu agentů — nikoli jako součást nově nasazená nebo runtime-ověřená v demo tenantu `miq-demo`.
- **Žádné zásahy do cloudu ani referenčního `.PPTX`:** Nebyly měněny žádné prostředky v Azure / M365 / Fabricu ani spouštěny modelové běhy; referenční `Microsoft IQ - Customer Pitch Deck (L200).PPTX` zůstal nedotčen (`SHA-256: 1e5fbc0c6fba9cb0fa04f580be820c91034aea1bddb55f98343970d3aca01965`).
- **Navazující úkoly mimo tuto prezentaci:** `#17` (ověření `karel-v1` a `karel-v4` pod účtem Jany v Playgroundu bez consent výzev) bylo uzavřeno 14. 11. (starší texty v `README.md`/`docs/demo-runbook.md` na `main` pocházejí před uzavřením `#17`); `#14` (živý běh `demo_day` ze zastavené kapacity, drží `NEEDS-REVIEW`) a `#19` (záložní video nahrávky a finální generálka) zůstávají samostatnými otevřenými úkoly.
