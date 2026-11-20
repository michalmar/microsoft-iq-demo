# 24 — Verifikace zjednodušené 12snímkové prezentace LIVE-first (30:00) a 5 záznamů výsledků (`v0`–`v3` + `BACKUP v4`)

- **Datum ověření:** 2026-04-20
- **Větev:** `michalmar-prezentace-microsoft-iq` (založená na `origin/main` `e21118ed775e8b688d428f362dbed4bcf8d2594f`)
- **Referenční storyboard:** `process/23-simplified-live-first-storyboard-v2-and-dispositions.md` (`CR6-01`–`CR6-10` vypořádány před implementací; předchozí procesní artefakty `01`–`20` ponechány beze změny)

---

## 1. Skutečně provedené kontroly v prezentačním režimu (Chromium / Playwright offline)

| Kontrola | Nástroj / rozlišení | Výsledek |
|---|---|---|
| Samostatný balík v izolované složce (`1440×900`) | `html-docs/assets/validate.js` (`offline`, `no-JS`, `reduced-motion`, 8 palet, 12 tiskových stran) | **PASS (`1171 / 1171`)** |
| Samostatný balík v izolované složce (`1920×1080`) | `html-docs/assets/validate.js` (`offline`, `no-JS`, `reduced-motion`, 8 palet, 12 tiskových stran) | **PASS (`1171 / 1171`)** |
| Synchronizace hlavičky (`appearance.js` + `tokens.css`) | `html-docs/assets/sync-head.js --check` | **PASS** |
| End-to-end průchod `S01`–`S12` v prezentačním režimu | Chromium `1920×1080`, `offline: true`, klávesnice `ArrowRight` přes 15 stavů (`.frag` na `S07`, `S09`, `S10`) | **PASS** — všech 12 snímků navštíveno v pořadí `S01`..`S12`, všude `--fit = 1.00`, `overflowX = 0`, `overflowY = 0` |
| Kontrola české diakritiky v reálně vykresleném fontu | Canvas `measureText` pro `ěščřžýáíéúůďťňĚŠČŘŽÝÁÍÉÚŮĎŤŇ` | **PASS** |
| Přepnutí LIVE ↔ označený záznam výsledku (`#ig-backup-dialog`) | Klávesa `B`, kliknutí na spodní dok, přepnutí všech 5 karet (`v0`–`v3` + `BACKUP v4`), rozbalení doslovného i surového Markdownu | **PASS** — u všech 5 stupňů viditelný štítek `ZÁZNAM VÝSLEDKU – není živý běh`, u `v4` navíc `BACKUP – primárně živé demo`, nulové vodorovné přetečení, zachovaná klávesová izolace (`ArrowRight` uvnitř modalu neposune snímek na pozadí), návrat klávesou `Escape` na stejný snímek a automatické zavření při `beforeprint` / tisku PDF |
| Synchronizace řečnického pultu (`presenter-console.html`) s projektorem | `BroadcastChannel("miq-karel-2026")` (`miq-ping`/`miq-pong` + `miq-open-backup` + `miq-close-backup`) a fallback `window.open` / `postMessage` | **PASS** — stopky `00:00 / 30:00`, 12 snímků `S01`–`S12`, tlačítko `Promítnout BACKUP v4` přepne projektor na `S10` s otevřeným záznamem `v4` a tlačítko návratu zavře modal zpět do živého snímku |
| Samostatná offline čtečka `zaznamy-vysledku.html` | Chromium `1440×900` a `1920×1080`, `offline: true` | **PASS** — všech 5 sekcí (`#rec-v0`..`#rec-v4`), `0` externích požadavků, `0` vodorovných přetečení |
| Jednotkové testy a validátor scénáře | `PYTHONPATH=src python3 -m unittest` + `python3 -m miq_demo.validate` | **PASS** (`594` testů OK; `58` příběhových faktů a dokumentů ověřeno) |

---

## 2. Zdrojová integrita 5 záznamů výsledků a sanitizace

| Stupeň | Zdroj v repozitáři | Response ID | Surový verdikt / Hybrid-v1 | SHA-256 originálu |
|---|---|---|---|---|
| `v0` | `docs/evidence/issue-13-run12/v0-response.json` | `resp_06162c96594074df006af5a1dcd04081909edc92b1ee4f2c56` | `PASS` / `PASS` | `bc00861ee80ad86578d243631fb28382139cc4623249d05158fedc70e40d1fa8` |
| `v1` | `docs/evidence/issue-13-run12/v1-response.json` | `resp_0de97946f03dacd6006af5a20887308197a45e1fc96cedb3d2` | `PASS` / `PASS` | `acc90edc1c4b0176c1e56ac1411ad8926e52a312a7b7aef182367bacf6f1dd86` |
| `v2` | `docs/evidence/issue-13-run12/v2-response.json` | `resp_0eff9b362bc64076006af5a32f8fc08195a54e764fcc03e4bf` | `PASS` / `PASS` | `5d648f73d85c8f428f92ef4a593dff5f9dc45bd48e69f63def3ad2d36181030b` |
| `v3` | `docs/evidence/issue-13-run12/v3-response.json` | `resp_0c0ad1e01ead06a1006af5a44e640c8190ac9cf9423444331e` | `FAIL (web-approval)` / `PASS` | `d123442ff5b98f22bccc79b98ad1cd7b745e131a9e486f7b64ae70b8a262f4fd` |
| `v4` (`BACKUP`) | `docs/evidence/issue-13-run11/v4-response.json` | `resp_0f4d5939a79694a7006af59eadac848196822c8f8395d7d9a8` | `FAIL (web-approval)` / `PASS` | `4f7a50c28cb4fb900a657f3c93126212ba7601468073e39334b933f841aa3e7f` |

- **Sanitizace citlivých identifikátorů (automaticky ověřeno v `tests/test_presentation_deck.py`):** Ve vygenerovaných HTML artefaktech (`source.html`, `karel-microsoft-iq-prezentace.html`, `zaznamy-vysledku.html`, `presenter-console.html`) se nevyskytují domény `mngenvmcap372348.onmicrosoft.com` / `.sharepoint.com`, Graph ID zpráv a konverzací (`AAMk…`, `19:…@unq.gbl.spaces`, `<…@EURP…>`), GUIDy tenantu ani aktivní externí odkazy `<a href="http…">`.
- **Historický kurz ČNB v záznamech `v3` a `v4`:** Záznamy z 12. 11. 2026 explicitně uvádějí kurz ČNB platný pro **11. 11. 2026 = 24,380 Kč/EUR** (`2 242 960 Kč` u `v3`, `2 301 472 Kč` u `v4`), zatímco živý běh načítá aktuálně vyhlášený kurz ČNB ke dni běhu (např. potvrzený Playground běh Jany ze 14. 11. použil kurz platný pro 13. 11. = `24,425 Kč/EUR` → `2 305 720 Kč`).

---

## 3. Opravené vady zachycené během validace

1. **HTML5 SVG foreign-content breakout na `S11`:** Tag `<code>` uvnitř `<svg><text>` způsobil opuštění jmenného prostoru SVG a rozbití následujícího `<image href="assets/ignite/icon-foundry.svg">`. Nahrazeno korektním `<tspan font-family="var(--font-mono)" font-weight="700">`.
2. **Sjednocení kanálu `BroadcastChannel` mezi pultem a prezentací:** Sjednocen název kanálu `miq-karel-2026` a handshake `miq-ping` / `miq-pong` mezi `presenter-console.html` a `assets/backup-records.js`.
3. **Poměr stran ilustrace na `S06` a kontrast doku ve světlém režimu:** Nastaven `aspect-ratio: 16 / 9` na `.deck-stage .composition-media` pro plné zobrazení scény `scene-s04-blind-cockpit.svg` bez ořezu a sjednocena specificita tlačítka `BACKUP v4` ve světlém motivu.

---

## 4. Poctivě přiznané limity a provozní stav repozitáře

- **Typografie MS Ignite FY27:** Lokální macOS prostředí neobsahuje komerční font `Segoe UI Variable Display`; prezentace používá povolený systémový fallback stack (`-apple-system`, `BlinkMacSystemFont`, `"Helvetica Neue"`, `Arial`, `sans-serif`) s plně ověřenou českou diakritikou.
- **Živá stopáž 30:00 vs. historická souhrnná latence API (~20 min 18 s na F8):** Stopáž `30:00` v režimu LIVE-first využívá paralelní předspuštění čistých vláken `karel-v1..v4` v Microsoft Foundry Playground pod účtem Jany Králové a pevné časové cutoffy; garantováno není dokončení všech pěti živých běhů v libovolný den zatížení kapacity — při dosažení cutoffu prezentující otevře označený `ZÁZNAM VÝSLEDKU – není živý běh` s povinnou věcnou větou pro publikum.
- **Otevřené navazující úkoly mimo rozsah `#20`:** `#14` (`demo_day` nad zastavenou kapacitou F8; nespouštět v `T-10`) a `#19` (videozáznamy z portálu a plná generálka) zůstávají otevřené; tato revize neprováděla žádné cloudové ani modelové běhy.
