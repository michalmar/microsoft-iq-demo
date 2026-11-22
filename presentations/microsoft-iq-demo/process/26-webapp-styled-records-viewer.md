# Revize 26 — Sjednocení podoby statických záznamů v0–v4 s webovou aplikací Contoso Moravia ERP + Karel

- **Výchozí stav:** větev `michalmar-prezentace-microsoft-iq`, posunutá fast-forward na `origin/main` (`1f924089ad836358e9d1324d2f45c0fa8728f80a`).
- **Designová reference (read-only):** nasazená webová aplikace `Contoso Moravia ERP + Karel` z větve `origin/michalmar-podnikovy-dashboard-karel-chat` (`06e828326d571406d0ab228b0a781d86bdea49ef:src/miq_demo/webapp/static/index.html`, `app.js`, `portal_data.py`) a přiložený snímek obrazovky uživatele.
- **Historické procesní artefakty `01`–`25` a hlavní prezentace (`S01`–`S12`):** ponechány 100 % beze změny (vzhled Ignite FY27, všech 12 snímků, animace, časování `30:00` i navigační engine `deck.js`).

## Rozsah a návrhová rozhodnutí

1. **Vizuální sjednocení obou čteček se světlou modrou webovou aplikací (`--cp-*` tokeny):**
   - Vestavěný modální dialog `<dialog id="ig-backup-dialog">` v `karel-microsoft-iq-prezentace.html` (i `karel-microsoft-iq-prezentace.source.html`) a samostatná offline čtečka `zaznamy-vysledku.html` používají přesné světlé modro-břidlicové tokeny webové aplikace (`--cp-bg: #f3f6fb`, `--cp-bg-elevated: #e9eff8`, `--cp-surface: #ffffff`, `--cp-surface-soft: #eef4ff`, `--cp-border: #d5dfec`, `--cp-accent: #1d4ed8`, `--cp-brand-bg: #0f2942`).
   - CSS proměnné a selektory jsou striktně zapouzdřeny do `.ig-backup-dialog` a `body.rec-theme-scope`, takže čtečka zachovává konzistentní světlý vzhled aplikace i tehdy, když hlavní prezentace pod ní běží v tmavém motivu (`html[data-theme="dark"]`), a nijak neovlivňuje snímky `S01`–`S12`.
   - Rozvržení věrně přebírá strukturu webové aplikace: horní lišta `CM Contoso Moravia ERP`, kompaktní statický levý podklad ERP modulů a KPI scénáře (`UD-001 · Northwind`, `3 000 ks` / `5 dní`, `6 zakázek`) a široký hlavní panel `KA Karel · AI asistent provozu a nákupu` s přepínačem `Karel v0` až `Karel v4 BACKUP`, pravou modrou bublinou dotazu Jany Králové a bílou kartou Markdown odpovědi Karla se štítky provenance.

2. **Přísné oddělení vizuální formy od historického důkazu (anti-fabrikační záruky):**
   - Čtečka nadále zobrazuje výhradně skutečné uložené výstupy Responses API z `12. 11. 2026` (`docs/evidence/issue-13-run12/` pro `v0`–`v3`, `docs/evidence/issue-13-run11/` pro `v4` se shodnými otisky `SHA-256`), nikoli ukázkový text ze snímku obrazovky webové aplikace.
   - V horní liště i v pevném jantarovém rámu nad konverzací zůstává vždy viditelný štítek **`ZÁZNAM VÝSLEDKU – není živý běh`**, u `v4` štítek **`BACKUP – primárně živé demo`**, datum pořízení `12. 11. 2026`, povinná věta pro publikum a u `v3`/`v4` výslovné upozornění na historický kurz ČNB (`11. 11. 2026 = 24,380 Kč/EUR`).
   - Záměrně nejsou zobrazeny žádné falešné indikátory živého připojení ani nefunkční interaktivní prvky (`Foundry MI připojeno`, `Odhlásit`, `Nová konverzace`, `Vlákno: conv_...`, `<textarea>` ani tlačítko `Odeslat`); spodní patička panelu jasně označuje režim pouze pro čtení.

3. **Zachování všech schválených vlastností záznamů z revize 25:**
   - Všech pět obsahových boxů každého záznamu (`answer`, `commentary`, `tools`, `provenance`, `raw-markdown`) zůstává rozbalovacích (`<details>`) a ve výchozím stavu je otevřena **pouze doslovná odpověď agenta** (`data-rec-section="answer"`).
   - V nezměněném textu odpovědi jsou zachována všechna zvýraznění `<mark class="ig-finding-mark">` klíčových nálezů `v0`–`v4` (včetně obou přínosů Work IQ u `v4`: dělený nákup `6 000 ks Tailwind + 4 000 ks Litware` / `94 400 EUR` i dovolená Martiny Horákové do `4. 12. 2026` se zastupováním Pavlem Dvořákem).

## Souhrn ověření

- **Jednotkové a doménové testy:** `tests.test_presentation_deck` (včetně nových testů sjednoceného vzhledu webové aplikace, bubliny dotazu, 5 záložek `Karel v0`–`Karel v4`, zákazu falešných live prvků a invariance jednoho `<h1>` v hlavním decku), `miq_demo.validate` (`58` faktů + dokumenty) a související sady scénáře `OK`.
- **Validátor `html-docs/assets/validate.js`:** `1235 / 1235` kontrol `OK` na `karel-microsoft-iq-prezentace.source.html` i na izolovaném samonosném `karel-microsoft-iq-prezentace.html` (všech 8 palet Dark/Light × 4 akcenty, 12 tiskových stran, offline, reduced-motion, no-JS).
- **Offline E2E průchod v Playwrightu (`1440×900` a `1920×1080`, `offline: true`, `0` síťových požadavků):**
  - Ověřeno, že všech 12 snímků `S01`–`S12` v Dark i Light režimu má `--fit == 1` a zavřený dialog je zcela skrytý (`display: none`).
  - Ověřeno otevření `#ig-backup-dialog` přímo z prezentace (`#ig-backup-open` / klávesa `B`) i z `presenter-console.html` přes `BroadcastChannel("miq-karel-2026")`, přepínání všech 5 verzí `v0`–`v4`, jednořádková horní lišta ERP, výchozí otevření pouze `answer`, ruční rozbalování sekcí, přítomnost všech `<mark>` nálezů a čistý návrat zpět na aktivní snímek bez posunu prezentace.
  - Ověřena samostatná čtečka `zaznamy-vysledku.html` (včetně přímého odkazu `#rec-v4` s připnutou hlavičkou `KA Karel` a lištou verzí, přepínání `v0`–`v4` i režimu `Všech 5 pod sebou`) a vizuálně zkontrolovány vyrenderované snímky obrazovky.
