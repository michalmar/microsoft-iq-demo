# První návrh storyboardu úvodní části Microsoft IQ (dodatek v1 → celkový deck S01–S16)

- **Projekt / Demo:** Microsoft IQ — úvod do platformy + živý scénář *Karel a dodávka, která nedorazí* (GitHub Issue `#20` — rozšíření na žádost uživatele)
- **Stav dokumentu:** `Zamražený první návrh úvodního rozšíření (před samostatnou kritickou revizí)`
- **Předchozí zamražené procesní artefakty (beze změn):**
  - `01-storyboard-v1.md`
  - `02-critical-review.md`
  - `03-storyboard-v2-and-dispositions.md`
  - `04-presentation-mode-verification.md`
- **Primární zdroj pro úvod a ikony (pouze ke čtení, neměněn):**
  - `/Users/mimarusa/Downloads/Microsoft IQ - Customer Pitch Deck (L200).PPTX` (`64` snímků, `204 066 641 B`, `SHA-256: 1e5fbc0c6fba9cb0fa04f580be820c91034aea1bddb55f98343970d3aca01965`)

---

## 1. Záměr rozšíření a narativní oblouk

Dosavadní 13snímková prezentace (`S01`–`S13`) vstupovala okamžitě v čase `00:00` do provozní krize fiktivní firmy `Contoso Moravia a.s.` a konektoru `K-200`. Publiku, které pojem **Microsoft IQ** slyší poprvé, však na začátku chyběla jednoduchá, vizuálně jasná odpověď na dvě základní otázky:

1. **Co je Microsoft IQ a proč ho AI agenti potřebují?**
2. **Co znamenají jednotlivé pilíře (`Work IQ`, `Fabric IQ`, `Foundry IQ`, `Web IQ`), jak vypadají jejich oficiální ikony a jaký je rozdíl mezi celou platformou z L200 decku a tím, co reálně pouštíme v dnešním demu?**

### Zvolený rozsah úvodu: 3 úvodní snímky (`S01`–`S03`) před příběhem Karel (`S04`–`S16`)

Místo jednoho přehlceného snímku nebo rozvláčného přepisu 64slidového L200 decku volíme **3 kompozičně odlišné, stručné úvodní snímky (`S01`–`S03`, celkem `2 min 45 s`, každý `≤ 65 slov` projekčního textu)**:

- **`S01` — Proč vzniklo Microsoft IQ (otevírací `<h1>` celé prezentace):** Vysvětluje ústřední myšlenku L200 snímků `2`, `6` a `7–11`: samotný jazykový model firmu nezná; spolehliví kolegové jsou produktivní proto, že sdílejí kontext o **lidech a procesech**, **stavu byznysu** a **ověřených znalostech** — a **Microsoft IQ** dává stejnou sdílenou vrstvu **inteligence a důvěry** lidem i AI agentům.
- **`S02` — Čtyři pilíře Microsoft IQ s autentickými ikonami z L200 decku:** Čistá architektonická mřížka `2×2` podle L200 snímku `12` a pilířových snímků `15`, `26`, `40`, `51` představuje **Work IQ**, **Fabric IQ**, **Foundry IQ** a **Web IQ** s jejich originálními extrahovanými ikonami a srozumitelným českým vysvětlením, jaký typ kontextu každý pilíř přináší.
- **`S03` — Důvěra v platformě a poctivá hranice dnešní ukázky (L200 vs. naše demo):** Plní klíčovou metodickou roli vyžadovanou zadáním — na jedné přehledné srovnávací matici rozlišuje **šíři oficiální platformy v L200 prezentaci** (včetně fází dostupnosti *GA / Public preview / vybraní zákazníci Azure*, multimodálních API či zápisových akcí) od **konkrétního, ověřitelného výřezu, který dnes poběží v živém demu**, a plynule předává slovo scénáři `Contoso Moravia` na `S04`.

### Přečíslování slidů bez nesouladu s počítadlem na plátně

Protože `html-docs` deck runtime v pravém dolním rohu zobrazuje pořadí snímků `1 / 16` až `16 / 16`, používáme v rozšířené prezentaci **souvislé číslování `S01`–`S16`** (žádný posun o 3 mezi ID snímku a číslem na obrazovce):
- **Nové úvodní snímky:** `S01`, `S02`, `S03`
- **Dosavadní příběh Karel (`původní S01`–`S13`):** plynule pokračuje jako **`S04`–`S16`** (`S04` přebírá z původního `S01` roli dramatického předělu `<h2 class="hero-h1">` *Karel a dodávka, která nedorazí*, protože dokument smí mít jediné hlavní `<h1>` na `S01`).
- Navíc se autentické ikony čtyř IQ přirozeně propíší jako vizuální kotvy i do schodiště `karel-v0`–`karel-v4` na **`S06`** (původní `S03`) a do architektonického schématu na **`S15`** (původní `S12`), čímž se nový úvod a stávající demo vizuálně spojí v jeden celek.

---

## 2. Ověřený původ informací a autentických ikon z L200 PPTX

Všechny ikony byly ověřeny dvojím způsobem: jednak vizuální kontrolou vyrenderovaných snímků L200 PPTX (`Slide 12`, `Slide 15`, `Slide 26`, `Slide 40`, `Slide 51`, `Slide 63`), jednak přímým rozborem XML relací (`ppt/slides/slide*.xml` a `ppt/slides/_rels/slide*.xml.rels`). **Žádná ikona nebyla odvozena z názvu ani zaměněna za ikonu jiného produktu** (např. na `Slide 63` je `image292.svg` ikona *Microsoft 365 Copilot*, nikoli *Work IQ*).

| Pilíř IQ | Kde v L200 PPTX vystupuje | Přesný zdrojový objekt v PPTX | Cílový lokální soubor v `assets/` | Vizuální podoba a pravidlo kontrastu na tmavém plátně |
|---|---|---|---|---|
| **Work IQ** | `Slide 12` (`Group 74`), `Slide 15` (*Work IQ* hero) | `ppt/media/image79.png` (`500×550` RGBA PNG s průhledností, `76 089 B`; v PPTX neměl SVG ekvivalent) | `assets/icon-work-iq.png` (bezezměnová binární kopie originálu) | Modro-azurově-fialová šestiúhelníková stuha M365. Kvůli tmavě indigové spodní části bude ikona zasazena do světlé matné dlaždice (`porcelain badge`), takže její originální barvy zůstanou 100% beze změn a přitom perfektně vystoupí v `Dark` i `Light` režimu. |
| **Fabric IQ** | `Slide 12` (`Group 73`), `Slide 26` (*Fabric IQ* hero), `Slide 63` | `ppt/media/image78.svg` (`5 431 B`, `viewBox="0 0 247.302 247.333"`) | `assets/icon-fabric-iq.svg` (originální vektor ze snímku 12/26 s unikátním prefixem SVG gradientů proti kolizi ID v DOM) | Smaragdově-mátová skládaná stuha ve tvaru `F`. Zasazena do stejné sjednocené světlé dlaždice. |
| **Foundry IQ** | `Slide 12` (`Group 6`: rastrový `image77.png`), `Slide 40` (*Foundry IQ* hero: vektor `image118.svg`), `Slide 42`, `Slide 43`, `Slide 63` | `ppt/media/image118.svg` (`3 669 B`, `viewBox="0 0 18 18"`, ověřená shodná silueta i modro-fialové přechody s `ppt/media/image77.png` ze `Slide 12`) | `assets/icon-foundry-iq.svg` (originální vektor ze snímku 40 s unikátním prefixem ID přechodů) | Modro-indigovo-fialová lomená stuha Microsoft Foundry (`#090C7F` → `#302EC9` → `#C0BFF5`). Světlá matná dlaždice brání splynutí tmavého indiga `#090C7F` s tmavým pozadím slidu. |
| **Web IQ** | `Slide 12` (`Group 5` → tvar `Graphic 7`), `Slide 51` (*Microsoft Web IQ* — ikona `Web`) | Vektorová kresba `<a:custGeom>` přímo v `ppt/slides/slide12.xml` (`w="190545" h="190480"`, výplň `<a:schemeClr val="accent1"/>` = `#0078D4` z `ppt/theme/theme1.xml`) | `assets/icon-web-iq.svg` (přímý bezztrátový převod souřadnic `<a:path>` ze `slide12.xml` s `viewBox="-1500 0 193500 190481"` chránícím levé Bézierovy oblouky před ořezem a originální barvou `#0078D4`) | Modrý poledníkový/rovnoběžkový glóbus (`#0078D4`) ve stejné světlé matné dlaždici jako ostatní 3 pilíře. |

### Pravidlo oddělení oficiálních tvrzení L200 od našeho dema (bez marketingových nadsázek)
- Do úvodu **nepřebíráme třetí stranou odhadované tržní prognózy** ze `Slide 4` (`1.3B agentů do 2028` apod.) ani interní benchmarková procenta bez kontextu metodiky (`Slide 17`, `Slide 40`, `Slide 51`).
- Používáme výhradně věcnou architekturu a vymezení schopností ze snímků `2`, `6`, `7–12`, `15–18`, `26`, `30`, `34`, `40`, `42`, `51–52`, `54` a `63`, včetně poctivého označení stavu v L200 decku (*Work IQ: Generally available*, *Fabric IQ Ontology: Public preview*, *Foundry IQ: Public preview*, *Web IQ: Available for select Azure Customers*).
- Na snímku `S03` **nesmí zaznít žádný budoucí výpočet ani zjištění ze scénáře Karel** (žádné `3 000 ks`, `9 600 ks`, `21,62 mil. Kč`, `#4711`, `94 400 EUR`, limit `6 000 ks` u Tailwindu ani dovolená Martiny). Uvádí se pouze technický typ zapojeného konektoru v demu.

---

## 3. Upravený 35minutový harmonogram (zachování 100 % živých oken)

Živé běhy agentů `v0` až `v4` vyžadují pevných **`26 minut`** (`2 + 6 + 6 + 5 + 7 min`), které nelze krátit, protože `v1` běží `~4 min 54 s`, `v2` `~4 min 48 s`, `v3` `~3 min 50 s` a `v4` `~6 min 01 s`. Aby prezentující nemusel 6 před-demových snímků (`S01`–`S06`) odříkávat v nereálném tempu 40 sekund na snímek, posouváme start `karel-v0` o **`+1 minutu`** (`04:00 → 05:00`) čerpáním `1 minuty` z původní 3minutové závěrečné rezervy (`32:00–35:00 → 33:00–35:00`, kde stále zůstávají plné `2 minuty` na Q&A a polštář). Všech 5 živých oken i 2minutový blok `Traces` si tak zachovává **na sekundu stejnou délku** jako v `docs/demo-runbook.md` (v `presenter-guide.md` i `presenter-console.html` je tento `+1:00` posun oproti holému runbooku `#15` výslovně vyznačen).

| Časové okno | Trvání | Segment | Slidy (kompozice, `.frag` kroky) | Akce prezentujícího / živé demo (`ai.azure.com` jako Jana) | Cutoff & záložní pravidlo |
|---|---|---|---|---|---|
| **`00:00–02:45`** | **2 m 45 s** | **Úvod do Microsoft IQ** | `S01` (`hero` / diagram, 0 kr.) → `S02` (mřížka 4 IQ, 0 kr.) → `S03` (matice L200 vs. demo, 0 kr.) | Čistý koncepční úvod pro publikum; žádné volání cloudu | — |
| **`02:45–05:00`** | **2 m 15 s** | **Příběh Karel & pravidla** | `S04` (`hero` scéna Zlín, 0 kr.) → `S05` (`split` požár, 0 kr.) → `S06` (schodiště `v0–v4`, 0 kr.) | Zkopírování kanonické otázky v `presenter-console.html` a v `05:00` vložení do `Záložky 2` (`karel-v0`) | — |
| `05:00–07:00` | 2 min | `v0` (bez nástrojů) | `S07` (`diagonal`, 0 kr.) | Běh `karel-v0` (~44,9 s API ref.) → `S07` → kontrola odpovědi v Playgroundu | `07:00` → záložní záznam `v0` + povinná věta |
| `07:00–13:00` | 6 min | `v1` (Fabric IQ) | `S08` (graf zakázek, **2 kr.**) | Odeslání `karel-v1` (~294,2 s) → výklad nad `S08` → kontrola čísel v Playgroundu | `13:00` → označený záložní záznam `v1` |
| `13:00–19:00` | 6 min | `v2` (+ Foundry IQ) | `S09` (48h osa, 0 kr.) → `S10` (dávka 10k, 0 kr.) | Odeslání `karel-v2` (~287,6 s) → průchod `S09` a `S10` → kontrola citací smluv | `19:00` → označený záložní záznam `v2` |
| `19:00–24:00` | 5 min | `v3` (+ Web IQ) | `S11` (měřidlo ČNB, 0 kr.) | Odeslání `karel-v3` (~229,7 s) → výklad nad `S11` → kontrola kurzu ČNB a neznámých | `24:00` → označený záložní záznam `v3` |
| `24:00–31:00` | **7 min** | `v4` (+ Work IQ) + Rozhodnutí | `S12` (`split` M365, **2 kr.**) → `S13` (2 grafy `ks`+`EUR`, **2 kr.**) → *[Playground `v4`]* → `S14` (3 návrhy, 0 kr.) | Odeslání `karel-v4` (~361,4 s) → `S12` a `S13` během čekání → **čtení živé odpovědi v Playgroundu** → `S14` | `31:00` (nebo zamítnutí approval promptu) → záložní záznam `v4` |
| `31:00–33:00` | 2 min | Architektura & `Traces` | `S15` (8 uzlů + `Traces`, 0 kr.) | Výklad schématu na `S15` (45 s) → `Záložka 7` (`Traces`, 75 s): kontrast `v0` vs. `v4` | Při neúplném UI odkázat na historickou evidenci |
| `33:00–35:00` | 2 min | Syntéza & dotazy / rezerva | `S16` (`hero`, 0 kr.) | Závěrečné shrnutí (45 s) + dotazy publika / časová rezerva (1 min 15 s) | Pevný konec `35:00` |

---

## 4. Podrobný rozpis nových a upravených slidů

### `S01` — Úvodní snímek prezentace: Co je Microsoft IQ a proč ho agenti potřebují
- **Časové okno:** `00:00–00:50` (`50 s`) · **Zdroj v L200 PPTX:** `Slide 2`, `Slide 6`, `Slides 7–11`, `Slide 54`
- **Kompozice:** Tmavé architektonické hero plátno (`<h1>` celé prezentace) s dominantním horizontálním schématem inspirovaným `Slide 11` (*Your people. Your agents. Your IQ.*) a čtyřmi drobnými odznaky autentických IQ ikon.
- **Návrh projekčního textu (`≤ 56 slov`):**
  - *Eyebrow:* `Microsoft IQ · Jednotná inteligence pro podnikové AI agenty`
  - *H1:* `Aby AI agenti rozuměli firmě stejně jako vaši nejlepší lidé`
  - *Vizuální SVG diagram (3 vrstvy):*
    - Horní vrstva: `Vaši lidé a týmy` · `Interaktivní kopiloti ↔ Autonomní agenti`
    - Středový most: **`Microsoft IQ — sdílená vrstva živého podnikového kontextu`** (s 4 mini-ikonami pilířů)
    - Tři domény kontextu: `1. Lidé, role a procesy` (*kdo rozhoduje a co právě běží*) · `2. Stav a chod byznysu` (*data, entity a provozní pravidla*) · `3. Ověřené znalosti a web` (*smlouvy, směrnice a vnější fakta*)
    - Základna důvěry (`Inteligence + Důvěra`): `Data zůstávají na místě · Respektuje oprávnění Entra a Purview · Plná dohledatelnost kroků`
- **Animace / kroky:** `0` ručních kroků `.frag` (okamžitě kompletní otevírací obraz).
- **Klíčové sdělení pro řečníka:** Samotný model je obecný mozek bez paměti vaší firmy. Spolehlivý kolega vyniká tím, že zná lidi, provozní realitu i platná pravidla. Microsoft IQ sjednocuje tento kontext pro lidi i agenty bez kopírování dat mimo stávající oprávnění.

---

### `S02` — Čtyři pilíře platformy Microsoft IQ (s originálními ikonami z L200)
- **Časové okno:** `00:50–01:55` (`65 s`) · **Zdroj v L200 PPTX:** `Slide 12`, `Slide 15`, `Slide 26`, `Slide 30`, `Slide 40`, `Slide 51`
- **Kompozice:** Symetrická architektonická mřížka **`2×2` čtyř velkých pilířových karet** se sjednocenými světlými matnými dlaždicemi (`56×56 px`), v nichž sedí **autentické extrahované ikony** z L200 PPTX v původním pořadí `Slide 12` (`Work IQ`, `Fabric IQ`, `Foundry IQ`, `Web IQ`).
- **Návrh projekčního textu (`≤ 58 slov`):**
  - *Eyebrow:* `Platforma Microsoft IQ · Čtyři komplementární vrstvy kontextu`
  - *H2:* `Čtyři pilíře propojují práci lidí, chod byznysu, znalosti a web`
  - *4 pilířové karty s originálními ikonami:*
    1. `[icon-work-iq.png]` **Work IQ** — *Jak pracují vaši lidé:* kontext z e-mailů, schůzek, chatů, dokumentů a spolupráce v Microsoft 365.
    2. `[icon-fabric-iq.svg]` **Fabric IQ** — *Jak funguje váš byznys:* sémantické modely, ontologie a provozní entity sjednocené nad OneLake.
    3. `[icon-foundry-iq.svg]` **Foundry IQ** — *Jak agenti odemykají znalosti:* znalostní báze a agentní vyhledávání ve firemních dokumentech s oprávněními.
    4. `[icon-web-iq.svg]` **Web IQ** — *Jak připojíte inteligenci z webu:* citovatelný kontext z webu a zpráv s přísnou izolací podnikových dat.
- **Animace / kroky:** `0` ručních kroků `.frag` — posluchač vidí a porovnává všechny 4 pilíře a jejich ikony současně.
- **Klíčové sdělení pro řečníka:** Každé IQ řeší jinou slepou skvrnu agenta: `Work IQ` živou lidskou domluvu v M365, `Fabric IQ` strukturovanou realitu byznysu a ontologie, `Foundry IQ` hluboké dohledávání v autoritativních dokumentech (*Agentic RAG*) a `Web IQ` čerstvá veřejná fakta z venkovního světa.

---

### `S03` — Šíře platformy v L200 vs. co dnes skutečně uvidíte v živém demu
- **Časové okno:** `01:55–02:45` (`50 s`) · **Zdroj v L200 PPTX + repo fakta:** `Slides 15–18`, `26–34`, `40–43`, `51–52`, `54`, `63` vs. `README.md` a `docs/demo-runbook.md`
- **Kompozice:** Přehledná **4řádková srovnávací matice přechodu (`Platforma L200` → `Dnešní živá ukázka`)** s mini-ikonami čtyř IQ a spodním přemosťujícím pruhem do příběhu.
- **Návrh projekčního textu (`≤ 62 slov`):**
  - *Eyebrow:* `Od architektury k praxi · Poctivé vymezení dnešní ukázky`
  - *H2:* `Široká platforma v L200, cílený a ověřitelný výřez v dnešním demu`
  - *4 srovnávací řádky (`Celá platforma L200` → `Dnes v živém demu`):*
    - `[Work IQ]` **Work IQ** *(GA)*: Chat, Context, Tools, Workspaces → **V demu:** čtení M365 přes MCP pod identitou uživatelky (`0×` zápis)
    - `[Fabric IQ]` **Fabric IQ** *(Preview)*: OneLake, ontologie, provozní akce → **V demu:** Data Agent nad Lakehouse, sémantickým modelem a ontologií
    - `[Foundry IQ]` **Foundry IQ** *(Preview)*: multi-zdrojové znalostní báze → **V demu:** Agentic RAG nad smlouvami a směrnicí ze SharePointu
    - `[Web IQ]` **Web IQ** *(vybraní zákazníci)*: web, zprávy, obraz a video → **V demu:** MCP ukotvení veřejných dat s datem platnosti
  - *Přemosťující lišta:* `Pojďme místo teorie otestovat všechny čtyři vrstvy na jedné reálné provozní krizi →`
- **Animace / kroky:** `0` ručních kroků `.frag`.
- **Anti-leak kontrola:** Snímek neobsahuje ani jediné číslo či spoiler ze scénáře Karel — čistě vymezuje platformní rozsah oproti zapojeným konektorům a staví most k `S04`.

---

### Navazující úpravy existujících snímků příběhu Karel (`S04`–`S16`)

Obsah, čísla, grafy, progresivní odhalování faktů i ověřené SVG scény dosavadních 13 snímků zůstávají **100% zachovány** a posouvají se na pozice **`S04`–`S16`** s těmito cílenými vylepšeními provázanosti:

| Nové ID | Původní ID | Název / role snímku | Cílená úprava pro napojení na úvod `S01`–`S03` |
|---|---|---|---|
| `S04` | `S01` | *Karel a dodávka, která nedorazí* (Hero scéna Zlín) | Změna tagu `<h1>` na `<h2 class="hero-h1">` (vizuálně totožná velikost a typografie, zachován sémantický invariant jediného `<h1>` v dokumentu na `S01`); štítek `Případová studie · Contoso Moravia a.s. (Zlín)` jasně otevírá praktickou část. |
| `S05` | `S02` | *Požár u Northwindu zastavuje klíčový konektor K-200* | Beze změny obsahu; časové okno v pultu posunuto o `+1:00`. |
| `S06` | `S03` | *Stejný model i dotaz. Roste pouze kontext Microsoft IQ.* | Do karet stupňů `karel-v1` až `karel-v4` jsou vloženy **autentické ikony příslušných IQ** (`Fabric IQ`, `Foundry IQ`, `Web IQ`, `Work IQ`) ve světlých mini-odznacích, aby publikum okamžitě propojilo pilíře ze `S02` s pořadím živého experimentu (`v1 → v2 → v3 → v4`). V `05:00` odtud startuje `karel-v0`. |
| `S07`–`S14` | `S04`–`S11` | Živé stupně `v0`, `v1`, `v2` (2 snímky), `v3`, `v4` (3 snímky) | Projekční obsah i všech 6 ručních kroků `.frag` (`S08`, `S12`, `S13`) beze změny; časová okna v řečnickém průvodci a pultu posunuta o `+1:00` (`05:00–31:00`) se zachováním plných délek všech živých čekání (`2 / 6 / 6 / 5 / 7 min`). |
| `S15` | `S12` | *Čtyři řízené konektory a ověřitelná stopa v Traces* | Volitelně doplněny drobné autentické odznaky 4 IQ ikon k příslušným 4 konektorovým blokům v architektonickém schématu (nebo zachován čistý 8uzlový SVG diagram při dodržení limitu `≤ 65 slov`); okno `31:00–33:00` (`2 min`). |
| `S16` | `S13` | *Kontext mění generického asistenta v odpovědného partnera* | Závěrečné propojení zpět k tezi ze `S01` (*Inteligence + Důvěra* v praxi); okno `33:00–35:00` (`2 min` vč. dotazů a rezervy). |

---

## 5. Kontrolní otázky pro nezávislou kritickou revizi (`06-intro-critical-review.md`)

Nezávislý kritik (v odděleném read-only kontextu, bez účasti na tvorbě tohoto návrhu) posoudí zejména:
1. **Věcnou věrnost vůči L200 PPTX:** Odpovídají tvrzení na `S01`–`S03` přesně obsahu `/Users/mimarusa/Downloads/Microsoft IQ - Customer Pitch Deck (L200).PPTX`? Nechybí podstatný koncept (např. *Ontology / OneLake*, *Agentic RAG*, *Workspaces / MCP*, *Governance / Agent 365*) nebo naopak nevzniklo nepodložené zobecnění?
2. **Přesnost a viditelnost ikon:** Jsou vybrané 4 zdroje ikon (`image79.png`, `image78.svg`, `image118.svg`, `slide12.xml Graphic 7`) skutečně ty správné ikony z L200 decku, hrozí u některé ořez, kolize SVG ID nebo slabý kontrast v `Dark`/`Light` režimu?
3. **Srozumitelnost, nepřekrývání a pořadí pilířů:** Je pro laického i odborného posluchače přechod `S01` → `S02` → `S03` → `S04`–`S06` plynulý, bez zbytečného opakování mezi `S02`, `S03` a `S06`? Nepůsobí rozdílné pořadí na `S02` (`Work → Fabric → Foundry → Web` dle L200 Slide 12) vs. v demu na `S06` (`Fabric → Foundry → Web → Work` dle stupňů `v1–v4`) zmatečně, pokud není vysvětleno?
4. **Hustota textu, česká typografie a 35minutový rozpočet:** Vejdou se `S01`–`S03` pohodlně pod `≤ 65 slov` i bez ořezu na `1280×720` / `1440×820`? Je posun živých oken o `+1:00` (`05:00` start `v0`, `33:00–35:00` závěr) realistický a konzistentní s runbookem?
