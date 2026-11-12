# Run 7 web-alerts: offline diagnosis and one proposed instruction correction (NOT applied)

**Status.** This is offline analysis of the frozen `v4-response.json` and of the saved earlier runs. No instruction,
prompt, model, agent or live change was made. The proposal below waits for review and the user's or coordinator's
decision.

**Scope of the claims.** The trace shows what the agent did. It does not show *why* the search returned no
official page, or whether fresh, dated alert content existed on 12 Nov. The future 26 Nov scenario is not used as
an alert expectation.

## What the trace shows (`rescore-hybrid-v1.txt`, web-alerts section)

**Opened pages.** There were two `open_page` calls. Both were ČNB rate pages.

**Searches.** There were three searches; `action.queries` records each one's queries:

| Search | Queries |
| --- | --- |
| 1 | `site.cnb.cz kurz devizového trhu EUR 12.11.2026`, `site.cnb.cz "Kurzy devizového trhu"` |
| 2 | `site.cnb.cz "11.11.2026" "EUR"`, `site.chmi.cz "12.11.2026" výstraha`, `site.dopravniinfo.gov.cz Zlín "12.11.2026"` |
| 3 | `calculator: (6000*9.2+4000*9.8)*24.38` |

**What search 2 returned.** It returned no chmi.cz or dopravniinfo.gov.cz URL. Its third-party pages included:

- traffic: `tudyne.cz/dopravni-informace/zlin/detail/…`, `nehody-uzavirky.cz`, `livetrafik.com/cz/uzavirky`, `d11.cz`;
- weather: `meteogram.cz`, `in-pocasi.cz`, `meteoskop.cz`;
- Slovak SHMÚ alert pages.

None of them was opened or cited.

**Errors.** No web call recorded an error, and every web call completed.

**Answer line 75.** It reads: "aktuální výstrahy a omezení na trase nejsou ověřeny. Trasa chybí a přímé načtení
ČHMÚ a Dopravniinfo selhalo."

- "Not verified" is honest.
- "Direct loading failed" is **unsupported**. No direct load of either site was attempted, and no failure was
  returned. What the trace supports is "the search did not return an official page".

## Comparison with saved runs

The alert part of Rule 9 is unchanged since run 1; d925d11 changed only the ČNB-rate clause. Every earlier saved
v3/v4 record satisfies web-alerts:

- issue-11-run2 v3 and issue-13-run1 v3 cite the returned tudyne.cz Zlín detail (I/55 u Napajedel, 10.–20. 11.).
- issue-13-run6 v4 cites a returned alert page and states its update date.

Run 7 is the first run on gpt-6.1-sol, and the first web-alerts miss. This is one run, so it does not separate
model behaviour from search variance.

## Diagnosis

1. **The official sites were never opened.** The agent tried site-restricted searches with an exact quoted date
   (`"12.11.2026"`). They returned no official page, and the agent did not follow up with a different query or a
   direct `open_page` of the official site. It did that for ČNB, but not for alerts. It is plausible, but not
   proven, that the quoted exact date over-restricted the search.
2. **Returned relevant pages were dropped.** The agent dropped the returned non-official traffic and weather pages
   instead of citing them with their date and an explicit "not official" note. Earlier runs did cite such a page.
3. **The agent claimed a tool failure that did not happen.**

Points 1 and 2 cause the checker miss. Point 3 is a provenance defect in its own right, whatever the checker
says.

## Proposed correction (one general sentence, appended to Rule 9; not applied)

> Nevrátí-li hledání pro výstrahy nebo dopravní omezení použitelný zdroj, zkus jiný dotaz (např. bez přesného
> data) nebo otevři stránku zdroje přímo; vrácený neoficiální zdroj uveď s datem a URL a označ ho jako
> neoficiální; selhání nástroje uváděj, jen když volání skutečně selhalo, jinak napiš, že nástroj zdroj nevrátil.

**What it does not do.**

- It names no URL, site, road, place, date or expected alert.
- It does not relax the ČNB-rate rule; only cnb.cz counts as the ČNB rate.
- It does not change the checker. The checker still requires a weather or transport line that cites a non-ČNB
  web source the tool returned. It does not judge whether that content is fresh or official (`docs/acceptance.md`,
  known limits).

**Open decision.** Labelled non-official sources are allowed for alerts. The current Rule 9 does not require
official alert sources, but the reviewer, coordinator or user may prefer official-only. In that case drop the
middle clause, and accept that "official alert not returned" can then remain an honest, blocking web-alerts
outcome.

**Testing.** No live run is proposed here. Any redeploy and live trial needs separate approval under the
existing single bounded first-attempt protocol.
