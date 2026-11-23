# Přehled finálních výstupů dema (`demo-output/`)

Tato složka soustřeďuje aktuální finální výstupy scénáře **Contoso Moravia a.s. — Karel × Microsoft IQ (`v0`–`v4`)** na jednom místě tak, aby šly po `git pull` okamžitě otevřít lokálně v prohlížeči bez hledání v podsložkách projektu.

---

## 1. Hlavní soubory k otevření

| Soubor | Popis | Jak otevřít |
| --- | --- | --- |
| [`karel-microsoft-iq-prezentace.html`](./karel-microsoft-iq-prezentace.html) | Finální samonosná **12snímková prezentace (`S01`–`S12`)** ve vizuálu Microsoft Ignite FY27 Pathways s vestavěnou modální čtečkou historických záznamů (`klávesa B`). | Dvojklikem nebo `open demo-output/karel-microsoft-iq-prezentace.html` (funguje 100 % offline). |
| [`zaznamy-vysledku.html`](./zaznamy-vysledku.html) | Samostatná offline čtečka všech 5 uložených běhů **`v0`–`v4`** ve sjednoceném modrém vzhledu podnikové webové aplikace. | Dvojklikem nebo `open demo-output/zaznamy-vysledku.html` (funguje 100 % offline). |
| [`presenter-console.html`](./presenter-console.html) | Řečnický pult s odpočtem `30:00`, kopírováním kanonického dotazu a přímými odkazy na prezentaci a čtečku záznamů v této složce. | Dvojklikem nebo `open demo-output/presenter-console.html` (funguje 100 % offline). |
| [`presenter-guide.md`](./presenter-guide.md) | Stručný řečnický průvodce snímek po snímku (`S01`–`S12`), časové cut-offy a pravidla záložního režimu. | Libovolný prohlížeč Markdownu / editor. |

### Živá nasazená webová aplikace (Azure Container Apps)

- **HTTPS URL:** <https://ca-miq-webapp-wpztnyltbku34.redsea-b127abe6.swedencentral.azurecontainerapps.io>
- Podnikový portál **Contoso Moravia ERP** (výchozí světlý modrý motiv, přepínání motivu, prázdná výchozí konverzace pro `v0`–`v4` a průběžný český přehled spouštěných nástrojů v panelu asistenta Karel).

---

## 2. Architektura a vizuální náhledy

### [`architecture/`](./architecture/)
- [`architecture/webapp-architecture.html`](./architecture/webapp-architecture.html) — plně offline interaktivní diagram nasazené architektury v `rg-microsoft-iq-demo` (Entra ID PKCE + Federated Identity Credential přes User-Assigned Managed Identity bez uložených tajných klíčů, Azure Container Apps, Microsoft Foundry Responses API a vrstvy Fabric IQ, Foundry IQ a Work IQ).
- [`architecture/webapp-architecture.png`](./architecture/webapp-architecture.png) — statický export téhož diagramu ve vysokém rozlišení.

### [`previews/`](./previews/)
- [`previews/01-presentation-contact-sheet-s01-s12.png`](./previews/01-presentation-contact-sheet-s01-s12.png) — přehledový arch všech 12 aktuálních snímků prezentace (`S01`–`S12`) s odkrytými kroky.
- [`previews/02-records-viewer-modal-v1.png`](./previews/02-records-viewer-modal-v1.png) — modální čtečka historického záznamu **Karel v1** přímo v prezentaci.
- [`previews/03-records-viewer-modal-v4.png`](./previews/03-records-viewer-modal-v4.png) — modální čtečka záložního záznamu **Karel v4 (`BACKUP`)** v prezentaci.
- [`previews/04-records-viewer-standalone-v4.png`](./previews/04-records-viewer-standalone-v4.png) — samostatná čtečka `zaznamy-vysledku.html` na záznamu **Karel v4**.
- [`previews/05-webapp-live-aca-login-light.png`](./previews/05-webapp-live-aca-login-light.png) — skutečný snímek nasazené HTTPS přihlašovací stránky v Azure Container Apps (výchozí světlý modrý motiv).
- [`previews/06-webapp-local-ui-blank-chat-v0.png`](./previews/06-webapp-local-ui-blank-chat-v0.png) — lokální ilustrace UI (Playwright): provozní přehled ERP + prázdná nová konverzace `Karel v0`.
- [`previews/07-webapp-local-ui-live-progress-v4.png`](./previews/07-webapp-local-ui-live-progress-v4.png) — lokální ilustrace UI (Playwright): průběžný přehled právě prováděných nástrojů v `Karel v4`.
- [`previews/08-webapp-local-ui-expanded-reply-v4.png`](./previews/08-webapp-local-ui-expanded-reply-v4.png) — lokální ilustrace UI (Playwright): dokončená odpověď v rozšířeném okně se zdroji a citacemi.

---

## 3. Zdrojové soubory vs. exporty a hranice náhledů

- **Kanonické zdroje zůstávají na původních místech:**
  - Prezentace, generátor a sestavení: `presentations/microsoft-iq-demo/` (`build_deck.py` přegeneruje HTML soubory).
  - Webová aplikace a nasazení: `src/miq_demo/webapp/`, `infra/webapp/` a `docs/webapp.md`.
  - Soubory v `demo-output/` jsou hotové čitelné exporty pro rychlé otevření a kontrolu.
- **Interpretace statických záznamů a náhledů:**
  - `zaznamy-vysledku.html` a snímky `02`–`04` zobrazují **historické zaznamenané běhy z 12. 11. 2026** (vždy výslovně označené pruhem `ZÁZNAM VÝSLEDKU – není živý běh`).
  - Snímek `05-webapp-live-aca-login-light.png` zachycuje reálnou nasazenou přihlašovací obrazovku ACA, nikoli dokončený živý běh `v4`.
  - Snímky `06`–`08` jsou lokální ilustrace uživatelského rozhraní v prohlížeči (Playwright se simulovanou relací), nikoli důkaz živého cloudového běhu pod účtem Jany Králové. Pro plný živý běh `v1`–`v4` v cloudu musí běžet kapacita Microsoft Fabric (`fabmiqwpztnyltbku34`, mimo demo pozastavená) a proběhnout interaktivní přihlášení/souhlas uživatelky Jany v prohlížeči.

---

## 4. Licence a ochranné známky

Vlastní kód a skripty repozitáře podléhají licenci MIT (`presentations/microsoft-iq-demo/LICENSE`). Vložené grafické prvky společnosti Microsoft (korporátní logo Microsoft, pozadí šablony Microsoft Ignite FY27 Pathways a oficiální produktové ikony Microsoft / Azure / Fabric / Microsoft 365) **nejsou** licencovány pod MIT a řídí se pravidly uvedenými v [`presentations/microsoft-iq-demo/ASSETS.md`](../presentations/microsoft-iq-demo/ASSETS.md).
