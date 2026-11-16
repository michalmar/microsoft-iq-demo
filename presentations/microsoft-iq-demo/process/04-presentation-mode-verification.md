# Koncové ověření celé prezentace v prezentačním režimu (`04-presentation-mode-verification.md`)

- **Ověřovaný výstup:** `presentations/microsoft-iq-demo/karel-microsoft-iq-prezentace.html` (samonosný single-file HTML5 deck), `karel-microsoft-iq-prezentace.source.html` (zdroj s oddělenými `assets/`), `presenter-guide.md` a `presenter-console.html` (řečnický pult)
- **Referenční podklad:** upravený storyboard [`03-storyboard-v2-and-dispositions.md`](03-storyboard-v2-and-dispositions.md) + kanonický model `src/miq_demo/scenario.toml` + `docs/demo-runbook.md`
- **Prostředí ověření:** lokální prohlížeč Chromium (`Playwright Chromium 1248`, macOS arm64) přes protokol `file://` v plně offline režimu (`context.setOffline(true)`)

---

## 1. Shrnutí automatizovaných a vizuálních kontrol

1. **Izolovaný test samonosnosti (`single-file offline`):**
   Soubor `karel-microsoft-iq-prezentace.html` (`106,7 KB`) byl zkopírován do izolovaného adresáře `/tmp/miq-isolated/` **bez** složky `assets/` a otevřen v offline režimu přes `file://`.
   - Výsledek `validate.js` v projekčním rozlišení **`1920 × 1080`** i referenčním **`1440 × 900`**: **`1292 / 1292` kontrol `PASS`** (0 síťových požadavků, 0 chyb v konzoli, všech 8 kombinací `light/dark × blue/red/green/yellow`, zpětná kompatibilita `orange`, `prefers-reduced-motion: reduce`, čitelnost bez JavaScriptu, tiskových 13 stran `@media print`).
2. **Test menšího projekčního/notebookového okna (`1440 × 820`):**
   - Kontrola vykreslení všech 13 snímků v `1440 × 820`: **0 horizontálních i vertikálních přeteků** (`scrollHeight <= clientHeight + 1`), žádný snímek neklesl pod koeficient čitelnosti `--fit >= 0.85`.
3. **Interakce, navigace a krokování v prezentačním režimu:**
   - Ověřeno krokování klávesami `→` / `←` a `PageDown` / `PageUp` na snímcích s postupným odhalením `.frag` (`S05`: 2 kroky, `S09`: 2 kroky, `S10`: 2 kroky — celkem 6 kroků v celé prezentaci), přepínač `Animations` (`klávesa A`, `aria-pressed`), přehled snímků klávesou `O` (`dialog.deck-index`), přepínač `[data-action="toggle-theme"]` (`Dark` / `Light`) a 13stránkový `@media print` rozvrh (`PDF`).
   - Ověřen doprovodný `presenter-console.html` (`file://` offline): přepínání poznámek `S01`–`S13`, 35minutový časovač, tlačítko kopírování kanonické otázky a zobrazení povinné záložní věty.
4. **Jednotkové testy datové návaznosti a hranic kontextu (`tests/test_presentation_deck.py` + celá sada repozitáře):**
   - `tests/test_presentation_deck.py` — **4/4 `OK`**; celá testovací sada repozitáře `PYTHONPATH=src python3 -m unittest` — **592/592 `OK`**; `python3 -m miq_demo.validate` — **58 faktů a dokumenty `OK`** (kontrolují shodu čísel i posun dat při změně `--date` / `DEMO_DATE`, max. 65 slov na snímek, zákaz symbolu `€` ve prospěch `EUR`, explicitní kurzy `24,380 Kč/EUR` a `21,19 Kč/EUR`, rozdělení `v2` na `S06`+`S07`, plný `Cutoff 30:00` pro `karel-v4`, identitní štítky na `S12` a nulový únik budoucích zjištění mezi stupni `v0` → `v4`).

---

## 2. Kusovní průchod všech 13 snímků (`S01`–`S13`) proti storyboardu `v2` a 35min plánu (`docs/demo-runbook.md`)

| ID | Časové okno (`runbook`) | Rozvržení a vizuální prvek | Kroky `.frag` | Přechod do živého dema / akce | Vizuální kontrola (`1920×1080` Dark + Light) |
|---|---|---|---:|---|---|
| `S01` | `00:00–01:15` | `composition--hero` + `scene-s01-zlin-halt.svg` + kanonický dotaz v `.callout--verdict` (`Komentovaná ukázka (35 min)`) | 0 | Otevření scény na Tab 1 | Čitelné z dálky, česká diakritika v `<h1>` ostrá v Dark i Light režimu, bez přeteku |
| `S02` | `01:15–02:30` | `composition--split` + 3 kroky závislosti + `scene-s02-k200-chain.svg` (`K-200 → CM-100 → Fabrikam`) | 0 | Vysvětlení výpadku `21 dní` | Všechny uzly ilustrace i hodiny `14:00` čistě uvnitř rámu, nulový únik čísel skladu |
| `S03` | `02:30–04:00` | Vstupní lišta identity Jany Králové + stupňovitý SVG diagram `karel-v0` až `karel-v4` (`maily, Teams, kalendář`) | 0 | Kopírování dotazu → **Tab 2 (`karel-v0`)** | Jasná hierarchie 5 sloupců, čitelné popisky i spodní lišta `DEMO: karel-v0` |
| `S04` | `04:00–06:00` | `composition--split` + citace poctivého přiznání slepoty z `Run 12` + `composition-media--diagonal` (`scene-s04-blind-cockpit.svg`) | 0 | Po `v0` (`~44,9 s`) přepnutí na **Tab 3 (`karel-v1`)** | Citace i odrážky čitelné bez přeteku; všech 4 odpojených datových trezorů čistě uvnitř kosého ořezu |
| `S05` | `06:00–12:00` | Horizontální sloupcový SVG graf 6 ohrožených zakázek (`21,62M Kč`, zvýrazněna `#4711 = 8,90M`) + 2 karty v `EUR` | 2 | Po `v1` (`~294,2 s`) → **Tab 4 (`karel-v2`)** | Jasně rozlišeno *ohrožené zakázky (nikoli ztráta)* a manko `9 600 ks` (ne `10 000 ks`) |
| `S06` | `12:00–15:00` | `v2` (1/2): SVG časová osa lhůt `25.11. 22:14 → 26.11. 22:14 (24h) → 27.11. 22:14 (48h)` + 2 karty pokuty `#4711` | 0 | První polovina čekání na `karel-v2` | Čitelné penále výhradně pro `#4711` (`44 500 Kč/den`, strop `890 000 Kč`, nikoli `21,62M`) |
| `S07` | `15:00–18:00` | `v2` (2/2): SVG rozklad dávky `9 600 + 400 = 10 000 ks` (`NP-2026/118`, `92 000 EUR`) + 2 karty (`SM-NAK-07` `> 2M Kč`, souhlas Fabrikamu pro Litware) | 0 | Po `v2` (`~287,6 s`) → **Tab 5 (`karel-v3`)** | Vzdušné vysvětlení rozdílu `9 600` vs. `10 000 ks` a prahu CFO `2 000 000 Kč` |
| `S08` | `18:00–23:00` | `v3` (Web IQ): SVG prahové měřidlo `92 000 EUR` vůči limitu `2M Kč` (práh `21,7 Kč/EUR`, ČNB `11. 11. 2026: 24,380 Kč/EUR` → `2 242 960 Kč`) + panel důkazní kázně (`cnb.cz`, `D55 TudyNE`, neověřené počasí) | 0 | Po `v3` (`~229,7 s`) → **Tab 6 (`karel-v4`)** | Historické datum i kurz explicitně uvedeny; neoficiální D55 a neověřené počasí poctivě odlišeny |
| `S09` | `23:00–25:30` | `v4` (1/2): `composition--split` + 3 karty signálů z M365 + `scene-s09-m365-signals.svg` | 2 | První část 7min okna `karel-v4` (`~361,4 s`, `Cutoff 30:00`) | Strop `6 000 ks` (Lukáš v Teams) zobrazen ihned; dovolená Martiny v Teams (`do 4. 12. 2026`, zastupuje Pavel) a e-mail Klause (`25. 11. 2026 16:35`, zavolat prvnímu + Porada `14:00`) gradují přes 2 kroky `.frag` |
| `S10` | `25:30–29:15` | `v4` (2/2): Dva oddělené SVG grafy — nahoře `Kapacita (ks)` (`6 000 TW + 4 000 LW = 10 000 ks`), dole `Náklady (EUR)` (`92 000` vs. `94 400 EUR`) + ROI `+58 512 Kč` (`1,3 dne` penále `#4711`) | 2 | Ukázka živé odpovědi `karel-v4` v **Tab 6** (`Cutoff 30:00`) | Žádné míchání jednotek v jedné ose; explicitně uvedeny kurzy i jednotky `ČNB 11.11.2026 (24,380 Kč/EUR)` → `2 301 472 Kč` a `Práh CFO (21,19 Kč/EUR)` |
| `S11` | `29:15–30:00` | SVG schéma bezpečnostní brány `karel-v4 (do_action: 0×) → Schválení Jana Králová → 3 návrhy textů` + 4krokový plán na `14:00` | 0 | Přepnutí na **Tab 7 (`Traces`)** | Explicitně uvedeno *0× zápis do M365, neuloženo v M365, 3 neodeslané návrhy* + 4krokový plán pro poradu `14:00` |
| `S12` | `30:00–32:00` | 8uzlové architektonické schéma (`Jana Králová` → `karel-v0..v4` → `fabric` `OBO UserEntraToken`, `foundry_iq` `Managed Identity`, `web (web-iq)` `Keyed MCP`, `work_iq` `OBO (do_action=0)` + pás `Foundry Traces`) | 0 | 75s kontrast `v0` vs. `v4` v **Tab 7 (`Traces`)** | Přesné názvy konektorů dle `connections.py` a jasné odlišení OBO vs. Managed Identity |
| `S13` | `32:00–35:00` | `composition--hero` + `scene-s13-boardroom-ready.svg` + závěrečné shrnutí oblouku `v0 → v1–v2 → v3–v4` | 0 | Závěr a 3min rezerva na dotazy (`32:00–35:00`) | Silná vizuální tečka v souladu s titulním snímkem `S01`, plná čitelnost v Dark i Light motivu |

**Kontrola celkového rozpočtu 35 minut:** Součet časových oken `S01` (`00:00`) až `S13` (`35:00`) přesně lícuje s harmonogramem v `docs/demo-runbook.md` (`00:00–04:00`, `04:00–06:00`, `06:00–12:00`, `12:00–18:00`, `18:00–23:00`, `23:00–30:00`, `30:00–32:00`, `32:00–35:00`) včetně spuštění všech pěti agentů `karel-v0` až `karel-v4` v Playgroundu, referenčních časů odezvy API (`~45 s` až `~361 s`), 2minutového ukotvení v `Traces` a 3minutového polštáře.

---

## 3. Závady odhalené při vizuální kontrole a jejich oprava před uzavřením

1. **Duplicitní ovládací lišta `.deck-chrome`:** První běh `validate.js` odhalil kolizi mezi staticky vypsanou lištou v HTML a lištou dynamicky vytvářenou skriptem `assets/deck.js` (`strict mode violation` na `[data-action="toggle-theme"]`). Statická kopie byla odstraněna ze šablony v `build_deck.py`.
2. **Ořez okrajových prvků ve třech SVG scénách a mezera nad `.demo-cue`:** Vizuální kontrola vyrenderovaných snímků `1920×1080` odhalila těsný dotyk/ořez okraje u `scene-s02-k200-chain.svg`, u pravé dolní ikony v kosém výřezu `scene-s04-blind-cockpit.svg` a u levé karty v `scene-s09-m365-signals.svg`, plus nulovou horní mezeru u `<p class="demo-cue">` kvůli vyšší specificitě `.slide p`. Všechny tři SVG ilustrace i CSS selektor `.slide p.demo-cue` byly upraveny.
3. **Sjednocení struktury `S06`–`S12` se storyboardem `v2` a oprava řádkování `.compact-card`:** Při křížové kontrole vůči `03-storyboard-v2-and-dispositions.md` a `connections.py` byl stupeň `v2` rozdělen na `S06` + `S07`, na `S10` byly odděleny grafy `ks` a `EUR` a na `S12` sjednoceny přesné názvy a modely identit konektorů (`fabric`, `foundry_iq`, `web (web-iq)`, `work_iq`). Následná vizuální kontrola PNG snímků `S06` a `S07` odhalila zalomení vnořených `<strong>` na samostatné řádky kvůli selektoru `.compact-card strong { display: block }`; selektor byl zpřesněn na `.compact-card .card-heading`, balíček byl přegenerován a znovu ověřen (`1292/1292 PASS` + čisté PNG v `1920×1080`).
4. **Doplnění detailů ze závěrečného dvouosého `code-review`:** Doplněna citace poctivé slepoty `v0` na `S04`, explicitní kurzy a jednotky `24,380 Kč/EUR` a `21,19 Kč/EUR` na `S10`, 4krokový plán porady `14:00` na `S11`, shrnutí oblouku `v0–v4` na `S13`, plná parametrizace všech dat v `build_deck.py` přes `--date` / `DEMO_DATE` a sjednocení plného znění licence MIT (`Copyright (c) 2026 Tomáš Kubica`). Všechny dotčené snímky byly znovu vyrenderovány a vizuálně zkontrolovány v `1920×1080`.

---

## 4. Hranice ověření a známá provozní omezení mimo tento úkol

- **Co bylo skutečně ověřeno:** Vykreslení a interaktivita celé prezentace a řečnického pultu ve skutečném prohlížeči Chromium (`1920×1080`, `1440×900` a `1440×820`, Dark/Light motivy, offline `file://` režim z izolované složky, krokování `.frag`, přehled `O`, 13stránkový `@media print` rozvrh) a programová shoda všech dat s `src/miq_demo/scenario.toml`.
- **Co ověřeno nebylo / navazující provozní kroky mimo `#20`:**
  - Nebyla prováděna fyzická projekce na sálovém projektoru v konferenční místnosti (pro světlé sály je v horní liště připraven a otestován kontrastní motiv `Light`).
  - Nebyla spouštěna žádná živá volání cloudových modelů ani změny v tenantu Microsoft 365 / Foundry / Fabric.
  - Živé ověření přípravného příkazu `python3 -m miq_demo.demo_day prepare` proti tenantu (`#14`, kód je na `main`) a pořízení záložních video nahrávek + plná generálka (`#19`) zůstávají samostatnými navazujícími kroky před ostrým vystoupením.
