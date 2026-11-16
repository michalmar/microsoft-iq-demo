# Přehled vizuálních podkladů, písem a licencí (`ASSETS.md`)

Tento soubor eviduje původ a licenční režim všech vizuálních podkladů, stylů, skriptů a písem použitých v prezentaci **`presentations/microsoft-iq-demo/`**. Prezentace nenačítá žádné externí obrázky, ikony, skripty ani webová písma ze sítě.

---

## 1. Korporátní logo Microsoft a originální ikony pilířů Microsoft IQ (extrahováno z L200 Customer Pitch Deck)

Autentické vektorové korporátní logo Microsoft použité na titulním snímku `S01` a čtyři oficiální ikony jednotlivých pilířů Microsoft IQ použité na snímcích `S01` (spodní akcentní lišta titulky), `S02` (architektura), `S03` (přehled 4 pilířů), `S06` (pětistupňový žebřík) a `S15` (architektura konektorů a `Traces`) byly extrahovány z uživatelem dodaného referenčního souboru **`Microsoft IQ - Customer Pitch Deck (L200).PPTX`** (`SHA-256` originálu: `1e5fbc0c6fba9cb0fa04f580be820c91034aea1bddb55f98343970d3aca01965`, originál beze změny zachován):
- **Logo Microsoft (`assets/logo-microsoft.svg`):** bezeztrátově převedeno z čistě vektorového `ppt/media/image16.emf` (`3 540 B`, `SHA-256` uvnitř `.PPTX`: `4cfc66fccd828c8771e9bc24673299c91934ba42c47497b32720cf79165a568c`, referencováno v `ppt/slideLayouts/slideLayout14.xml` jako `MS logo gray - EMF` / `Microsoft logo, gray text version`; rastrové soubory `image3.png` a `image52.png` jsou loga *Microsoft Azure*, a proto použity nebyly).
- **Čtyři ikony pilířů IQ (`assets/icon-*-iq.*`):** extrahovány ze **Slide 12 (`ppt/slides/slide12.xml`, 4sloupcový přehled pilířů)**.

> **Licenční a známkoprávní výhrada (mimo MIT licenci):** Korporátní logo Microsoft (`assets/logo-microsoft.svg`) a čtyři extrahované ikony pilířů (`assets/icon-*-iq.*`) jsou proprietární vizuální prvky a ochranné známky společnosti **Microsoft Corporation**. Jsou v této prezentaci použity výhradně k označení akce `Frontier Transformation day` a věrnému představení platformy Microsoft IQ a **nevztahuje se na ně open-source licence MIT** pokrývající autorský kód a ilustrace tohoto repozitáře.

| Soubor v `assets/` | Zdroj v `.PPTX` | Formát a rozměr | `SHA-256` | Použití a kontrastní podklad |
|---|---|---|---|---|
| `assets/logo-microsoft.svg` | `ppt/media/image16.emf` (`rId2` v `ppt/slideLayouts/slideLayout14.xml`, `SHA-256: 4cfc66fccd828c8771e9bc24673299c91934ba42c47497b32720cf79165a568c`) | Vektorové SVG (`viewBox="0 0 1576 336"`, přesný poměr `4,69 : 1`) | `ba2dd27be99fe838063dcf8ced6c30d08f5e837e2620c8ae3fc26a5c2ecc138c` | `S01` — vloženo jako inline `<svg class="ms-logo" role="img" aria-label="Microsoft">` se 4 originálními barvami čtverců (`#F25022`, `#7FBA00`, `#00A4EF`, `#FFB900`) a nápisem `var(--text, #737373)` pro plný kontrast v `dark`, `light` i `@media print` bez deformace proporcí |
| `assets/icon-work-iq.png` | `ppt/media/image79.png` (`rId5` na `Slide 12` a `rId4` na `Slide 15`) | PNG s průhledností, `500 × 550 px` (`10:11`) | `db77998d3fb69f13c6e76f38d3ddc6d8930350483c2aefe6e03769575e760f31` | `S01`, `S02`, `S03`, `S06`, `S15` — vykresleno v poměru `10:11` na světlém břidlicovém odznaku `#DCE6F2` (`border: #94A3B8`) kvůli tmavému středu ikony |
| `assets/icon-fabric-iq.svg` | `ppt/media/image78.svg` (`rId4` na `Slide 12` a `rId3` na `Slide 26`) | Vektorové SVG (`viewBox="0 0 247.302 247.333"`) | `f077bdd44f59221d2961c860aa4b5b537da62005d68c5152d3cf0318ae7c8e34` | `S01`, `S02`, `S03`, `S06`, `S15` — odznak `#DCE6F2` odděluje i světlou mátovou špičku `#25FFD4` |
| `assets/icon-foundry-iq.png` | `ppt/media/image77.png` (`rId3`, plnobarevná 3D ikona na `Slide 12`) | PNG s průhledností, `500 × 500 px` | `07dfa83d416c2e1b814f44d86142856575e716ec75ba475de159969d11f5507d` | `S01`, `S02`, `S03`, `S06`, `S15` — zvolena 3D varianta ze `Slide 12` pro vizuální jednotu (plochý piktogram `image118.svg` ze `Slide 40` nezařazen); opticky vyváženo vůči vnitřnímu okraji a usazeno na `#DCE6F2` |
| `assets/icon-web-iq.svg` | `ppt/slides/slide12.xml` (`Graphic 7`, nativní vektorový tvar DrawingML `<a:custGeom>` s `accent1` `#0078D4`) | Vektorové SVG (`viewBox="-1300 0 193144 190481"`) | `a309deb410747577898474070607778313c80793b7051670a61dc2cf84660d09` | `S01`, `S02`, `S03`, `S06`, `S15` — opticky vyváženo na odznaku `#DCE6F2` |

V samonosném výstupu (`karel-microsoft-iq-prezentace.html`) je korporátní logo vloženo přímo jako inline `<svg>` a všechny čtyři ikony pilířů jako `data:image/png;base64,...` a `data:image/svg+xml;base64,...` (100% offline provoz bez síťových požadavků).

---

## 2. Autorské scénické SVG ilustrace (`1600 × 900`)

Všech pět scénických ilustrací bylo vytvořeno originálně přímo pro tento repozitář (`michalmar/microsoft-iq-demo`) jako čisté vektorové SVG soubory bez externích závislostí. Názvy souborů zůstávají stabilní; snímky příběhu Karel jsou po zařazení titulního snímku (`S01`) a dvou úvodních snímků Microsoft IQ (`S02`–`S03`) číslovány `S04`–`S16`.

| Soubor | Snímek | Obsah ilustrace | Původ a licence |
|---|---|---|---|
| `assets/scene-s01-zlin-halt.svg` | `S04` (Úvod příběhu Karel) | Noční silueta výrobního závodu Contoso Moravia ve Zlíně se zastavenou linkou, výstražným majákem a hodinami na `14:00` | Autorské dílo vytvořené v tomto repozitáři; licencováno shodně s projektem (viz `LICENSE`, MIT) |
| `assets/scene-s02-k200-chain.svg` | `S05` (Fyzická závislost) | Technický izometrický řez 16pinovým průmyslovým konektorem `K-200`, přerušený tok a silueta řídicí jednotky `CM-100` | Autorské dílo vytvořené v tomto repozitáři; licencováno shodně s projektem (viz `LICENSE`, MIT) |
| `assets/scene-s04-blind-cockpit.svg` | `S07` (`karel-v0`) | Slepecký kokpit bez připojených datových zdrojů — odpojené konektory a prázdné telemetrické budíky (`--`) | Autorské dílo vytvořené v tomto repozitáři; licencováno shodně s projektem (viz `LICENSE`, MIT) |
| `assets/scene-s09-m365-signals.svg` | `S12` (`karel-v4`) | Tři živé komunikační kanály Microsoft 365 (Outlook e-mail, Teams zpráva `6 000 ks`, kalendář dovolené do `4. 12.`) sbíhající se do uzlu `Work IQ` | Autorské dílo vytvořené v tomto repozitáři; licencováno shodně s projektem (viz `LICENSE`, MIT) |
| `assets/scene-s13-boardroom-ready.svg` | `S16` (Shrnutí případu Karel) | Zasedací místnost vedení před `14:00` se čtyřmi propojenými kontextovými vrstvami a třemi připravenými podklady ke schválení člověkem | Autorské dílo vytvořené v tomto repozitáři; licencováno shodně s projektem (viz `LICENSE`, MIT) |

---

## 3. Datově vázané diagramy, grafy a autorské vektorové ikony (inline `<svg>` a kompoziční bloky)

Koncepční vrstvené schéma platformy Microsoft IQ (`S02`), osm vysvětlujících diagramů a datově ukotvených grafů příběhu Karel (`S06` stupňovité vrstvy `karel-v0` až `karel-v4` s originálními ikonami IQ, `S08` horizontální sloupcový graf 6 ohrožených zakázek za `21,62 mil. Kč`, `S09` časová osa smluvních lhůt `24 h / 48 h`, `S10` rozklad nákupního požadavku `9 600 + 400 = 10 000 ks`, `S11` prahové měřidlo `92 000 EUR` vůči limitu `2M Kč` při kurzu ČNB, `S13` dva oddělené grafy kapacity v `ks` a nákladů v `EUR` mezi `v3` a `v4`, `S14` bezpečnostní brána `do_action: 0×` se 4krokovým plánem na `14:00` a `S15` 8blokové architektonické schéma identit, konektorů s ikonami IQ a `Foundry Traces`) je generováno skriptem `build_deck.py` přímo z kanonického modelu `src/miq_demo/scenario.toml`.

Závěrečný platformní snímek **`S17` (Microsoft Agent 365 — „Agent 365 - od jednoho agenta k řízenému prostředí“)** využívá **tři nově autorsky nakreslené vektorové inline `<svg>` piktogramy** (`Observe` — telemetrické okno se třemi sloupci aktivity, `Govern` — řídicí panel pravidel s ozubeným kolem, `Secure` — pravidelný šestiúhelník se šikmým dvojitým průřezem) licencované pod projektovou licencí **MIT** (`LICENSE`) a věcně ukotvené v `Microsoft IQ - Customer Pitch Deck (L200).PPTX` (`Slide 56`–`60`, řídicí rovina Microsoft Agent 365: `Observe` / `Govern` / `Secure`). Všechny inline `<svg>` prvky využívají výhradně CSS proměnné motivu (`var(--text)`, `var(--accent)`, `var(--surface-2)`), takže automaticky reagují na přepnutí `Dark` / `Light` režimu i tisk do PDF.

---

## 4. Prezentační runtime (`html-docs`)

Následující soubory pocházejí z prezentačního systému `html-docs` (`Copyright (c) 2026 Tomáš Kubica`, MIT License — plné znění licence a výluky záruk v `presentations/microsoft-iq-demo/LICENSE` i v komentářové hlavičce HTML souborů):

- `assets/appearance.js` — synchronní volba barevného motivu (`dark`/`light`) a akcentu bez probliknutí
- `assets/tokens.css` — typografické a barevné proměnné s kontrastem testovaným pro projekci
- `assets/deck.css` — pevné plátno `1280 × 720` (`16:9`) škálované přes `--deck-scale`, pravidla `@media print` a `prefers-reduced-motion`
- `assets/compositions.css` — kompoziční třídy pro snímky s plnoplošnými scénami (`composition--hero`, `composition--split`, `composition-media--diagonal`)
- `assets/deck.js` — ovládání klávesnicí, krokování `.frag`, přehled snímků (`O`), přepínač animací (`A`), celá obrazovka (`F`), tisk (`PDF`) a kontrola čitelnosti (`--fit >= 0.85`)

---

## 5. Písma (100 % offline systémový zásobník s českou diakritikou)

Prezentace nepoužívá Google Fonts ani žádné vzdálené `@font-face`. Používá lokální systémová písma s plnou podporou české diakritiky (`ěščřžýáíéúůďťňĚŠČŘŽÝÁÍÉÚŮĎŤŇ`) napříč Windows, macOS i Linuxem:

- **Proporcionální písmo (`--font-sans`):** `-apple-system, BlinkMacSystemFont, "Segoe UI Variable Text", "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif`
- **Strojopisné písmo pro čísla a identifikátory (`--font-mono`):** `ui-monospace, "Cascadia Mono", "SF Mono", Menlo, Consolas, "Liberation Mono", monospace` (s `font-variant-numeric: tabular-nums`)
