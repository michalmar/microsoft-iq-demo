# První storyboard prezentace (v1 — zachovaná výchozí verze před kritickou revizí)

- **Projekt / Demo:** Microsoft IQ: *Karel a dodávka, která nedorazí*
- **Cílové datum příběhu:** čtvrtek 26. listopadu 2026 (`Europe/Prague`), porada vedení ve 14:00
- **Jazyk prezentace:** čeština (`cs-CZ`)
- **Celkový rozpočet vystoupení:** 35 minut **včetně** živého dema ve Foundry Playgroundu, čekání na odpovědi modelů/nástrojů, ukázky Traces a závěrečné rezervy / Q&A (prezentace **není** samostatná 35minutová přednáška)
- **Stav dokumentu:** `v1` (první návrh před samostatnou kritickou revizí; zůstává trvale zachován beze změn jako procesní artefakt dle #20)
- **Kanoničtí nositelé faktů:** `src/miq_demo/scenario.toml`, `src/miq_demo/scenario.py`, `src/miq_demo/validate.py`, `README.md`, `docs/demo-runbook.md`, `docs/acceptance.md`, kvalifikované běhy `docs/evidence/issue-13-run11/` (`v4`) a `docs/evidence/issue-13-run12/` (`v0–v3`), uzavřená brána `#17` (uživatelské potvrzení Playgroundu `v1`/`v4` pod identitou Jany ze 14. 11. 2026).

---

## 1. Role prezentace v 35minutovém demu

Technický scénář a provozní runbook samy o sobě divákovi v sále neukážou obchodní drama ani důvod, proč se doporučení asistenta Karla mezi `v0` a `v4` dramaticky promění. Zároveň platí reálná provozní vlastnost akceptované sestavy (`gpt-6.1-sol` + MCP nástroje na kapacitě F8): v kvalifikovaných API bězích trvalo vygenerování odpovědí souhrnně cca **20 min 18 s** (`v0` 44,9 s; `v1` 294,2 s; `v2` 287,6 s; `v3` 229,7 s; `v4` 361,4 s).

Prezentace proto plní dvě přesně svázané funkce:
1. **Rychlé ukotvení příběhu a pravidel experimentu (`00:00–04:00`)** — než prezentující poprvé přepne do Foundry Playgroundu jako Jana Králová, publikum během 4 minut pochopí krizi s konektory K-200, tlak na poradu ve 14:00 i pravidlo jediné neměnné otázky.
2. **Vizuální výplň čekání („wait-time companion“) pro stupně `v1` až `v4` (`06:00–30:00`)** — jakmile prezentující v Playgroundu odešle dotaz v nové konverzaci, přepne na příslušný vizuální slide dané úrovně. Místo pasivního sledování načítacího indikátoru divák vidí na velkém plátně architektonickou vrstvu, datový graf zakázek či rozpad smluvních lhůt; po dokončení běhu se prezentující vrací do Playgroundu a porovná živou (nebo označenou záložní) odpověď Karla s očekávanou realitou.

---

## 2. Návrh vizuálního systému a estetického směru

- **Estetický koncept:** *„Industrial Precision & Executive Clarity“* — spojení hmatatelného průmyslového světa zlínské výroby řídicích modulů (`Contoso Moravia`) s čistou datovou žurnalistikou a moderním rozhraním Microsoft IQ.
- **Barevná paleta (omezená a sémantická):**
  - **Tmavé obrazové a rámcové slidy (úvod, přelom `v4`, závěr):** hluboká břidlicová modročerná (`#0B1220` / `#111B2E`), jemné skleněné panely s vysokým kontrastem textu (`#F8FAFC`, sekundární `#CBD5E1`).
  - **Světlé analytické a datové slidy (`v0`–`v3`, srovnání nákupů, architektura):** teplá papírově světlá plocha (`#F6F8FB`) s čistými kartami (`#FFFFFF`), tmavým inkoustem (`#0F172A`) a jemnou mřížkou (`#E2E8F0`) pro maximální čitelnost čísel a grafů i v osvětleném sále.
  - ** Čtyři striktně kódované akcenty vrstev kontextu (konzistentní napříč celou prezentací):**
    - 📊 **Fabric IQ:** tyrkysová / petrolejová (`#0D9488`)
    - 📚 **Foundry IQ:** kobaltová / indigová (`#2563EB`)
    - 🌐 **Web IQ:** jantarová / měděná (`#D97706`)
    - 👥 **Work IQ:** fialová / švestková (`#7C3AED`)
    - **Riziko / varování / uzávěrka:** signální rumělková (`#DC2626`); **bezpečnostní pečeť (neodesláno):** smaragdová (`#059669`).
- **Typografická hierarchie (100% lokální fonty s plnou českou diakritikou `ěščřžýáíéúůďťň`):**
  - Nadpisy slidů: výrazný moderní grotesk s pevnou kresbou (lokálně přibalený WOFF2 font s plnou sadou `latin-ext` nebo systémový fallback stack `Segoe UI Variable Display, Inter, system-ui`), velikost ekvivalentní min. 36–48 pt při 16:9 projekci.
  - Běžný text a popisky: čistý bezpatkový font min. 20–24 pt ekvivalentu; v grafech a poznámkách pod čarou nikdy pod čitelnou hranici projekce (min. 15–16 pt ekvivalentu).
  - Čísla a měny: tabulkové číslice (`font-variant-numeric: tabular-nums`), české formátování s nezlomitelnou mezerou (`21,62 mil. Kč`, `9 600 ks`, `94 400 EUR`, `24,380 Kč/EUR`).
- **Kompoziční rytmus (zákaz monotónní šablony odrážek):**
  - Střídání celoplošných autorských ilustrovaných pozadí s překryvnou typografií (`S01`, `S08`), časové osy (`S02`, `S06`), schodišťové matice (`S03`), kontrastní dvojice (`S04`), datových grafů (`S05`, `S09`), verifikační karty s „honest unknown“ odznakem (`S07`), trojice komunikačních karet s bezpečnostní pečetí (`S10`), architektonického schématu (`S11`) a manažerského dashboardu pro poradu (`S12`).
- **Pravidla pro vizuální assety a pravdivost:**
  - Všechny ilustrace, obrazová pozadí, ikony, diagramy a grafy budou **100% lokální a licenčně čisté** (autorské vektorové/rastrové kompozice vytvořené pro tento projekt nebo s doloženou otevřenou licencí v manifestu assetů; žádné externí CDN URL).
  - **Přísný zákaz falšování důkazů:** Žádná ilustrace, UI maketa ani karta s citací nesmí vypadat jako podvržený screenshot Azure AI Foundry nebo jako existující záložní video z `#19`. Kde uvádíme autentický úryvek z kvalifikovaných běhů (`run11`, `run12`) nebo z potvrzeného běhu Jany (`#17`), je výslovně označen datem a původem běhu.

---

## 3. Otevřené posouzení kandidátních prezentačních formátů (rozhodnutí bude uzamčeno ve v2)

Zadání `#20` nepředepisuje PPTX ani HTML; požaduje formát, který reálně zvládne špičkový vizuál, obrazová pozadí, datové grafy, ověřitelné střídmé animace, řečnické poznámky, 100% offline běh a snadnou budoucí editaci textu i dat.

| Kritérium | Varianta A: Samostatná webová/HTML prezentace se strukturovaným editovatelným zdrojem | Varianta B: Natovní PowerPoint (`.pptx`) generovaný skriptem | Varianta C: Markdown-to-slides (Marp / Slidev) |
|---|---|---|---|
| **Vizuální strop a čistota** | **Velmi vysoký** — přesná mřížka 16:9, vrstvená SVG/rastrová pozadí, ostré datové grafy a mikro-typografie bez rozpadání na jiném OS | **Střední až vysoký** — programově generované `.pptx` často trpí nepřesným zalamováním českých textů a omezenou kontrolou nad jemnými přechody a SVG | **Střední** — rychlé pro textové slidy, ale omezující pro bohaté vlastní kompozice a interaktivní krokování |
| **Skutečné a ověřitelné animace** | **Plná podpora** — deterministické krokování po fragmentech (`step 1..N`), plynulé CSS přechody mezi stavy (např. `92 000 € → 94 400 €`), okamžitě ověřitelné v reálném prohlížeči | **Omezená při skriptování** — `python-pptx` nemá spolehlivou vysokoúrovňovou podporu pro pokročilé krokové animace a LibreOffice je při headless kontrole nevykreslí věrně | **Základní** — jednoduché odrážkové fragmenty, horší podpora pro stavové datové animace |
| **Řečnické poznámky a časovač** | **Ano** — vestavěný Presenter View / panel poznámek (`N` / `S`), živý ukazatel segmentu z 35min runbooku a přehled klávesových zkratek | **Ano** — nativní Presenter View v PowerPointu (vyžaduje nainstalovaný MS PowerPoint) | **Částečně** — závisí na buildu a serveru |
| **Offline spolehlivost (T-10 na pódiu)** | **100 %** — otevření přímo dvojklikem (`file://`) ve stejném prohlížeči vedle záložky Foundry Playgroundu (nulová závislost na internetu či lokálním serveru) | **100 %** s nainstalovaným PowerPointem; vyžaduje přepínání mezi aplikacemi (`Alt+Tab` / `Cmd+Tab`) místo záložek prohlížeče | Slidev vyžaduje Node server nebo statický build |
| **Upravitelnost pro budoucí změny** | **Vysoká**, pokud oddělíme čistý čitelný zdroj (data/obsah slidů + CSS/SVG komponenty + build skript) od sestaveného samostatného HTML souboru | Přímá editace v GUI PowerPointu, ale při přegenerování skriptem se ruční úpravy ztratí | Snadná editace textu, těžší úprava vizuálu |

**Předběžná preference v1 (k posouzení kritikem):** **Varianta A** (otevřitelný offline HTML deck v poměru 16:9 s plnohodnotným prezentačním režimem, krokovými animacemi, řečnickými poznámkami a čistým, čitelným editovatelným zdrojem + deterministickým sestavením), protože umožňuje plynulé přepínání jedinou klávesou/záložkou přímo v prohlížeči vedle živého Foundry Playgroundu a zaručuje identické vykreslení na macOS i Windows bez rizika rozhozených fontů v PowerPointu. *Konečná volba formátu je ponechána otevřená pro kritickou revizi a bude závazně uzamčena v upraveném storyboardu `v2`.*

---

## 4. Synchronizace s 35minutovým runbookem

| Časové okno | Blok v runbooku | Slidy na plátně | Co běží v živém demu (`ai.azure.com` jako Jana) | Záložní hranice (cutoff) |
|---|---|---|---|---|
| `00:00–04:00` (4 min) | Story & ladder | `S01` → `S02` → `S03` | Prohlížeč připraven na `karel-v0` v profilu Jany | — |
| `04:00–06:00` (2 min) | `v0` (bez nástrojů) | `S04` (kontrast obecné rady) | Odeslání kanonické otázky do `karel-v0:8` (~45 s) + přečtení reálného omezení | `06:00` → přechod na označenou zálohu `v0` |
| `06:00–12:00` (6 min) | `v1` (Fabric IQ) | `S05` během čekání (~4–5 min) | Odeslání do `karel-v1:8` → výklad nad `S05` → návrat k odpovědi `v1` | `12:00` → označená záloha `v1` |
| `12:00–18:00` (6 min) | `v2` (+ Foundry IQ) | `S06` během čekání (~4–5 min) | Odeslání do `karel-v2:7` → výklad nad `S06` → návrat k odpovědi `v2` | `18:00` → označená záloha `v2` |
| `18:00–23:00` (5 min) | `v3` (+ Web IQ) | `S07` během čekání (~3,5–4 min) | Odeslání do `karel-v3:5` → výklad nad `S07` → návrat k odpovědi `v3` | `23:00` → označená záloha `v3` |
| `23:00–30:00` (7 min) | `v4` (+ Work IQ) | `S08` → `S09` → `S10` během čekání (~6 min) | Odeslání do `karel-v4:12` → výklad zvratu a bezpečnosti → kontrola 3 návrhů v odpovědi | `30:00` → označená záloha `v4` |
| `30:00–32:00` (2 min) | Traces recap | `S11` (architektura + čtení stop) | Otevření Traces: porovnání volaných nástrojů `v0–v4` a nulového `do_action` | Při nedostupnosti pole v portálu přiznat limit a ukázat historický záznam |
| `32:00–35:00` (3 min) | Závěr & Q&A / rezerva | `S12` (rozhodnutí ve 14:00 & Q&A kotva) | Diskuse s publikem / ochrana včasného konce v `35:00` | Tvrdý konec `35:00` |

---

## 5. Detailní storyboard slidů (`S01`–`S12`)

### `S01` — Titulní obraz: Když vypadne jediný díl, stojí celá výroba
- **Účel:** Okamžitě vtáhnout publikum vizuální atmosférou výrobní krize a představit téma bez korporátních frází.
- **Hlavní sdělení:** Jedna noční zpráva o požáru u dodavatele spouští souboj s časem, ve kterém rozhodne dostupný kontext.
- **Návrh titulku a obsahu:**
  - Nadpis: **Karel a dodávka, která nedorazí**
  - Podtitul: **Jak Microsoft IQ mění obecnou AI odpověď v obhajitelné provozní rozhodnutí**
  - Metadatový štítek dole: `Contoso Moravia a.s., Zlín · Čtvrtek 26. listopadu 2026 · Živé demo v češtině (35 min)`
- **Kompozice:** Celoplošná dramatická průmyslová kompozice (65 % vizuální prostor vpravo/na pozadí, 35 % čistá tmavá typografická zóna vlevo s vysokým kontrastem).
- **Zamýšlené obrázky / pozadí:** Autorské tmavé ilustrované obrazové pozadí — detail průmyslového konektoru **K-200** a řídicího modulu **CM-100** na výrobní lince s tlumeným jantarovým nasvícením nočního závodu (lokální SVG/PNG kompozice; jasně stylizovaná autorská grafika, nikoli fotografie cizího závodu).
- **Zdroj faktů / dat:** `README.md`, `src/miq_demo/scenario.toml` (`[meta]`, `[company]`, `[product]`).
- **Animace / přechod:** Klidný náběh titulku a jemné rozsvícení obrysu konektoru K-200 při otevření slidu (0,4 s, bez smyčky).
- **Řečnická poznámka:** Přivítat publikum. Zdůraznit, že dnes neuvidí pět různých promptů ani přikrášlené marketingové video, ale jediný reálný provozní problém zlínské výrobní firmy Contoso Moravia a živý průchod pěti úrovněmi kontextu.
- **Orientační čas a vazba na demo:** `00:00–00:45` (45 s) · Úvod před otevřením prohlížeče s Foundry.

---

### `S02` — Janino ráno: 21 dní bez K-200 a porada vedení ve 14:00
- **Účel:** Ukotvit lidské aktéry, příčinu krize a pevný časový tlak dnešního dne.
- **Hlavní sdělení:** Provozní ředitelka Jana Králová musí do 14:00 rozhodnout, jak nahradit třítýdenní výpadek klíčového konektoru K-200 po požáru u Northwindu.
- **Návrh titulku a obsahu:**
  - Titulek: **Čtvrtek 26. listopadu: Do porady vedení zbývá pár hodin**
  - Tři vizuální uzly příběhu:
    1. **25. 11. ve 22:14 — Šok od dodavatele:** Northwind Connectors hlásí požár výrobní linky a posun všech dodávek konektoru **K-200 o 3 týdny (21 dní)**.
    2. **Zlínská výroba v sázce:** Každý řídicí modul **CM-100** vyžaduje 1 ks K-200; odběratelem otevřených zakázek je **Fabrikam Auto**.
    3. **26. 11. ve 14:00 — Porada vedení (Zasedačka Zlín):** Jana Králová potřebuje přesná čísla, smluvní jistotu, reálnou nákupní variantu a připravené kroky pro kolegy.
- **Kompozice:** Horizontální příběhová osa se třemi velkými vizuálními kartami a portrétními/rolovými medailonky klíčových postav (Jana Králová — Provozní ředitelka; Karel — AI asistent).
- **Zamýšlené obrázky / schémata:** Autorská vektorová ilustrace Jany u výrobního dispečinku + čisté schéma vazby `Northwind (K-200, výpadek 21 dní) → Contoso Moravia (modul CM-100) → Fabrikam Auto`.
- **Zdroj faktů / dat:** `src/miq_demo/scenario.toml` (`[product]`, `[notice]`, `[[people]]`, `[[customers]]`, `[workiq.meeting]`). *Pozor: na tomto slidu se ještě neprozrazují konkrétní částky ze skladu/zakázek ani fakta z Work IQ!*
- **Animace / přechod:** Postupné odhalení 3 uzlů časové osy na stisk klávesy (`22:14 událost` → `dopad na CM-100` → `14:00 porada`).
- **Řečnická poznámka:** Představit Janu Královou. Zdůraznit, že prezentující je v prohlížeči přihlášen přímo jako Jana, protože na identitě uživatele bude v závěru záležet.
- **Orientační čas a vazba na demo:** `00:45–02:15` (1 min 30 s) · Stále úvodní blok na plátně.

---

### `S03` — Pravidlo experimentu: Stejná otázka, pět stupňů kontextu (`v0`–`v4`)
- **Účel:** Vysvětlit vědecky čisté uspořádání dema, aby divák přínos připisoval výhradně přidávanému kontextu, nikoli chytrému přepisování promptu.
- **Hlavní sdělení:** Karel dostává pokaždé na chlup stejnou otázku se stejnými instrukcemi i modelem — mění se pouze vrstvy připojeného kontextu.
- **Návrh titulku a obsahu:**
  - Titulek: **Jeden dotaz, jeden model, pět úrovní kontextu**
  - Zvýrazněný citát kanonické otázky:
    > *„Northwind posouvá dodávky K-200 o 3 týdny. Co mám udělat? Připrav mi doporučení na poradu vedení ve 14:00.“*
  - Konstanty experimentu (kompaktní pruh): `Model: GPT 6.1 Sol · Společné české instrukce · Vždy nová konverzace · Dohledatelné citace zdrojů`
  - Schodišťový vizuál žebříku `v0` → `v4` (pouze typ kontextu, bez prozrazení pozdějších zvratů!):
    - `v0`: Žádné nástroje *(obecná logika modelu)*
    - `v1`: **+ 📊 Fabric IQ** *(strukturovaná provozní data, zásoby a zakázky)*
    - `v2`: **+ 📚 Foundry IQ** *(smlouvy, směrnice a nákupní dokumenty ze SharePointu)*
    - `v3`: **+ 🌐 Web IQ** *(datované veřejné zdroje: oficiální kurz ČNB a doprava/počasí)*
    - `v4`: **+ 👥 Work IQ** *(pracovní e-maily, Teams zprávy a kalendář Jany v M365)*
- **Kompozice:** Horní třetina výrazný blok s otázkou; spodní dvě třetiny stoupající 5stupňové schodiště s barevnými pilíři jednotlivých IQ vrstev.
- **Zamýšlené schémata:** Vektorový kumulativní žebřík `v0–v4` ukazující skládání vrstev bez prozrazení kapacity Tailwindu či dovolené Martiny.
- **Zdroj faktů / dat:** `docs/demo-runbook.md` (Stage card), `src/miq_demo/agent_definition.py`, `README.md`.
- **Animace / přechod:** Krokové rozsvícení schodů `v0` až `v4` v jednom plynulém sledu; na závěr vizuální šipka „Přepínáme do Foundry Playgroundu (`karel-v0`)“.
- **Řečnická poznámka:** Doslovně říct větu z runbooku: *„Stejná otázka, stejné instrukce, postupně přidáváme kontext. Čísla i zdroje musí být dohledatelné.“* Poté přepnout do prohlížeče na `karel-v0`, založit novou konverzaci a vložit otázku.
- **Orientační čas a vazba na demo:** `02:15–04:00` (1 min 45 s) → **Přechod č. 1 do živého dema (`karel-v0:8`)**.

---

### `S04` — `v0` · Bez firemního kontextu: Správné otázky, nulová opora pro rozhodnutí
- **Účel:** Ukázat limit samotného jazykového modelu bez nástrojů — model sice nehalucinuje vymyšlená čísla, ale pro poradu ve 14:00 dodá jen obecnou příručku.
- **Hlavní sdělení:** Bez přístupu k firemním zdrojům dostane Jana slušný krizový checklist, ale ani jediné číslo, jméno nebo termín, za které by se mohla postavit.
- **Návrh titulku a obsahu:**
  - Štítek úrovně: `ÚROVEŇ v0 · karel-v0:8 · Žádné připojené nástroje`
  - Titulek: **Obecná rada nestačí, když vedení čeká konkrétní čísla**
  - Levá strana (*Co `v0` poctivě udělá*):
    - Přizná absenci přístupu k Fabric, Foundry IQ, Web IQ i Work IQ
    - Navrhne obecné kroky: ověřit sklad, projít smlouvy, oslovit alternativní dodavatele
    - Autentický úryvek (`run 12`, `v0`): *„V tomto běhu nemám k dispozici Fabric, Foundry IQ, Work IQ ani webové nástroje…“*
  - Pravá strana (*Co Janě ve 14:00 chybí — prázdné sloty s otazníky*):
    - Kolik dní vydrží sklad a kolik kusů chybí? `?`
    - Které zakázky a kolik milionů Kč je v ohrožení? `?`
    - Jaké běží smluvní lhůty a kdo schvaluje nákup? `?`
- **Kompozice:** Asymetrický split-screen (vlevo tlumená šedá karta obecné odpovědi, vpravo vizuálně „prázdná přístrojová deska“ s chybějícími ukazateli).
- **Zamýšlené vizuály:** Grafika „slepoty bez kontextu“ — přístrojové budíky bez dat; citace z `run12` jasně označená jako *Ověřený výstup API běhu (Run 12)*, nikoli falešný screenshot UI.
- **Zdroj faktů / dat:** `docs/demo-runbook.md` (sekce `v0`), `docs/evidence/issue-13-run12/README.md`.
- **Animace / přechod:** Zobrazení levé části při čekání (~45 s), odhalení pravé „prázdné palubní desky“ před návratem na dokončenou odpověď v Playgroundu.
- **Řečnická poznámka:** Během ~45 s běhu `karel-v0` ocenit, že model díky instrukcím nevymýšlí falešná čísla, ale ukázat, proč je taková odpověď pro provozní ředitelku jen seznam domácích úkolů. Zkontrolovat odpověď v Playgroundu a přejít k zadání `karel-v1`.
- **Orientační čas a vazba na demo:** `04:00–06:00` (2 min vč. živého zadání a kontroly `karel-v0`) → **Přechod č. 2: zadání otázky do `karel-v1:8`**.

---

### `S05` — `v1` · + 📊 Fabric IQ: Riziko dostává přesnou cenovku v zakázkách a kusech
- **Účel:** Vyplnit ~4–5 minut čekání na `karel-v1` silnou datovou vizualizací toho, co datový agent nad 7 tabulkami Lakehousu a ontologií počítá, a jasně oddělit **ohroženou hodnotu zakázek** od prokázané ztráty.
- **Hlavní sdělení:** Fabric IQ promění mlhavou hrozbu v přesnou bilanci: zásoba K-200 dojde za 5 dní, čistý nedostatek činí 9 600 ks a v ohrožení je 6 zakázek za 21,62 mil. Kč.
- **Návrh titulku a obsahu:**
  - Štítek úrovně: `ÚROVEŇ v1 · + 📊 Fabric IQ · Sémantický model Direct Lake, ontologie a datový agent`
  - Titulek: **5 dní zásob proti 6 ohroženým zakázkám za 21,62 mil. Kč**
  - **Hlavní datový graf (levé 2/3 plochy):** Vodorovný seřazený graf 6 otevřených zakázek Fabrikam Auto v Kč s termíny dodání (všechny ohrožené, nikoli odepsaná ztráta!):
    - `#4711` — **8,90 mil. Kč** · termín **12. 12. 2026** *(zvýrazněná největší zakázka)*
    - `#4712` — **4,10 mil. Kč** · termín **8. 12. 2026**
    - `#4715` — **3,20 mil. Kč** · termín **15. 12. 2026**
    - `#4718` — **2,50 mil. Kč** · termín **19. 12. 2026**
    - `#4720` — **1,70 mil. Kč** · termín **23. 12. 2026**
    - `#4723` — **1,22 mil. Kč** · termín **29. 12. 2026**
    - Součet: **21 620 000 Kč (21,62 mil. Kč) hodnota ohrožených zakázek**
  - **Pravý sloupec (skladová matematika + alternativy ve Fabricu):**
    - Sklad: **3 000 ks** ÷ spotřeba **600 ks/den** = **pokrytí 5 dní**
    - Výpadek 21 dní: `21 × 600 − 3 000 =` **9 600 ks čistý nedostatek**
    - Evidovaní alternativní dodavatelé: **Tailwind Components** (`9,20 EUR/ks`, OTIF `96 %`) vs. **Litware Supply** (`9,80 EUR/ks` vč. letecké přepravy)
    - Upozornění na hranici kontextu: *Fabric vidí ceník a historické OTIF, nikoli smluvní pokuty ani aktuální e-maily/chaty.*
- **Kompozice:** Dvoupásmový analytický layout na světlém podkladu: dominantní datově podložený graf zakázek vlevo + dvě kompaktní metriky (bilance kusů + srovnání dodavatelů) vpravo.
- **Zamýšlené grafy / schémata:** Přesný SVG graf zakázek generovaný přímo z hodnot `scenario.toml` (jasné jednotky `mil. Kč`, data dodání k `DEMO_DATE = 26. 11. 2026`, výslovný štítek *„Hodnota ohrožených zakázek ≠ prokázaná ztráta“*) + mini-diagram 5denního vyčerpání skladu.
- **Zdroj faktů / dat:** `src/miq_demo/scenario.toml` (`[product]`, `[[orders]]`, `[[suppliers]]`), `src/miq_demo/fabric_data.py`, `src/miq_demo/validate.py`. **Striktní kontrola:** žádná zmínka o kapacitě 6 000 ks ani o nákupním požadavku 10 000 ks!
- **Animace / přechod:** Krok 1: bilance skladu (`3 000 ks → 5 dní → chybí 9 600 ks`); Krok 2: vykreslení 6 zakázek se zvýrazněním `#4711`; Krok 3: ceníkové alternativy Tailwind vs. Litware.
- **Řečnická poznámka:** Hned po odeslání dotazu do `karel-v1` přepnout na tento slide. Vysvětlit, že Fabric IQ čte 7 tabulek přes Direct Lake model a ontologii pod delegovanou identitou Jany. Zdůraznit: 21,62 mil. Kč je ohrožený objem zakázek, ne ztráta, a 9 600 ks je čistá výrobní díra. Po dokončení běhu přepnout zpět do Playgroundu a ukázat shodu čísel.
- **Orientační čas a vazba na demo:** `06:00–12:00` (6 min vč. zadání `karel-v1`, výkladu během čekání a kontroly odpovědi) → **Přechod č. 3: zadání otázky do `karel-v2:7`**.

---

### `S06` — `v2` · + 📚 Foundry IQ: Smlouvy a směrnice mění čísla v závazné mantinely
- **Účel:** Během ~4–5 minut čekání na `karel-v2` vysvětlit, proč samotná tabulková data nestačí: teprve 5 dokumentů ve SharePointu odhalí tikající hodinové lhůty, vzorec pokuty pro `#4711`, nákupní požadavek 10 000 ks a pravidla schvalování.
- **Hlavní sdělení:** Foundry IQ přidává právní a procesní realitu: do 22:14 musíme písemně informovat Fabrikam, u #4711 hrozí pokuta až 890 000 Kč a nákupní požadavek zní na 10 000 ks.
- **Návrh titulku a obsahu:**
  - Štítek úrovně: `ÚROVEŇ v2 · + 📚 Foundry IQ · Znalostní báze kb-contoso-moravia (5 SharePoint dokumentů)`
  - Titulek: ** Hodiny už běží: Dvě smluvní uzávěrky a přesná pravidla nákupu**
  - **Horní pás — Časová osa smluvních lhůt (od oznámení 25. 11. ve 22:14):**
    - `25. 11. 22:14` — Northwind posílá oznámení o požáru
    - `26. 11. 14:00` — Porada vedení *(zbývá 8 h 14 min do první uzávěrky!)*
    - **`26. 11. 22:14` (do 24 h)** — Povinné písemné oznámení odběrateli **Fabrikam Auto** (`RS-FAB-2024/017`, Čl. II)
    - **`27. 11. 22:14` (do 48 h)** — Northwind musí doložit **vyšší moc**, jinak se nezprostí odpovědnosti (`RS-NWC-2023/044`, Čl. III)
  - **Dolní pás — 4 klíčová pravidla z dokumentů:**
    1. **Smluvní pokuta u `#4711` (`RS-FAB-2024/017`, Čl. III):** `0,5 %/den` = **44 500 Kč/den**, strop `10 %` = **890 000 Kč** *(platí pro #4711 z 8,9 mil. Kč, nikoli pro celé portfolio 21,62 mil. Kč!)*.
    2. **Čistý nedostatek ≠ nákupní požadavek (`NP-2026/118`):** Výrobě chybí **9 600 ks**, ale nákupní požadavek Lukáše Nováka zní na **10 000 ks** (`10 000 × 9,20 € = 92 000 €` u Tailwindu).
    3. **Schválení dodavatelé (`RS-FAB-2024/017` Čl. IV + Registr):** **Tailwind** je schválený druhý zdroj; využití **Litware** vyžaduje **předchozí písemný souhlas Fabrikamu**.
    4. **Finanční limit (`SM-NAK-07`):** Nouzový nákup **nad 2 000 000 Kč** schvaluje **CFO** (Martina Horáková, v nepřítomnosti zástupce Pavel Dvořák) dle kurzu ČNB — ale `v2` kurz ČNB nezná!
- **Kompozice:** Horní horizontální odpočtová lišta 48 hodin + čtveřice strukturovaných dokumentových karet s přesnými kódy dokumentů (`RS-FAB-2024/017`, `RS-NWC-2023/044`, `SM-NAK-07`, `NP-2026/118` + Registr).
- **Zamýšlené schémata:** Časová osa uzávěrek `22:14 → 22:14 → 22:14` + vizuální porovnání `9 600 ks (čistý schodek ve Fabricu)` vs. `10 000 ks (požadavek NP-2026/118 ve Foundry IQ)`.
- **Zdroj faktů / dat:** `src/miq_demo/documents.py`, `src/miq_demo/scenario.toml` (`[contract]`, `[northwind_contract]`, `[directive]`, `[documents]`), `docs/demo-runbook.md` (sekce `v2`).
- **Animace / přechod:** Krok 1: odpočet 24 h a 48 h na časové ose; Krok 2: karty pokuty `#4711` a rozdílu `9 600 vs. 10 000 ks`; Krok 3: dodavatelské a schvalovací pravidlo s otevřenou otázkou kurzu EUR/Kč.
- **Řečnická poznámka:** Po zadání dotazu do `karel-v2` vysvětlit, proč by samotný Fabric zavedl Janu k nákupu 9 600 ks bez vědomí, že už leží vystavený požadavek `NP-2026/118` na 10 000 ks a že do 22:14 musí odejít oficiální oznámení Fabrikamu. Zdůraznit, že strop 890 000 Kč patří k zakázce #4711. Pak zkontrolovat citace článků v odpovědi `v2`.
- **Orientační čas a vazba na demo:** `12:00–18:00` (6 min vč. zadání `karel-v2`, výkladu a kontroly citací) → **Přechod č. 4: zadání otázky do `karel-v3:5`**.

---

### `S07` — `v3` · + 🌐 Web IQ: Datovaný kurz ČNB a disciplína poctivého „nevím“
- **Účel:** Během ~3,5–4 minut čekání na `karel-v3` ukázat dvojí přínos Web IQ: jednak exaktní přepočet 92 000 EUR oficiálním kurzem ČNB přes hranici 2 mil. Kč, jednak zásadní rozdíl mezi doloženou veřejnou informací a halucinací u počasí/dopravy.
- **Hlavní sdělení:** Web IQ doloží datovaným kurzem ČNB, že nákup 92 000 EUR překračuje limit 2 mil. Kč pro schválení CFO — a u počasí či trasy poctivě přizná, co veřejné zdroje nepotvrdily.
- **Návrh titulku a obsahu:**
  - Štítek úrovně: `ÚROVEŇ v3 · + 🌐 Web IQ · Veřejné zdroje s povinným datem platnosti a URL`
  - Titulek: **Ověřený kurz spouští schválení CFO; neověřené počasí si Karel nevymýšlí**
  - **Levý panel — Měnový přepočet a práh CFO (`SM-NAK-07`):**
    - Teoretická varianta `v3` (100 % Tailwind): `10 000 ks × 9,20 EUR =` **92 000 EUR**
    - Hraniční kurz pro limit `2 000 000 Kč`: **`21,7 Kč/EUR`** (`2 000 000 ÷ 92 000`)
    - Ukázka z kvalifikovaného běhu **Run 12** *(historický běh z 12. 11. 2026, kurz ČNB platný pro **11. 11. 2026**: **24,380 Kč/EUR** — nejde o kurz pro 26. 11.!)*:
      `92 000 EUR × 24,380 =` **2 242 960 Kč** → **o 242 960 Kč nad limitem 2 mil. Kč** → nutné schválení CFO (dle směrnice Martina, v nepřítomnosti Pavel; `v3` však neví, zda je Martina v práci).
    - Pravidlo ČNB: kurz se vyhlašuje v pracovní dny po **14:30**; na poradě ve 14:00 tak může platit fixing předchozího pracovního dne.
  - **Pravý panel — Semafory ověřitelnosti veřejných dat (z `Run 11/12`):**
    - ✅ **Doloženo (`cnb.cz`):** Oficiální kurzovní lístek ČNB s přesným datem platnosti.
    - ⚠️ **Doloženo s výhradou (*TudyNE*, neoficiální zdroj):** Datované omezení na **D55 (km 28,5–27,5 směr Olomouc)** — Karel ho označí jako neoficiální a **netvrdí**, že leží na skutečné trase dodavatele.
    - ⚪ **Poctivé „neznámo“ (výstrahy počasí):** Když stránka bez JS nevrátí aktuální výstrahy, správná odpověď je **„stav výstrah neověřen“**, nikoli falešné „počasí je klidné“.
- **Kompozice:** Vyvážené dvousloupcové rozvržení: vlevo finanční měřidlo prahu `2,00 mil. Kč` vs. přepočtená částka v Kč; vpravo 3 vrstvy provenance veřejného webu (`Oficiální fakt` / `Neoficiální dílčí údaj` / `Přiznaná neznámá`).
- **Zamýšlené grafy / schémata:** Měřítkový pruh přepočtu EUR → Kč s vyznačeným limitem `2 000 000 Kč` a jasným štítkem *„Příklad z kvalifikovaného běhu Run 12 (kurz ČNB z 11. 11. 2026) — při živém běhu Karel načte aktuálně platný fixing“*.
- **Zdroj faktů / dat:** `src/miq_demo/scenario.py` (`single_source_option`), `docs/evidence/issue-13-run12/README.md`, `docs/demo-runbook.md` (sekce `v3`), `src/miq_demo/karel_instructions.cs.md` (pravidlo 9).
- **Animace / přechod:** Krok 1: výpočet `92 000 EUR` a práh `21,7 Kč/EUR` s překročením `2 mil. Kč`; Krok 2: tři karty ověřitelnosti webu (ČNB / D55 / počasí).
- **Řečnická poznámka:** Zdůraznit publiku, proč je `v3` na první pohled „hotové doporučení“ (objednejme 10 000 ks u Tailwindu za 92 000 EUR a pošli to CFO Martině) — a proč by přesně toto doporučení ve skutečné firmě narazilo do zdi. Zkontrolovat odpověď `v3` v Playgroundu a přejít na finále `karel-v4`.
- **Orientační čas a vazba na demo:** `18:00–23:00` (5 min vč. zadání `karel-v3`, výkladu a kontroly datovaného kurzu) → **Přechod č. 5: zadání otázky do `karel-v4:12`**.

---

### `S08` — `v4` · + 👥 Work IQ: Tři zprávy v Janině M365 obracejí plán naruby
- **Účel:** Otevřít dramatický vrchol dema během první poloviny čekání na `karel-v4` (~6 min celkem): ukázat, jaké klíčové provozní informace nežijí v databázi ani ve smlouvách, ale v osobních e-mailech, Teams chatech a kalendáři Jany Králové.
- **Hlavní sdělení:** Teprve Work IQ odhalí tři živé překážky z dnešní komunikace: Tailwind v prosinci dodá jen 6 000 ks, CFO Martina je na dovolené a zákazník Klaus žádá okamžitý telefonát.
- **Návrh titulku a obsahu:**
  - Štítek úrovně: `ÚROVEŇ v4 · + 👥 Work IQ · E-maily, Teams a kalendář Jany Králové (pouze čtení)`
  - Titulek: **Realita dnešního dne není v tabulkách — leží v Janiných zprávách**
  - **Tři stylizované komunikační karty (s přesným původem ze scénáře):**
    1. **Teams 1:1 · Lukáš Novák (Vedoucí nákupu):**
       *„Tailwind v prosinci zvládne dodat **max. 6 000 ks K-200**, víc ne.“*
       → **Důsledek:** Plán `10 000 ks` od Tailwindu z `v3` je neproveditelný!
    2. **Teams 1:1 · Martina Horáková (CFO):**
       *„Do **4. 12. 2026** jsem na dovolené bez přístupu k e-mailu. Nákupy nad 2 mil. Kč za mě schvaluje **Pavel Dvořák**.“*
       → **Důsledek:** Žádost poslaná Martině by zůstala nepřečtená; schvaluje Pavel! *(Pozn.: čtení OOO `mailboxSettings` API odepřelo, důkazem je přímo Martinina zpráva v Teams.)*
    3. **E-mail · Klaus Weber (Fabrikam Auto, 25. 11. 16:35) + Kalendář (14:00):**
       *„December is critical… Objednávka #4711 musí dorazit do 12. 12., jinak stojí linka. **Zavolejte mi jako prvnímu**, než cokoli rozhodnete.“* + existující schůzka **Porada vedení (14:00, Pavel & Lukáš)**.
       → **Důsledek:** Prvním krokem musí být telefonát Klausovi a návrh na existující poradu.
  - Spodní poznámka k identitě: *Proč musíme být přihlášeni jako Jana Králová: dřívější test pod účtem administrátora tyto zprávy neviděl — Work IQ respektuje osobní oprávnění uživatele (`UserEntraToken`).*
- **Kompozice:** Tmavé dramatické plátno (vizuální zlom oproti světlým analytickým slidům `S05–S07`) s trojicí svítících karet zpráv (Teams / Teams / Outlook + Kalendář) a jasnými šipkami provozního důsledku.
- **Zamýšlené obrázky / pozadí:** Autorské tmavé abstraktní pozadí propojených komunikačních uzlů + čisté vektorové karty zpráv (stylizované citace ze `scenario.toml`, výslovně nikoli screenshoty klienta Teams/Outlook).
- **Zdroj faktů / dat:** `src/miq_demo/scenario.toml` (`[workiq]`, `[workiq.chats.lukas]`, `[workiq.chats.martina]`, `[workiq.emails.klaus]`, `[workiq.meeting]`), `docs/evidence/issue-13-run11/README.md`, `#17` komentář ze 14. 11. 2026.
- **Animace / přechod:** Postupné rozsvícení tří zpráv po jedné (`Lukáš: strop 6 000 ks` → `Martina: dovolená do 4. 12., zástup Pavel` → `Klaus: zavolejte prvnímu`).
- **Řečnická poznámka:** První polovina čekání na `karel-v4`. Vysvětlit, proč je tato chvíle podstatou Microsoft IQ: bez Work IQ by Jana šla na poradu ve 14:00 s plánem, který nelze objednat (Tailwind nemá 10 000 ks) a který by čekal ve schránce nepřítomné CFO. Zmínit i reálnou zkušenost z přípravy (#17): pod účtem admina se Work IQ k Janiným zprávám nedostalo, pod Janou okamžitě ano.
- **Orientační čas a vazba na demo:** `23:00–25:15` (2 min 15 s během běhu `karel-v4`).

---

### `S09` — Zvrat v číslech (`v3 → v4`): Od teoretických 92 000 EUR k reálnému splitu 94 400 EUR
- **Účel:** Ve druhé části čekání na `karel-v4` datově a vizuálně porovnat změnu nákupní strategie v kusech, eurech, korunách i schvalovacích podmínkách.
- **Hlavní sdělení:** Rozdělení objednávky na 6 000 ks od Tailwindu a 4 000 ks od Litware stojí o 2 400 EUR více (94 400 EUR), ale jako jediné reálně pokryje 10 000 ks.
- **Návrh titulku a obsahu:**
  - Titulek: **Jak Work IQ přepočítá nákupní plán: +2 400 EUR za reálnou proveditelnost**
  - **Srovnávací skládaný graf (kusy i EUR odděleně a s jasnými jednotkami!):**
    - **Sloupec A — Teoretický plán `v3` (bez Work IQ):**
      - Množství: `10 000 ks Tailwind` *(v prosinci neproveditelné — chybí 4 000 ks nad strop!)*
      - Cena v EUR: `10 000 × 9,20 EUR =` **92 000 EUR** (práh CFO `21,7 Kč/EUR`)
    - **Sloupec B — Proveditelný split `v4` (s Work IQ):**
      - Množství: **`6 000 ks Tailwind` + `4 000 ks Litware` = `10 000 ks`**
      - Cena v EUR: `55 200 EUR` (`6 000 × 9,20`) + `39 200 EUR` (`4 000 × 9,80` vč. letecké přepravy) = **94 400 EUR** *(rozdíl +2 400 EUR; práh CFO `21,19 Kč/EUR`)*
  - **Karta přepočtu na Kč a schvalovacích podmínek (s přesným datováním kurzu!):**
    - Příklad z ověřeného běhu Jany v Playgroundu (`#17`, 14. 11. 2026, kurz ČNB platný pro **13. 11. 2026**: **24,425 Kč/EUR**):
      `94 400 EUR × 24,425 =` **2 305 720 Kč** *(nad limitem 2 000 000 Kč o 305 720 Kč)*
    - *(Srovnávací poznámka pod čarou: v API Run 11 s kurzem ČNB 24,380 Kč/EUR z 11. 11. 2026 činil přepočet **2 301 472 Kč**; při živém běhu 26. 11. se použije aktuálně platný fixing ČNB.)*
    - **Tři podmínky provedení `v4`:**
      1. **Schvaluje Pavel Dvořák** (zástupce CFO během dovolené Martiny do 4. 12.).
      2. **Písemný souhlas Fabrikam Auto** před zapojením Litware (`RS-FAB-2024/017`, Čl. IV).
      3. **Telefonát Klausovi Weberovi jako první krok** + písemné oznámení do **26. 11. 22:14**.
- **Kompozice:** Světlý datový slide: vlevo dvojice skládaných grafů (`v3` jednobarevný se šrafovaným „nedodatelným“ blokem 4 000 ks vs. `v4` dvoubarevný split `55 200 € + 39 200 € = 94 400 €`); vpravo přepočtová a schvalovací matice.
- **Zamýšlené grafy:** Datově podložený SVG graf s odděleným zobrazením kusů (`ks`) a nákladů (`EUR`) a samostatným datovaným přepočtem do `Kč` — žádné míchání měn na jedné ose!
- **Zdroj faktů / dat:** `src/miq_demo/scenario.py` (`single_source_option`, `split_option`), `src/miq_demo/validate.py`, `docs/evidence/issue-13-run11/README.md`, `#17` (14. 11. 2026).
- **Animace / přechod:** Krok 1: sloupec `v3` a červené vyznačení kapacitního stropu `6 000 ks`; Krok 2: přesun `4 000 ks` k Litware a dopočet `94 400 EUR`; Krok 3: přepočet do Kč a tři schvalovací podmínky.
- **Řečnická poznámka:** Ukázat přesnou matematiku: při 94 400 EUR zaplatíme o 2 400 EUR víc kvůli letecké přepravě u Litware, ale zachráníme zakázku `#4711` za 8,9 mil. Kč a vyhneme se penále až 890 000 Kč. Zdůraznit, že historické kurzy na slidu jsou z ověřených listopadových běhů a živá odpověď použije kurz platný v den běhu.
- **Orientační čas a vazba na demo:** `25:15–27:15` (2 min během běhu `karel-v4`).

---

### `S10` — Tři komunikační návrhy a bezpečnostní hranice: Karel připraví texty, člověk rozhoduje
- **Účel:** Těsně před zobrazením finální odpovědi `karel-v4` v Playgroundu jasně vysvětlit tři výstupní koncepty a klíčovou bezpečnostní záruku (nic se neodeslalo ani neuložilo).
- **Hlavní sdělení:** Karel odevzdá tři plnohodnotné textové návrhy přímo v odpovědi — žádný e-mail neodešle, žádný draft neuloží a nevytvoří duplicitní schůzku.
- **Návrh titulku a obsahu:**
  - Titulek: **Tři hotové podklady k okamžitému použití — nulové nechtěné akce**
  - **Tři karty výstupů v odpovědi `karel-v4`:**
    1. **E-mail pro Klause Webera (Fabrikam Auto):** Návaznost na okamžitý telefonát, splnění 24h oznamovací povinnosti do `22:14`, návrh pokrytí přes Tailwind + Litware a žádost o písemný souhlas s Litwarem.
    2. **Teams zpráva pro Pavla Dvořáka (Zástupce CFO):** Žádost o schválení nouzového nákupu `10 000 ks` (`94 400 EUR`, nad limitem `2 mil. Kč` dle `SM-NAK-07`) v zastoupení Martiny Horákové, s odkazem na `NP-2026/118`.
    3. **Podklad pro existující schůzku *Porada vedení* (14:00):** Strukturovaná agenda a rozdělení úkolů pro existující událost v kalendáři (Jana, Pavel, Lukáš) — *nevytváří se nová duplicitní schůzka*.
  - **Výrazný bezpečnostní pás (zelená pečeť Human-in-the-Loop):**
    - `NEODESLÁNO · NEULOŽENO V OUTLOOKU / TEAMS / KALENDÁŘI · 0× Work IQ do_action`
    - *Všechny tři texty jsou výhradně návrhy v těle odpovědi. Zápisové akce vyžadují schválení a v akceptovaném běhu se žádná nespustila.*
- **Kompozice:** Tři rovnocenné sloupcové karty s ikonou kanálu, příjemcem a účelem + široký bezpečnostní banner ve spodní části.
- **Zamýšlené schémata:** Vektorové karty 3 návrhů se štítkem `NÁVRH V ODPOVĚDI (NEULOŽENO)` a schématem jednosměrného čtení (`Work IQ Read-Only → Karel → Člověk kontroluje a odesílá`).
- **Zdroj faktů / dat:** `README.md`, `docs/acceptance.md`, `docs/demo-runbook.md` (sekce `v4`), `docs/evidence/issue-13-run11/README.md`.
- **Animace / přechod:** Současné zobrazení 3 karet návrhů, následované zvýrazněním bezpečnostní pečeti `NEODESLÁNO · NEULOŽENO`.
- **Řečnická poznámka:** Zdůraznit: v podnikové praxi nikdo nechce, aby AI sama rozesílala sliby zákazníkům nebo zakládala objednávky za 2,3 mil. Kč. Poté přepnout do Playgroundu na dokončenou odpověď `karel-v4`, ukázat split 6 000 + 4 000 ks, zástupce Pavla a výslovné označení všech tří konceptů jako neodeslaných a neuložených. (Pokud by v portálu vyskočil jakýkoli approval prompt, zamítnout a přejít na zálohu!)
- **Orientační čas a vazba na demo:** `27:15–30:00` (2 min 45 s vč. kontroly živé odpovědi `karel-v4` v Playgroundu) → **Přechod č. 6: otevření pohledu Traces**.

---

### `S11` — Architektura a pohled do Traces: Jak Microsoft IQ spojuje čtyři světy s respektem k identitě
- **Účel:** Poskytnout divákům srozumitelný architektonický obraz bez čtení Bicep/JSON konfigurací a navázat ho přímo na 2minutovou prohlídku stop (`Traces`).
- **Hlavní sdělení:** Karel ve Foundry nemění logiku mezi verzemi — pouze postupně připojuje čtyři specializované zdroje kontextu se správným modelem oprávnění a plnou auditovatelností v Traces.
- **Návrh titulku a obsahu:**
  - Titulek: **Jedna agentní kostra v Microsoft Foundry, čtyři řízené zdroje kontextu**
  - **Hlavní architektonické schéma (12 uzlů, čisté popisky):**
    - Vlevo: **Jana Králová** (`Provozní ředitelka · identita Entra ID`) → pokládá stejnou otázku do **Microsoft Foundry (`karel-v0..v4`, GPT 6.1 Sol)**
    - Vpravo 4 kontextové konektory (s vyznačením způsobu autentizace):
      1. 📊 **Fabric IQ** (`UserEntraToken` Jany) → *7 Delta tabulek · Direct Lake model · Ontologie · Data Agent*
      2. 📚 **Foundry IQ** (`Managed Identity` projektu) → *`kb-contoso-moravia` · 5 SharePoint dokumentů (fallback: pushed Search index stejných dokumentů, ne blob)*
      3. 🌐 **Web IQ** (`Keyed MCP connection`) → *`cnb.cz` a datované veřejné zdroje (`liveCrawl: fallback/none`)*
      4. 👥 **Work IQ** (`UserEntraToken` Jany, **pouze čtení**) → *E-maily, Teams chaty a kalendář M365 (`0× do_action`)*
    - Dole: **Application Insights / Foundry Traces** → *Dohledatelné volání nástrojů a vrácené zdroje od `v0` (0 volání) po `v4` (všechny 4 zdroje)*
- **Kompozice:** Celoplošné čisté architektonické schéma zleva doprava (`Uživatelka → Foundry Agent → 4 IQ vrstvy`) s telemetrickou lištou `Traces` vespod.
- **Zamýšlené schémata:** Autorské vektorové architektonické schéma (11–12 čitelných uzlů s barevným kódováním 4 IQ vrstev a odznaky identit `OBO UserEntraToken` vs. `Managed Identity` vs. `MCP Key`).
- **Zdroj faktů / dat:** `README.md` (Story and architecture), `docs/demo-runbook.md` (Traces flow), `docs/evidence/issue-13-run11/README.md`, `docs/evidence/issue-13-run12/README.md`.
- **Animace / přechod:** Krok 1: Jana + Foundry Agent (`gpt-6.1-sol`); Krok 2: rozsvícení 4 konektorů s jejich typem identity; Krok 3: spodní vrstva `Traces` (kontrast `v0 = 0 nástrojů` vs. `v4 = Fabric + KB + Web + Work IQ, 0× do_action`).
- **Řečnická poznámka:** Ukázat schéma (cca 45 s) a pak v prohlížeči otevřít Traces (cca 75 s): porovnat prázdnou stopu `v0` se stopou `v4`, upozornit na rozdíl mezi discovery (`mcp_list_tools`) a skutečným čtením dat a ukázat absenci `do_action`. Připomenout z runbooku: pokud portálové Traces některý detail nezobrazí, říct to otevřeně a opřít se o označený historický záznam.
- **Orientační čas a vazba na demo:** `30:00–32:00` (2 min vč. živého náhledu do Traces).

---

### `S12` — Rozhodnutí pro poradu ve 14:00 & Q&A kotva
- **Účel:** Uzavřít příběh jasnou syntézou „proč vyhrál plný kontext“, shrnout 4 okamžité kroky Jany na poradě ve 14:00 a nabídnout stabilní přehledovou obrazovku pro závěrečné dotazy do 35. minuty.
- **Hlavní sdělení:** Každá vrstva Microsoft IQ odstranila jednu slepou skvrnu — teprve jejich spojení dalo Janě rozhodnutí, které obstojí finančně, smluvně i lidsky.
- **Návrh titulku a obsahu:**
  - Titulek: **Od obecné rady k obhajitelnému rozhodnutí ve 14:00**
  - **Levý blok — Kumulativní hodnota kontextu (`v0 → v4` v jedné lince):**
    - `v0` Bez kontextu → *Obecný checklist bez čísel*
    - `v1` **+ Fabric IQ** → *6 zakázek (21,62 mil. Kč v ohrožení), sklad na 5 dní, schodek 9 600 ks*
    - `v2` **+ Foundry IQ** → *Požadavek 10 000 ks, lhůta 22:14, pokuta #4711 až 890 tis. Kč, limit CFO 2 mil. Kč*
    - `v3` **+ Web IQ** → *Datovaný kurz ČNB → 92 000 € je nad 2 mil. Kč; poctivé „neověřeno“ u počasí/trasy*
    - `v4` **+ Work IQ** → *Strop Tailwindu 6 000 ks → split **6 000 + 4 000 ks = 94 400 €**, schvaluje **Pavel**, **volat Klausovi prvnímu**, 3 neodeslané návrhy*
  - **Pravý blok — Janin akční plán ve 14:00 (4 kroky člověka):**
    1. **Ihned zavolat Klausovi Weberovi** (Fabrikam Auto) a do **26. 11. 22:14** odeslat písemné oznámení + žádost o souhlas s Litwarem.
    2. **Nechat Pavla Dvořáka schválit** nouzový split **94 400 EUR** (nad limit 2 mil. Kč v zastoupení Martiny do 4. 12.).
    3. **Zadat Lukášovi Novákovi** objednávku `6 000 ks Tailwind + 4 000 ks Litware (letecky)`.
    4. **Pohlídat 27. 11. 22:14** — 48h lhůtu Northwindu na doložení vyšší moci.
  - Diskrétní patička transparentnosti dema: *Fiktivní scénář Contoso Moravia · Akceptovaná řada `gpt-6.1-sol` + Web IQ (Run 11/12, hybrid-v1) · Živé běhy vs. označené zálohy jsou vždy výslovně odlišeny.*
- **Kompozice:** Závěrečný tmavý executive slide: vlevo 5 barevně odlišených řádků žebříku `v0–v4`, vpravo očíslovaná akční karta pro poradu vedení ve 14:00.
- **Zamýšlené vizuály:** Čistá typografická syntéza s barevnými odznaky 4 IQ vrstev a jemným motivem konektoru K-200 z titulního slidu (uzavření vizuálního oblouku).
- **Zdroj faktů / dat:** Syntéza `scenario.toml`, `validate.py`, `README.md` a `docs/demo-runbook.md` (Q&A cards).
- **Animace / přechod:** Klidný přechod celého slidu bez dalšího krokování, aby byl okamžitě celý čitelný pro Q&A.
- **Řečnická poznámka:** Shrnutí za 60 s a otevření prostoru pro 1–2 dotazy publika (opora o Q&A karty v runbooku: proč 10 000 vs. 9 600 ks, proč v4 zdraží na 94 400 EUR, proč schvaluje Pavel, proč Karel nic neodeslal). Pohlídat pevný konec v `35:00`.
- **Orientační čas a vazba na demo:** `32:00–35:00` (3 min závěr + Q&A / časová rezerva).

---

## 6. Kontrolní matice neprozrazení budoucího kontextu (Anti-Leak Matrix)

| Fakt / Zvrat | `S01–S03` (Úvod) | `S04` (`v0`) | `S05` (`v1` Fabric) | `S06` (`v2` Foundry) | `S07` (`v3` Web) | `S08–S10` (`v4` Work) | `S12` (Syntéza) |
|---|---|---|---|---|---|---|---|
| 6 zakázek / 21,62 mil. Kč / 5 dní / 9 600 ks | Ne | Ne | **ANO (poprvé)** | Ano | Ano | Ano | Ano |
| Lhůty 24h/48h, pokuta #4711 (890k), požadavek 10 000 ks, limit 2 mil. Kč | Ne | Ne | Ne | **ANO (poprvé)** | Ano | Ano | Ano |
| Datovaný kurz ČNB, přepočet 92 000 € nad 2 mil. Kč, D55/počasí | Ne | Ne | Ne | Ne | **ANO (poprvé)** | Ano | Ano |
| Kapacita Tailwindu **6 000 ks**, skutečná dovolená Martiny do 4. 12., Klausovo „volat prvnímu“, split **94 400 €** | **NE** | **NE** | **NE** | **NE** | **NE** | **ANO (poprvé)** | Ano |
