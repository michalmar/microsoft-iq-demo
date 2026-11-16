# Přehled vizuálních podkladů, písem a licencí (`ASSETS.md`)

Tento soubor eviduje původ a licenční režim všech vizuálních podkladů, stylů, skriptů a písem použitých v prezentaci **`presentations/microsoft-iq-demo/`**. Prezentace nenačítá žádné externí obrázky, ikony, skripty ani webová písma ze sítě.

---

## 1. Autorské scénické SVG ilustrace (`1600 × 900`)

Všech pět scénických ilustrací bylo vytvořeno originálně přímo pro tento repozitář (`michalmar/microsoft-iq-demo`) jako čisté vektorové SVG soubory bez externích závislostí. V editovatelném zdroji (`karel-microsoft-iq-prezentace.source.html`) jsou odkazovány lokálně z `assets/`, v samonosném výstupu (`karel-microsoft-iq-prezentace.html`) jsou vloženy přímo jako `data:image/svg+xml;base64,...`.

| Soubor | Snímek | Obsah ilustrace | Původ a licence |
|---|---|---|---|
| `assets/scene-s01-zlin-halt.svg` | `S01` (Titulní) | Noční silueta výrobního závodu Contoso Moravia ve Zlíně se zastavenou linkou, výstražným majákem a hodinami na `14:00` | Autorské dílo vytvořené v tomto repozitáři; licencováno shodně s projektem (viz `LICENSE`, MIT) |
| `assets/scene-s02-k200-chain.svg` | `S02` (Fyzická závislost) | Technický izometrický řez 16pinovým průmyslovým konektorem `K-200`, přerušený tok a silueta řídicí jednotky `CM-100` | Autorské dílo vytvořené v tomto repozitáři; licencováno shodně s projektem (viz `LICENSE`, MIT) |
| `assets/scene-s04-blind-cockpit.svg` | `S04` (`karel-v0`) | Slepecký kokpit bez připojených datových zdrojů — odpojené konektory a prázdné telemetrické budíky (`--`) | Autorské dílo vytvořené v tomto repozitáři; licencováno shodně s projektem (viz `LICENSE`, MIT) |
| `assets/scene-s09-m365-signals.svg` | `S09` (`karel-v4`) | Tři živé komunikační kanály Microsoft 365 (Outlook e-mail, Teams zpráva `6 000 ks`, kalendář dovolené do `4. 12.`) sbíhající se do uzlu `Work IQ` | Autorské dílo vytvořené v tomto repozitáři; licencováno shodně s projektem (viz `LICENSE`, MIT) |
| `assets/scene-s13-boardroom-ready.svg` | `S13` (Závěr) | Zasedací místnost vedení před `14:00` se čtyřmi propojenými kontextovými vrstvami a třemi připravenými podklady ke schválení člověkem | Autorské dílo vytvořené v tomto repozitáři; licencováno shodně s projektem (viz `LICENSE`, MIT) |

---

## 2. Datově vázané diagramy a grafy (inline `<svg>`)

Osm vysvětlujících diagramů a datově ukotvených grafů (`S02` tok závislosti, `S03` vrstvy `v0`–`v4`, `S05` horizontální graf 6 ohrožených zakázek za `21,62 mil. Kč`, `S06` časová osa lhůt `24 h / 48 h`, `S07` měnová osa `92 000 EUR` vs. limit `2,00 mil. Kč`, `S08` kontrolní brána před `v4`, `S10` srovnávací rozpad `92 000 EUR` vs. split `60/40 = 94 400 EUR` + penalizace `#4711`, `S11` bezpečnostní brána `do_action = 0×` a `S12` matice `Traces`) je generováno skriptem `build_deck.py` přímo z kanonického modelu `src/miq_demo/scenario.toml` a využívá CSS proměnné motivu (`var(--text)`, `var(--accent)`, `var(--surface)`), takže automaticky reaguje na přepnutí `Dark` / `Light` režimu i tisk do PDF.

---

## 3. Prezentační runtime a sestavovací skripty (`html-docs`)

Následující soubory pocházejí ze šablony prezentačního systému `html-docs` (Copyright (c) 2026 Functional Software, Inc., MIT License — plné znění v `presentations/microsoft-iq-demo/LICENSE` i v hlavičce HTML souboru):

- `assets/appearance.js` — synchronní volba barevného motivu (`dark`/`light`) a akcentu bez probliknutí
- `assets/tokens.css` — typografické a barevné proměnné s kontrastem testovaným pro projekci
- `assets/deck.css` — pevné plátno `1280 × 720` (`16:9`) škálované přes `--scale`, pravidla `@media print` a `prefers-reduced-motion`
- `assets/compositions.css` — kompoziční třídy pro snímky s plnoplošnými scénami (`photo-hero`, `split-photo`, `photo-band`)
- `assets/deck.js` — ovládání klávesnicí, krokování `.frag`, přehled snímků (`O`), celá obrazovka (`F`) a kontrola čitelnosti (`--fit >= 0.85`)
- `assets/sync-head.js`, `assets/bundle.js`, `assets/validate.js`, `assets/export-pdf.js` — nástroje pro kontrolu hlavičky, zabalení do jednoho souboru, Playwright validaci a export `16:9` PDF

---

## 4. Písma (100 % offline systémový zásobník s českou diakritikou)

Prezentace nepoužívá Google Fonts ani žádné vzdálené `@font-face`. Používá lokální systémová písma s plnou podporou české diakritiky (`ěščřžýáíéúůďťňĚŠČŘŽÝÁÍÉÚŮĎŤŇ`) napříč Windows, macOS i Linuxem:

- **Proporcionální písmo (`--font-sans`):** `-apple-system, BlinkMacSystemFont, "Segoe UI Variable Text", "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif`
- **Strojopisné písmo pro čísla a identifikátory (`--font-mono`):** `ui-monospace, "Cascadia Mono", "SF Mono", Menlo, Consolas, "Liberation Mono", monospace` (s `font-variant-numeric: tabular-nums`)
