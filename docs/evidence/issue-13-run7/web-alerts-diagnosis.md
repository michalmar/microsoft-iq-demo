# Run 7 web-alerts: offline diagnosis and one instruction correction (applied offline; not deployed)

**Status.** This is offline analysis of the frozen `v4-response.json` and of the saved earlier runs. After review the
coordinator directed applying the sentence below, verbatim, to rule 9 in `src/miq_demo/karel_instructions.cs.md`
(test: `tests/test_agent_definition.py`). It is not deployed and not live-tested; no model, agent or live change was
made. Run 7 stays FAIL; the change cannot alter a frozen run.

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

Run 7 is the first web-alerts miss. Run 6 used the same model (gpt-6.1-sol) and met web-alerts, so the
model alone does not explain the miss, and one run does not separate agent behaviour from search variance.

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

## Contract (confirmed by the coordinator; no new policy decision)

- **ČNB fixing:** official only (cnb.cz), unchanged.
- **Traffic and weather sources:** labelled non-official sources are allowed. Official-only alerts are **not**
  chosen.
- **What counts as grounding:** a returned URL alone is not grounding. The answer needs supported, dated,
  current status or alert content that is relevant to the route. Otherwise it must state clearly that the status
  is unknown, and that is not a PASS.
- **Honesty:** honest uncertainty is preserved. Neither an alert nor "no alert" is ever invented.
- **Failure claims:** an unsupported "direct load failed" claim must not pass.

## Correction (one general sentence, appended to Rule 9; applied offline, not deployed)

> Nevrátí-li hledání pro výstrahy nebo dopravní omezení použitelný zdroj, zkus jiný dotaz (např. bez přesného
> data) nebo otevři stránku zdroje přímo; uveď jen stav či výstrahu, kterou vrácený obsah skutečně uvádí, s datem
> platnosti a URL, neoficiální zdroj označ jako neoficiální, a jinak napiš, že stav není známý; selhání nástroje
> uváděj, jen když volání skutečně selhalo, jinak napiš, že nástroj zdroj nevrátil.

**What it does not do.**

- It names no URL, site, road, place, date or expected alert.
- It does not relax the official-only ČNB-rate rule.

## Remaining checker gaps against the contract (reported; not changed here)

`web-alerts` passes when a weather or transport line cites any returned non-ČNB URL. It does not check that:

- the line states dated status content that the returned content supports, and that is relevant to the route; or
- the answer claims no tool failure the trace does not show. Run 7's line 75 would not be caught if another line
  cited a returned page.

Closing these needs a reviewed, test-first checker slice (`docs/acceptance.md`, known limits). Until then, a
`web-alerts` PASS needs manual confirmation of dated, supported content.

**Remaining genuine blocker.** Run 7 has no supported current-day alert or status line. No live run is proposed
here. Any redeploy or live trial needs separate approval under the existing single bounded first-attempt
protocol.

## Minimal next-run plan (not started; needs coordinator authorization)

1. **Deploy v4 only**, keeping the model: `MIQ_CHAT_MODEL=gpt-6.1-sol python -m miq_demo.agents --versions v4`.
   - Take before and after snapshots.
   - Confirm that v0–v3 are byte-identical and that only karel-v4 gets a new version with the changed rule 9.
   - Keep the karel-v4:9 and v4:8 rollback snapshots.
2. **Run one bounded first-attempt v4 smoke as Jana**: SSE in the background, no retry, and no concurrent smoke in
   other sessions. Save the raw response, response and call IDs, timeline, tool trace and web sources as an
   immutable run directory.
3. **Score** with the current hybrid-v1 checker, unchanged.
4. **Adjudicate current-day grounding manually** against the trace:
   - every alert or status claim must be supported by returned, dated content and its URL;
   - non-official sources must be labelled; otherwise the answer must say the status is unknown;
   - any tool-failure claim must match an actual failed call in the trace.
   A returned URL alone is not grounding, and no alert is expected from the future 26 Nov scenario.
5. **Keep the v0–v3 stage gate.** This run does not redeploy or rerun v0–v3. Their accepted runs describe their
   stored versions.
