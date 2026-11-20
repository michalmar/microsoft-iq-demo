### Nezávislý kritický audit návrhu Storyboard v6 (`21-simplified-live-first-storyboard-v1.md`)

Audit byl proveden v přísně read-only režimu (žádný soubor nebyl změněn ani vytvořen) křížovou kontrolou návrhu `presentations/microsoft-iq-demo/process/21-simplified-live-first-storyboard-v1.md` vůči:
- `docs/demo-runbook.md` a `src/miq_demo/scenario.toml` *(pozn.: v zadání uvedená cesta `config/scenario.toml` v repozitáři neexistuje, kanonický model scénáře leží v `src/miq_demo/scenario.toml`)*,
- `docs/evidence/issue-13-run12/` (`README.md`, `manual-adjudication-v1.json`, `v0-response.json`..`v3-response.json`),
- `docs/evidence/issue-13-run11/` (`README.md`, `manual-adjudication-v1.json`, `v4-response.json`),
- `presentations/microsoft-iq-demo/build_deck.py`, `assets/deck.js`, `assets/deck.css`, `presenter-console.html`, `presenter-guide.md`, `tests/test_presentation_deck.py` a `/Users/mimarusa/.copilot/skills/html-docs/assets/validate.js`.

**Celkové shrnutí:** Záměr revize (zjednodušení ze 17 na 12 snímků, důraz na primárně živé demo, zjednodušení mluvených rolí na Janu a Karla, 5 jasných BDM/TDM poselství a poctivý offline prohlížeč záznamů) míří správným směrem, ale návrh obsahuje **6 blokujících (`HIGH`) problémů**, které by při přímé implementaci rozbily věcnou shodu se scénářem, prozradily pointy před živým během, propustily interní identifikátory tenantu/Entra ID do HTML a způsobily selhání `validate.js` i `unittest`.

---

### Přehled zjištění

| ID | Závažnost | Dotčené snímky / komponenty | Stručný popis |
|---|---|---|---|
| `CR6-01` | **HIGH** | `S04`, `console`, `presenter-guide.md` | Smyšlený 35slovný „kanonický dotaz“ na `S04` neodpovídá `scenario.toml`, `demo-runbook.md` ani evidenci `Run 11/12` a dopředu prozrazuje osu řešení. |
| `CR6-02` | **HIGH** | `timing`, `S06`–`S10`, `console` | Časová matematika `30:00` odporuje primárně živému demu: cutoffy `v1` a `v2` (`240 s`) jsou kratší než reálná latence F8 (`294,2 s` a `287,6 s`), štítky oken jsou početně chybné (`4,5 min`, `7:00 min`) a na UI režii + výklad `S10` zbývá `15–20 s`. |
| `CR6-03` | **HIGH** | `S06`–`S10`, `timing`, `console` | Choreografie živého běhu prozrazuje pointu dříve, než živý agent (nebo záznam) odpoví: titulky `<h2>` a bloky `BDM` nemají `.frag`, ale harmonogram počítá s výkladem u snímku během čekání; `S06`/`S09` navíc míchají záznam do živého snímku. |
| `CR6-04` | **HIGH** | `backup-viewer` (`sanitize_evidence_text`, sekce 5.2) | Sanitizace vynechává 8 reálných citlivých vektorů v JSON evidenci (`AAMk…`, base64 SharePoint v `uid`, `%40unq.gbl.spaces`, Entra user/tenant GUIDy, `8:orgid:`, `dataagents/<uuid>`, `annotations`, `$skiptoken`) a neřeší ~50 KB scrapovaného webu třetích stran (`© Seznam.cz`) ani testovací šum v `work_iq.fetch`. |
| `CR6-05` | **HIGH** | `S04`, `S06`–`S11`, `validate.js` | Snímky `S04`, `S07`, `S09`, `S10` a `S11` v navrženém znění překračují tvrdý limit `validate.js` (`words <= 65`, `strict = true` → exit `1`, počítáno včetně `<svg><text>`, `<legend>` a tlačítek); `S04` navíc koliduje s šířkou `944 px` u `.slide--pathways-demo`. |
| `CR6-06` | **HIGH** | `backup-viewer`, `console`, `deck.js`, `validate.js` | Technické kolize v prohlížeči a buildu: externí `<a href="https://...">` z Markdownu shodí testy offline izolace, `BroadcastChannel` selhává na `file://` opaque originu, simultánní otevření čtečky krade fokus, `<img>` v `display:none` dialogu a `@media print` shodí `validate.js`, globální regexy v `bundle_standalone_html()` mohou poškodit obsah dialogu. |
| `CR6-07` | **MEDIUM** | `S07`, `S08`, `S09`, `S10` | Věcné chyby v textech snímků: *„dvacetidenní výpadek“* místo 21denního na `S07`, chybějící přechod `9 600 ks → 10 000 ks` (`NP-2026/118`) před `92 000 EUR`, označení *„nabídka“* místo předběžné kalkulace na `S09` a *„nákup se dělí“* místo varianty k ověření na `S10`. |
| `CR6-08` | **MEDIUM** | `S10`, `S04`–`S09` | Únik osobního jména `(Pavel)` přímo na snímek `S10` v rozporu s pravidlem „v hlavním příběhu pouze Jana, Karel a role“. |
| `CR6-09` | **MEDIUM** | `S01`, `S11`, `console`, `timing` | Nekompletní sjednocení `30:00` a `--date` napříč `README.md`, `demo-runbook.md` (pravidlo čistých vláken v T-10, neověřený detail portálu Traces a `mcp_list_tools` vs. `mcp_call`) a neměnnými daty záznamů. |
| `CR6-10` | **LOW** | `S06`–`S10`, `backup-viewer` | Nekonzistentní popisky tlačítek `Záznam v0`..`Záznam v3` vs. `BACKUP v4` v primárně živém demu a nespecifikované zacházení se značkami `【11:5†source】` ve verbatim textu `output[-1]`. |

---

### Detailní rozbor zjištění a akční doporučení

#### `CR6-01` · **HIGH** · Dotčeno: `S04`, `console`, `presenter-guide.md`
**Problém (Záměna kanonického dotazu za neexistující text):**
Na řádku 70 návrhu (`S04`) je jako *„nezměněný kanonický dotaz“* uveden 35slovný text:
> *„Připrav podklad na dnešní poradu vedení ve 14:00 k výpadku K-200: dopad na prosincové zakázky, srovnání náhradních dodavatelů včetně ceny v Kč, kdo to může schválit a jaké konkrétní kroky máme udělat ještě před poradou.“*

Tento dotaz v projektu neexistuje. Skutečný kanonický dotaz v `src/miq_demo/scenario.toml` (`question`), `docs/demo-runbook.md` (ř. 154), `tests/test_presentation_deck.py` (ř. 41) i ve všech pěti referenčních záznamech `v0-response.json`..`v4-response.json` zní (18 slov):
> **„Northwind posouvá dodávky K-200 o 3 týdny. Co mám udělat? Připrav mi doporučení na poradu vedení ve 14:00.“**

Smyšlený text (1) porušuje požadavek neměnit kanonický dotaz, (2) zneplatnil by porovnání živého běhu se záznamy `Run 12` / `Run 11` (které běžely na 18slovný dotaz), (3) shodil by unit test `DeckFactsDerivationTest` a (4) zbytečně dopředu napovídá publiku strukturu zjištění (*prosincové zakázky, cena v Kč, kdo schválí*), kterou má agent v demu teprve sám odvodit z kontextu.

**Doporučení:**
1. Na `S04`, v `presenter-console.html` (tlačítko `Zkopírovat dotaz`) i v `presenter-guide.md` brát dotaz výhradně z `facts.question` (`src/miq_demo/scenario.toml`), nikdy jej nepřepisovat ručně ve storyboardu ani v šabloně.
2. Výslovně v poznámce k `S04` uvést, že jméno `Northwind` se na `S04` objevuje pouze uvnitř doslovné citace kanonického dotazu, zatímco mluvený komentář a schéma pracují s rolí `DODAVATEL`.

---

#### `CR6-02` · **HIGH** · Dotčeno: `timing`, `S06`–`S10`, `console`, `presenter-guide.md`
**Problém (Časový rozpočet `30:00` popírá „primárně živé demo“ a obsahuje početní chyby):**
1. **Cutoffy `v1` a `v2` garantují pád do záznamu:** V sekci 2 startuje `v1` v `05:00` s cutoffem `09:00` (**`240 s` = 4:00 min**, nikoli *„4,5min cutoff“*, jak chybně tvrdí poznámka na ř. 36) a `v2` startuje v `09:30` s cutoffem `13:30` (**rovněž `240 s`**). Pozorovaná API latence na F8 v `Run 12` je ale **`294,2 s` (`4 min 54 s`)** pro `v1` a **`287,6 s` (`4 min 48 s`)** pro `v2` — a to ještě bez přepnutí záložky, vložení dotazu a vykreslení v Playgroundu (~10–20 s). Při dodržení navržených cutoffů tedy **oba stupně `v1` i `v2` při běžné odezvě F8 v živém demu 100% vyprší** a prezentace se uprostřed živé části de facto změní v přehrávání záznamů.
2. **Nulová rezerva u `v3` a chybně spočítané okno `v4`:** U `v3` (`14:00` → cutoff `18:00` = `240 s` vs. `229,7 s` API) zbývá `10,3 s` včetně vložení dotazu a přepnutí oken. U `v4` sekce 1.3 (ř. 19) nepravdivě tvrdí, že rozpočet dává stupni `v4` *„plných `7:00` min“* — ve skutečnosti od `18:30` do cutoffu `25:15` běží `6:45` (`405 s`) a mezi `25:15` a `25:30` zbývá **pouhých `15 s`** na přečtení klíčové odpovědi `karel-v4` v Playgroundu i celé projití vrcholného snímku `S10`!
3. **Celková sekvenční aritmetika:** Součet čistých API čekání je `44,9 + 294,2 + 287,6 + 229,7 + 361,4 = 1 217,8 s` (**`20 min 18 s`**). Úvod `S01`–`S05` (`3:30`) + závěr `S11`–`S12` s rezervou (`4:30`) zabírají **`8:00`**. Na 10 přepnutí oken, 5 odeslání dotazu, živé čtení 5 odpovědí v Playgroundu a projití 5 snímků `S06`–`S10` tak zbývá dohromady **`1 min 42 s` (`~20 s` na stupeň)**, což je na pódiu neproveditelné.

**Doporučení:**
Upravit harmonogram v sekci 2 tak, aby byl v `30:00` fyzicky proveditelný v živém režimu:
1. **Zkrátit rámcové bloky bez cloudu na `6:00` celkem:** `S01`–`S05` na `00:00–03:00` (`3:00`) a `S11`–`S12` + rezervu na `27:00–30:00` (`3:00`). Tím pro živé stupně `v0`–`v4` vznikne okno **`24:00` (`1 440 s`)** místo `22:00`.
2. **Povolit překryv spuštění dalšího stupně (pipelining mezi záložkami `Tab 2`..`Tab 6`) NEBO nastavit reálné cutoffy nad latenci F8:**
   - **Varianta A (čistě sekvenční s reálnými cutoffy v okně `03:00–27:00`):**
     - `v0`: `03:00–04:15` (cutoff `04:00` = `60 s` > `44,9 s`, `15 s` shrnutí `S06`),
     - `v1`: `04:15–09:55` (cutoff `09:25` = `310 s` > `294,2 s`, `30 s` shrnutí `S07`),
     - `v2`: `09:55–15:30` (cutoff `15:00` = `305 s` > `287,6 s`, `30 s` shrnutí `S08`),
     - `v3`: `15:30–20:00` (cutoff `19:30` = `240 s` > `229,7 s`, `30 s` shrnutí `S09`),
     - `v4`: `20:00–27:00` (cutoff `26:15` = `375 s` > `361,4 s`, **`45 s` na vyvrcholení `S10`**).
   - **Varianta B (ještě bezpečnější živý průchod — doporučeno uvést v `presenter-guide.md` jako primární jevištní techniku):** Jakmile `karel-v(N)` dopíše odpověď v `Tab (N+2)`, řečník nejprve v dalším připraveném panelu `Tab (N+3)` odešle dotaz do `karel-v(N+1)` (trvá ~5 s — vlákna v Playgroundu jsou nezávislá a jednorázový souběh dvou dotazů neruší stav předchozího panelu) a **během prvních 45–60 s běhu `v(N+1)`** v klidu dočte výsledek `v(N)` a ukáže syntézu na snímku `S(N)`. Tím ušetří ~3 minuty mrtvého času bez falšování živého běhu (s poznámkou, že před generálkou je vhodné ověřit propustnost Fabric F8 / případně dočasně zvednout SKU dle `demo-runbook.md`).
3. Opravit v textu storyboardu obě početní chyby (*„4,5min cutoff“* a *„plných 7:00 min“*), aby čísla v tabulce a textu seděla na sekundu přesně.

---

#### `CR6-03` · **HIGH** · Dotčeno: `S06`–`S10`, `timing`, `console`, `presenter-guide.md`
**Problém (Prozrazení pointy snímkem dříve, než živý agent odpoví, a míchání záznamu do živých snímků):**
1. **Okamžitý spoiler na projektoru:** Na všech pěti snímcích `S06`–`S10` je hlavní zjištění stupně vypsané **přímo v titulku `<h2>` a v horním bloku `BDM` bez třídy `.frag`** (`S06` a `S08` mají `0` `.frag`; `S07`, `S09` a `S10` skrývají pod `.frag` pouze technický `TDM`). Zároveň ale sekce 2 přiřazuje celé časové okno běhu snímkům `S07`–`S10` s pokyny *„Během čekání stručně představit Fabric IQ“*, *„Během běhu vysvětlit čtení firemních směrnic“*, *„Během běhu vysvětlit datovaný veřejný web“*, *„Během běhu projít kontext M365“*. Pokud řečník během čekání přepne projektor na `S07`..`S10`, publikum okamžitě uvidí `„Zásoby vydrží jen 5 dní.“ (3 000 ÷ 600)`, `„Nákup nad 2 miliony musí schválit finance.“`, `„Náš náhradní nákup je nad schvalovacím limitem.“` i `„Jeden dodavatel nestačí: 6 000 + 4 000.“` **4 až 6 minut předtím, než živý agent v Playgroundu dopíše odpověď (nebo než se otevře záložní záznam)**.
2. **Míchání záznamu do živého snímku:** `S06` (`TDM`) vypisuje přímo na hlavní snímek identifikátor verze a doslovnou citaci ze záznamu (`karel-v0:8 citace: „Nemám k dispozici…“`) a `S09` (`TDM`) uvádí historickou částku `2 242 960 Kč` z `11. 11. 2026`. V živém běhu ale LLM generuje mírně odlišnou formulaci a `karel-v3` načte aktuální kurz ČNB platný v den prezentace — nikoli `24,380 Kč/EUR`.

**Doporučení:**
1. **Zavést striktní choreografické pravidlo „Snímek `S(N)` je syntéza PO odpovědi, nikdy čekací obrazovka“:**
   - Během běhu `karel-v(N)` zůstává na projektoru buď **živé okno Foundry Playgroundu (`Tab 2`..`Tab 6`)** (diváci vidí reálné spuštění a indikátory volání nástrojů — což vizuálně potvrzuje živé demo), nebo předchozí snímek `S05` / `S(N-1)`.
   - Mluvený výklad během čekání v `presenter-console.html` a `presenter-guide.md` smí popisovat pouze *jaký zdroj kontextu jsme právě připojili* (tabulky skladu a zakázek / smlouvy a směrnice / web ČNB a dopravy / pošta a Teams pod OBO Jany), s explicitním `guardrail`: **neříkat žádné číslo ani závěr, dokud agent v Playgroundu nedokončí odpověď (nebo dokud neotevřete označený záložní záznam)**.
   - Teprve po ukázání živé odpovědi (nebo záložního záznamu po cutoffu) přepne řečník na `S(N)` jako čisté 20–30s manažersko-technické shrnutí (`BDM` + `TDM` + `Co přibylo / Splnění`).
2. Na `S06` ponechat na snímku obecný princip (`0 volání nástrojů — model vidí pouze text dotazu`) a doslovnou citaci `karel-v0:8` buď označit štítkem *(ukázka z referenčního běhu)*, nebo ji nechat v `Záznamu v0`. Na `S09` uvést v `TDM` primárně matematickou hranici (`92 000 EUR > 2 mil. Kč už od kurzu 21,74 Kč/EUR`) a historický přepočet zřetelně oddělit závorkou `(referenční běh s kurzem ČNB z 11. 11. 2026: 24,380 → 2 242 960 Kč)`.

---

#### `CR6-04` · **HIGH** · Dotčeno: `backup-viewer` (`sanitize_evidence_text`, sekce 5.2, unit testy)
**Problém (8 nepokrytých úniků citlivých identifikátorů + ~50 KB scrapovaného cizího webu v `v1`–`v4-response.json`):**
Přímá kontrola souborů `docs/evidence/issue-13-run12/v1..v3-response.json` a `docs/evidence/issue-13-run11/v4-response.json` ukázala, že navržený seznam 7 vzorů v sekci 5.2 **nepokrývá tyto reálně přítomné řetězce**:
1. **`AAMk…` ID zpráv/událostí v Graphu** (`v4` položka `output[7]` obsahuje 2× `AAMkAGVjNmJjMTUy...`, nikoli jen `AQMk…`; obojí v base64 kóduje GUID schránky).
2. **Base64-kódovaný interní SharePoint host + GUIDy webu/site + drive ID uvnitř pole `uid` ve `foundry_iq`** (`v2`, `v3`, `v4` obsahují každý 10× řetězec `52aa94259c64_bW5nZW52bWNhcDM3MjM0OC5zaGFyZXBvaW50LmNvbS...`, který po base64 dekódování přímo obsahuje `mngenvmcap372348.sharepoint.com,<site-guid>,<web-guid>::b!J-NLDg0V...`).
3. **URL-kódovaná Teams vlákna** (`19%3Ae1106a9a-...%40unq.gbl.spaces` v `@odata.context` ve `v4` `output[7]`, která neprojdou přes doslovný vzor `@unq.gbl.spaces`).
4. **Entra ID Object GUIDy uživatelů a Tenant GUID** v Graph odpovědích (`users('e1106a9a-967b-45cd-b135-4412e250a13c')`, `/users/e51e18c5-32f5-47f4-af02-a585760c169b/mailboxSettings`, `/users/b85b963f-b28f-4b59-9aba-eb633119c7b2/...`, `8:orgid:e51e18c5-...` a `"tenantId": "a7b1484c-f66a-496a-b1cf-35631a50396c"`).
5. **Samotný slug tenantu `mngenvmcap372348`** (mimo e-maily, např. v chybových hláškách `users/martina.horakova@mngenvmcap372348.onmicrosoft.com/mailboxSettings` nebo SharePoint doménách) a **Fabric `dataagents/<uuid>`** (`dataagents/8ec5951c-7245-4165-99e4-a9317bdcce86` ve `v1`–`v4`, nejen `workspaces/<uuid>`).
6. **Graph `$skiptoken=...` a `requestId` UUID** ve `v4` `output[6, 7, 10, 11]`.
7. **Pole `output[-1].content[0].annotations`**, které ve `v2`–`v4` nese `file:///drives/b!J-NLDg0V8ECj.../root:/03-smernice-nouzove-nakupy.docx`.
8. **Objem a autorskoprávní riziko surových `mcp_call.output`:** Ve `v4` obsahují položky `web.web` (`output[5, 12, 14]`) dohromady **přes 50 KB plných textů cizích webů vč. reklam a copyrightu** (`© Seznam.cz`, `pocasicesko.cz`, `livetrafik.com`), a `work_iq.fetch` (`output[6, 7]`) obsahuje **7 opakovaných testovacích pozvánek `Porada vedení` / `Canceled: Porada vedení`** z 10.–11. 11. a systémové XML `<addmember>`. Vložení surových JSON výstupů `mcp_call` do sledovaného HTML souboru by nafouklo balíček, znepřehlednilo čtení na pódiu a zaneslo do repozitáře cizí webový text.

**Doporučení:**
1. **V sekci 2 záznamu („Přehled volaných nástrojů a zdrojů“) nevkládat surové `mcp_call.output` bloby**, ale deterministicky extrahovat strukturovaný souhrn každého volání: `server_label`, `name`, sanitizovaný dotaz/cíl (např. logický název dokumentu `03-smernice-nouzove-nakupy.docx`, veřejnou doménu `cnb.cz`, typ entity `Teams chat / e-mail / kalendář`), stav volání (včetně poctivého uvedení chyby `[AuthLiveCrawlTypeForbidden]` u `v3` `output[9]` a `Access denied` u `automaticRepliesSetting` ve `v4` `output[11]`) — bez vkládání cizích scrapovaných stránek a bez base64 `uid` / `$skiptoken`.
2. **Rozšířit `sanitize_evidence_text()` + negativní unit testy** na všechny výše uvedené vzory:
   - jakýkoli výskyt `mngenvmcap\w*` a base64 prefixu `bW5nZW52[A-Za-z0-9+/=_-]+`,
   - `(?:AQMk|AAMk)[A-Za-z0-9+/=_-]+={0,2}`,
   - `19:(?:%[0-9A-Fa-f]{2}|[A-Za-z0-9._-])+?(?:@|%40)unq\.gbl\.spaces`,
   - `(?:/drives/|::)b![A-Za-z0-9_-]+`,
   - `(?:workspaces|dataagents|users)/[0-9a-fA-F-]{36}`, `users\(['"\\u0027]+[0-9a-fA-F-]{36}['"\\u0027]+\)`, `8:orgid:[0-9a-fA-F-]+`, `"tenantId"\s*:\s*"[0-9a-fA-F-]{36}"`,
   - `srch-[a-z0-9-]+`, `skiptoken=[A-Za-z0-9%+/=_-]+`, `api\.microsoft\.ai/(?:ck|ping)/[^\s"')]+`.
3. V unit testu kontrolovat jak vygenerované HTML (`karel-microsoft-iq-prezentace.html`, `zaznamy-vysledku.html`, `presenter-console.html`), tak dekódování podezřelých base64 tokenů delších než 40 znaků, že po dekódování neobsahují `mngenvmcap` ani `sharepoint.com`.

---

#### `CR6-05` · **HIGH** · Dotčeno: `S04`, `S06`–`S11`, `validate.js`, `tests/test_presentation_deck.py`
**Problém (Překročení tvrdého limitu `<= 65 slov` ve `validate.js` a prostorová kolize na `S04`):**
Skript `/Users/mimarusa/.copilot/skills/html-docs/assets/validate.js` (ř. 299–300) počítá slova na každém snímku přes `(await current.textContent()).trim().split(/\s+/).filter(Boolean).length` a vynucuje `words <= 65` s příznakem `strict = true` (**při 66 slovech vrací exit code `1`**). Stejný limit hlídá `SlideExtractor` v `tests/test_presentation_deck.py` (ř. 174). Do `textContent()` se přitom započítávají **všechny textové uzly uvnitř `<section class="slide">`**, tedy: eyebrow, `<h2>`, `<legend>`, veškeré `<text>` prvky v inline `<svg>`, nadpisy bloků (`BDM`, `TDM`, `Co přibylo`, `Splnění`), poznámky pod čarou i text tlačítka (`Záznam v0`, `BACKUP v4 (živě primární)`).

Součet slov navržených textů v sekci 3 vychází:
- **`S04`:** `~90 slov` (i po opravě kanonického dotazu na 18 slov: eyebrow 11 + titulek 7 + 2 věty úvodu 30 + návěští 4 + kanonický dotaz 18 + popisky v SVG diagramu 20 = **90 slov**), navíc v rozvržení `.slide--pathways-demo` je kvůli pravé grafice Ignite Pathways šířka omezena na `max-width: 944px` (`build_deck.py` ř. 712), takže pravý sloupec má jen `~440 px` a vodorovný 3uzlový řetězec s odbočkami v něm bude nečitelně stlačený.
- **`S06`:** `~63–69 slov` (na hraně / přes limit podle návěští karet).
- **`S07`:** `~75–82 slov` (texty + popisky horizontálního SVG pruhu).
- **`S09`:** `~78–83 slov`.
- **`S10`:** `~100–108 slov` (BDM + TDM + Check + volitelný bonus řádek + SVG popisky + tlačítko).
- **`S11`:** `~75–82 slov` (5 řádků shrnutí + 4 konektory se způsoby ověření).

**Doporučení:**
1. **Rozdělit nebo radikálně zhustit `S04` (max. `55–60 slov` celkem):**
   - Zkrátit úvod na 2 úderné věty do ~16 slov (*„Dodavatel hlásí požár a výpadek dílu K-200 na 21 dní. Jana ve 14:00 rozhodne, Karel chystá podklady.“*), eyebrow na 4 slova (`Případ Karel · 26. 11. 2026`), titulek na 5 slov (`Výpadek dodavatele před poradou ve 14:00`), kanonický dotaz (18 slov) a v inline SVG použít stručné štítky (`Dodavatel −21 d` → `Naše výroba` → `Zákazník`, `Náhrada A / B` = ~10 slov) → součet **~55 slov** s bezpečnou резервou pod 65.
   - Aby měl vodorovný diagram dostatek šířky, buď u `S04` nepoužívat úzký dvousloupcový `.slide--pathways-demo` (`944 px`), ale standardní `.slide` se šířkou `1 136 px` (nahoře plnošířkový čitelný SVG tok `DODAVATEL → NAŠE VÝROBA → ZÁKAZNÍK` s větvemi `Náhradní dodavatel A / B`, dole 2 věty + kanonický dotaz), nebo diagram v pravém sloupci orientovat **svisle shora dolů**.
2. **Na snímcích `S06`–`S11` hlídat strop `≤ 58 slov` na snímek:**
   - Nepřidávat nadbytečná textová návěští typu `Obchodní dopad (BDM):` / `Technický detail (TDM):` jako dlouhé věty (použít 1slovné štítky `Dopad` · `Zdroj` · `Přibylo` / `Splnění`).
   - Na `S10` přesunout „volitelný bonus“ (zastoupení ve financích + 3 návrhy textů) do `presenter-console.html` / `presenter-guide.md` (nebo do 4slovného štítku v `TDM`: `0 zápisů · 3 návrhy v textu`), jinak `S10` nikdy neprojde limitem 65 slov.
   - Na `S11` zkrátit každou z 5 položek `v0`–`v4` na 4–5 slov a 4 konektory vypsat kompaktními pilulkami (`Fabric + Work: OBO` · `Foundry: MI` · `Web: Keyed MCP` · `Foundry Traces`).

---

#### `CR6-06` · **HIGH** · Dotčeno: `backup-viewer`, `console`, `deck.js`, `validate.js`, `build_deck.py`
**Problém (6 technických a runtime pastí v `<dialog>`, `BroadcastChannel` a bundlování):**
1. **Externí `https://` odkazy ve verbatim textu `v3`/`v4` shodí testy a ohrozí pódium:** Ve `v3` a `v4` obsahuje `output[-1]` odkazy `https://www.cnb.cz/...`, `https://www.tudyne.cz/...` a `https://vystrahy-cr.chmi.cz/`. Pokud převod Markdownu do `<dialog id="ig-backup-dialog">` vytvoří `<a href="https://...">`, okamžitě selže test `tests/test_presentation_deck.py` (ř. 346: `re.findall(r'(?:href|src)=["\']https?://', standalone) == []`) a náhodné kliknutí na odkaz bez internetu odvede prohlížeč pryč z prezentace.
2. **`BroadcastChannel` na `file://` selhává a duální akce krade fokus:** Dokumentace prezentace (`README.md`) počítá s přímým otevřením souborů přes `file://`. Podle specifikace HTML má každý `file://` dokument neprůhledný origin `"null"` — v moderních prohlížečích (Chromium s izolací `file://` originů, Safari/WebKit) proto dvě samostatně otevřená `file://` okna buď nesdílejí `BroadcastChannel`, nebo vyhodí `SecurityError`. Navíc sekce 5.3 (ř. 158) navrhuje, aby kliknutí v `presenter-console.html` otevřelo záznam *„přes `BroadcastChannel` i v offline čtečce `zaznamy-vysledku.html#vX`“* — současné otevření `zaznamy-vysledku.html` by otevřelo nový panel a ukradlo fokus během vystoupení.
3. **Pořadí skriptů, neviditelný `.deck-controls` a zamrznutí fokusu v `deck.js`:**
   - `deck.js` vytváří `.deck-controls` dynamicky při svém běhu; pokud se `backup-records.js` spustí před `deck.js`, `.deck-controls` ještě neexistuje.
   - `.deck-controls` má v `deck.css` (ř. 327) v klidu `opacity: 0.16` a už nyní obsahuje 8 tlačítek. Přidání devátého širokého tlačítka dovnitř `.deck-controls` je při stresu na pódiu téměř neviditelné, na užších oknech přeteče a bez zavolání `blur()` uzamkne `:focus-within` celou lištu na `opacity: 1`.
   - Po zavření `<dialog id="ig-backup-dialog">` klávesou `Esc` nevrátí `deck.js` fokus na aktivní snímek (`.slide[data-current]`), pokud to explicitně neobslouží `close` listener v `backup-records.js`.
4. **Kolize `<dialog>` s `validate.js` (`all images resolve`, `unique ids`, `@media print`):**
   - `validate.js` (ř. 394) kontroluje *všechny* `document.images` v DOMu podmínkou `img.width > 0 && img.height > 0`. Obrázek `<img>` uvnitř zavřeného `<dialog>` (`display: none`) může v Chromiu vrátit `width === 0` a shodit validaci.
   - `validate.js` (ř. 382) kontroluje globální unikátnost všech `[id]` v celém dokumentu — vygenerované nadpisy z Markdownu (`### 1. Situace` ve `v1`–`v4`) nesmějí dostat duplicitní `id` napříč pěti záznamy.
   - Při tisku do PDF (`@media print` / `html[data-print="slides"]`) musí mít `#ig-backup-dialog` pravidlo `display: none !important;` a před `window.print()` se musí zavřít, jinak poruší `PDF page count (12)` ve `validate.js`.
5. **Globální regulární výrazy v `bundle_standalone_html()` (`build_deck.py` ř. 2588–2600):** Funkce přepisuje `href="..."`, `src="..."` a `url(...)` v celém HTML řetězci včetně `<script>` a obsahu `<dialog>`. Pokud by se v textu odpovědi objevil řetězec připomínající lokální cestu s příponou `.png`/`.svg`, `to_data_uri()` vyhodí `FileNotFoundError`.
6. **Validace `zaznamy-vysledku.html`:** Sekce 6 zmiňuje `validate.js` pouze pro hlavní deck, nikoli ověření, že samostatná čtečka `zaznamy-vysledku.html` je rovněž 100% offline a bez chyb.

**Doporučení:**
1. **Žádné externí `<a href="https://...">` v `#ig-backup-dialog` ani v `zaznamy-vysledku.html`:** Ve verbatim odpovědích vykreslovat URL adresy jako neklikatelný text / `<code class="ig-evidence-url">` (text zůstane 100% věrný originálu na znak přesně, ale nevznikne externí `href`).
2. **Umístění a fokus záložního tlačítka v decku:**
   - Tlačítko `Záložní záznam v0`..`v3` / `BACKUP v4 (živě primární)` umístit přímo do spodní lišty snímků `S06`–`S10` vedle `.demo-cue` (nikoli do poloprůhledné horní lišty `.deck-controls`), s `@media print { display: none !important; }`.
   - `assets/backup-records.js` načítat v `source.html` **až za `assets/deck.js`**, v `close` události `#ig-backup-dialog` volat `currentSlide.focus({ preventScroll: true })`, klávesu `B`/`b` ignorovat při modifikátorech (`Ctrl`/`Meta`/`Alt`) i při otevřeném `dialog.deck-index[open]` a umožnit opětovným `B` nebo `Esc` modal zavřít.
   - Uvnitř `#ig-backup-dialog` nepoužívat `<img>` ani `<h1>`, automatické `id` nadpisů v Markdownu buď negenerovat, nebo prefixovat `ig-rec-v0-…`, a v `@media print` vynutit `#ig-backup-dialog { display: none !important; }`.
3. **Bezpečné propojení `presenter-console.html` na `file://`:**
   - Zabalit `new BroadcastChannel(...)` do `try / catch` (aby případná `SecurityError` na `file://` nikdy neshodila časovač ani navigaci v konzoli).
   - Přidat do `presenter-console.html` tlačítko `Otevřít okno prezentace` (`const deckWin = window.open("karel-microsoft-iq-prezentace.html", "miq-deck")`) s komunikací přes `deckWin.postMessage(...)` jako spolehlivou primární cestou fungující i na `file://` (a `BroadcastChannel` nechat jako doplněk pro HTTP server), včetně stavového indikátoru `Propojeno s prezentací / Samostatný režim`.
   - Rozdělit akce v konzoli na dvě samostatná tlačítka: `Promítnout v prezentaci` vs. `Zobrazit záznam zde v konzoli` (inline `<details>` / `<dialog>` přímo v `presenter-console.html` nebo volitelný odkaz na `zaznamy-vysledku.html#vX`), aby jedno kliknutí neotvíralo nechtěný nový panel.
4. Omezit `replace_media_attr` a `replace_css_url` v `bundle_standalone_html()` pouze na skutečné lokální assety existující v `DECK_DIR` (`if not media_file.is_file(): return match.group(0)`) a přidat testy offline čistoty i na `zaznamy-vysledku.html`.

---

#### `CR6-07` · **MEDIUM** · Dotčeno: `S07`, `S08`, `S09`, `S10`
**Problém (4 věcné nepřesnosti a chybějící logický můstek v textech snímků):**
1. **Chybná délka výpadku na `S07` (ř. 92):** Návrh uvádí *„dvacetidenní výpadek nepokryjeme“*. Výpadek v `src/miq_demo/scenario.toml` (`delay_days = 21`), na `S04` (`−21 dnů`) i ve všech odpovědích `v1`–`v4` je **21denní (třítýdenní)**, nikoli 20denní (`(21 − 5) × 600 = 9 600 ks`; při 20 dnech by chybělo `9 000 ks`).
2. **Chybějící přechod `9 600 ks → 10 000 ks` (`NP-2026/118`) mezi `S07` a `S09`/`S10`:** Na `S07` je uvedeno manko `9 600 ks`, na `S08` se nemluví o množství vůbec a na `S09`/`S10` se náhle objeví `92 000 EUR` (`10 000 × 9,20 EUR`) a dělení `6 000 + 4 000 ks` (`= 10 000 ks`). Bez krátké zmínky na `S08` (`TDM`), že nákupní požadavek `NP-2026/118` z dokumentů stanoví dávku **`10 000 ks`** (včetně provozní rezervy `400 ks`), nedává součet `10 000 ks` pozornému divákovi smysl.
3. **Nepřesný pojem *„Předběžná EUR nabídka“* na `S09` (ř. 108):** Ve stupních `v2` a `v3` firma **nemá nabídku od dodavatele** — má pouze orientační jednotkovou cenu `9,20 EUR/ks` v interním *Registru kvalifikovaných dodavatelů* vynásobenou požadavkem `NP-2026/118` (`10 000 ks`), bez potvrzené kapacity, termínu a dopravy (`v2` ř. 64 i `v3` ř. 70 výslovně ukládají nákupčímu závaznou nabídku teprve vyžádat).
4. **Příliš definitivní formulace na `S10` (ř. 114):** Formulace *„nákup se dělí na `6 000 ks + 4 000 ks`“* zní jako hotová objednávka, ačkoliv `v4` (ř. 7 a 91) výslovně doporučuje kombinaci *prověřit* a nepotvrzovat ji bez závazných termínů, ceny dopravy, schválení a předchozího písemného souhlasu zákazníka u druhého zdroje.

**Doporučení:**
1. Na `S07` opravit *„dvacetidenní“* na **„třítýdenní (21denní) výpadek“**.
2. Na `S08` do `TDM` stručně doplnit `NP-2026/118 (dávka 10 000 ks → 92 000 EUR u 1. náhrady)`, čímž se čistě propojí `9 600 ks` (`v1`) s `92 000 EUR` (`v3`) a `6 000 + 4 000 ks` (`v4`).
3. Na `S09` nahradit slovo *„nabídka“* slovem **„předběžná kalkulace / varianta `92 000 EUR`“** a na `S10` psát **„plán se mění na kombinaci `6 000 + 4 000 ks` (`94 400 EUR`) k ověření“**.

---

#### `CR6-08` · **MEDIUM** · Dotčeno: `S10`, `S04`–`S09`
**Problém (Únik dalšího osobního jména na hlavní snímek `S10`):**
Pravidlo revize i samotná sekce 3 (ř. 46) stanoví, že hlavní vyprávění na snímcích jmenuje **pouze Janu a Karla** a u ostatních aktérů používá výhradně role (`dodavatel`, `naše výroba`, `zákazník`, `nákupčí`, `finance`), zatímco skutečná jména osob a firem zůstávají pravdivě v kanonickém dotazu a v odpovědích/záznamech. Na řádku 117 (`S10`) ale návrh přímo na snímek vypisuje *„zastoupení financí (Pavel)“*.

**Doporučení:**
Na hlavních snímcích `S04`–`S11` striktně udržet jmenný slovník `{Jana, Karel}` + role (`zástup ve financích`, `nákupčí`, `zákazník`, `první / druhý náhradní dodavatel`; a v kanonickém dotazu na `S04` ponechat `Northwind` jako součást neměnného citátu). V `tests/test_presentation_deck.py` přidat čitelnou kontrolu nad textem hlavních snímků `<section class="slide">`, že neobsahují `Lukáš`, `Martina`, `Pavel`, `Klaus`, `Kučera` (zatímco v `#ig-backup-dialog`, `zaznamy-vysledku.html` a `presenter-console.html` tato jména pravdivě zůstávají).

---

#### `CR6-09` · **MEDIUM** · Dotčeno: `S01`, `S11`, `backup-viewer`, `console`, `timing`
**Problém (Nesoulad s `demo-runbook.md`, chybějící aktualizace `README.md` a střet `--date` s daty záznamů):**
1. **Provozní pojistky z `docs/demo-runbook.md` chybějí ve storyboardu:**
   - Runbook (ř. 72 a 129) zakazuje vydávat předehřáté vlákno z T-60 v Playgroundu za živý běh a nařizuje před vstupem na pódium nechat v `Tab 2`..`Tab 6` **prázdná vlákna**.
   - Runbook (ř. 55 a 211) výslovně upozorňuje, že přesné rozbalení detailů v portálu **Microsoft Foundry Traces** není před generálkou ověřené a že položka `mcp_list_tools` v Traces znamená pouze načtení katalogu nástrojů, nikoli reálné volání (`mcp_call`). Sekce 2 (`25:30–27:30`) i `S11` tuto pojistku zmiňují zjednodušeně bez varování `mcp_list_tools` vs. `mcp_call` a bez připomenutí, že `foundry_iq` v tomto demu běží pod sdílenou `ProjectManagedIdentity` (nikoli OBO tokenem Jany).
2. **`presentations/microsoft-iq-demo/README.md` chybí v seznamu výstupů (sekce 5.3 / 6):** Stávající `README.md` popisuje 17 snímků a 35 minut; bez jeho aktualizace bude průvodní dokumentace balíčku v rozporu s novým 12snímkovým `30:00` deckem a novým souborem `zaznamy-vysledku.html`. Zároveň je třeba v `presenter-guide.md` jednou větou vysvětlit vztah ke 35minutovému provoznímu `docs/demo-runbook.md` (5 minut úspory vzniká zhuštěním snímků z 17 na 12 bez zásahu do provozních T-60/T-10 pravidel).
3. **Parametr `build_deck.py --date` vs. neměnná historická evidence:** Existující test `test_rendered_slides_shift_dates_with_demo_date` ověřuje, že `build_deck.py --date YYYY-MM-DD` posune datum akce a scénáře na snímcích (výchozí `26. 11. 2026`). Naproti tomu záznamy v `#ig-backup-dialog` a `zaznamy-vysledku.html` mají **pevné historické datum pořízení `12. 11. 2026`**, pevné datum kurzu ČNB `11. 11. 2026` a v textu odpovědí pevné datum tehdy naseedovaného scénáře (`26. 11. 2026`). Pokud by test `--date 2026-12-03` kontroloval `assertNotIn("26. 11. 2026", html)` nad celým HTML souborem včetně vloženého `#ig-backup-dialog`, test spadne; a naopak přepsání dat uvnitř záznamu by zfalšovalo evidenci.

**Doporučení:**
1. Přenést do `presenter-guide.md` a `presenter-console.html` obě provozní pojistky z `docs/demo-runbook.md`: (a) čistá vlákna v `Tab 2`..`Tab 6` v T-10, (b) u `S11` rozlišení `mcp_list_tools` (katalog) vs. `mcp_call` (volání), `ProjectManagedIdentity` u `foundry_iq` a fallback na schéma na `S11` / záznam `v4`, pokud je portál Traces pomalý.
2. Zařadit `presentations/microsoft-iq-demo/README.md` mezi aktualizované výstupy v sekci 5.3.
3. V hlavičce každého záznamu uvádět obě neměnná data: *„Pořízeno: 12. 11. 2026 · Naseedované datum scénáře v záznamu: 26. 11. 2026 · Kurz ČNB v záznamu (v3/v4): 11. 11. 2026“* a v testu posunu `--date` ověřovat posun pouze nad `<section class="slide">`, zatímco neměnnost záznamů ověřit samostatným testem.

---

#### `CR6-10` · **LOW** · Dotčeno: `S06`–`S10`, `backup-viewer`
**Problém (Nekonzistence označení tlačítek `Záznam v0`..`v3` vs. `BACKUP v4` a interní značky `【…†source】`):**
1. Pokud je **celé demo `v0`–`v4` primárně živé** (sekce 1.2), nápisy tlačítek `Záznam v0`..`Záznam v3` na hlavních snímcích `S06`–`S09` vypadají jako primární výstup ke kliknutí, zatímco pouze na `S10` je tlačítko označeno `BACKUP v4 (živě primární)`.
2. Surové texty `output[-1]` ve `v2`, `v3` a `v4` obsahují citační tokeny Responses API typu `【11:5†source】` a `【8:9†Nákupní požadavek č. NP-2026/118】`. Sekce 5.2 požaduje *„100% věrný originál ze souboru `v*-response.json`“*, ale neříká, jak mají být tyto tokeny zobrazeny, aby nepůsobily na plátně jako rozbité kódování.

**Doporučení:**
1. Sjednotit pojmenování spouštěčů na snímcích tak, aby u všech stupňů bylo zřejmé, že primární je živý běh, a u `v4` zůstalo výslovné slovo `BACKUP`: např. `Záložní záznam v0`..`Záložní záznam v3` a `BACKUP v4 (primárně živě)`.
2. Ve verbatim bloku záznamu ponechat text `output[-1]` znakově beze změny a tokeny `【…】` pouze vizuálně ztlumit jemným monospaced štítkem (`<span class="ig-api-cite">…</span>`) s krátkou vysvětlivkou v záhlaví sekce 3 (*„Značky `【…】` jsou původní citační odkazy vrácené rozhraním Foundry Responses API“*).