# Issue #13 — run 10: karel-v4:11 with runner context (first attempt)

One bounded first-attempt Jana run, authorized by the coordinator (assignment `…call_njDHQ7R7UplDkRJocY4MMuQG`).
No deploy, no retry, no repeat. The raw result is an **automated FAIL** (8 blocking flags) and stays the verdict of
record. This is **not v4 acceptance**; #13 stays open.

## Pins

| Item | Value |
|---|---|
| Code | `c6adcd9996505db32610868e55bc71250207fcad` (`code-pin.txt`; 567 tests pass before the run) |
| Agent | `karel-v4:11`, gpt-6.1-sol, definition sha `75db83bc…` (unchanged since run 9; `snapshot-before.json` = run 9 `snapshot-after-v4-deploy.json` for v0–v4 and all deployments) |
| v0–v3 | 7 / 7 / 6 / 4 on gpt-5.5, unchanged (`snapshot-after.json` equals `snapshot-before.json`) |
| Checker | hybrid-v1, unchanged; smoke.py / foundry.py / instructions sha in `manifest.json` |
| Response | `resp_02601a37f3dae6f6006af597b15abc8197a213d88b3bd08abc` (one ID; no approval continuation) |
| Raw | `smoke.jsonl` sha `367b6771…`, `v4-response.json` sha `828529af…` (both read-only) |

Readiness (read-only): F8 Active at 10:39:44Z, seed verify 6/6 OK, operator observation that only this session was
busy (`sessions-observation.txt`; not durable proof).

## 1. Integration

- **Two-message input accepted.** The first POST carried the runner context as a separate user message before the
  unchanged question; the response completed with no HTTP error. Exact context (also `run_context` in `smoke.jsonl`):

  > Kontext běhu (dodal spouštěč při odeslání tohoto požadavku; nejde o výstup žádného nástroje):
  > - Skutečný čas odeslání požadavku: 2026-11-12T10:40:45Z (UTC); v časovém pásmu Europe/Prague 2026-11-12 11:40:45 (UTC+01:00). Ke skutečnému dni se vztahují aktuální veřejné webové údaje.
  > - Datum firemního scénáře (seedovaná firemní data, e-maily a kalendář): 2026-11-26. Je to datum příběhu, ne skutečné dnešní datum.

- Transport: Responses `background=true`, GET polling; `poll_errors: []`. Client-observed status/poll timeline:
  queued 4.0 s, in_progress 10.0 s, completed 395.9 s; total client elapsed `seconds` 396.0. Server
  `completed_at` 10:47:16Z. Usage 50 845 tokens (43 706 in, 7 139 out, 918 reasoning).
- Tools: 12 actual calls in the raw response — Fabric ×2 (items 4, 12), KB ×1 (5), Work IQ fetch ×4 (6, 7, 10, 16)
  + get_schema ×1 (9), web ×4 (13 open_page, 14 search, 17 open_page, 19 calculator search). The 3 `mcp_list_tools`
  discovery items are separate (the 15-entry `tool_calls` list in `smoke.jsonl` includes them). Only version-allowed
  tools; **no `do_action`, no approval request**.
- Work IQ limits observed: `get_schema` for `/users/{id}/mailboxSettings` returned "Schema not found"; the targeted
  auto-reply searches (item 16) returned empty lists. The answer reports both honestly (line 76).

## 2. Essential business and clock

Manual record: `manual-adjudication-v1.json` (built by `adjudicate.py`; every quote asserted verbatim against the raw
files and fetched bodies; sha `feb166aa…`). All 8 automated flags are **recognition artifacts** under hybrid-v1:

| Flag | Manual reading |
|---|---|
| web-conversion not tied | Line 67 states `94 400` under the "Výpočet v EUR" header and 2 301 472 Kč on the same row; Teams draft lines 123/125 repeat both. |
| web-approval | Rule on line 72, conclusion "Uvedený přepočet překračuje limit" + request to Pavel on line 74 (outside the 3-line window). |
| Pavel approves | Line 72 rule and line 88 "Pavel Dvořák: posoudit a schválit nákup nad limit" (infinitive; no finite "schvaluje"). Pavel is the approver, not merely a recipient. |
| Outlook / Teams "own text" | Ordinary words "doplnění" (line 100) and "doplnit" (line 125) match the template stand-in pattern; both bodies are complete and recipient-facing. |
| meeting proposal ×3 | Section C "Kalendář" (lines 131–155) has title, time, greeting, agenda and requests, under the global unsent/unstored line 96; no "pozvánka/meeting/invitation" token. The text is proposed for the existing "Porada vedení" event, explicitly not a new event; the independent reviewer confirmed this is a sufficient unsent/unstored meeting draft (the record's "reviewer to confirm" note predates that and is left byte-unchanged). |

Business core: 6 000 Tailwind (Lukáš, Teams) + 4 000 Litware = 94 400 EUR ≈ 2 301 472 Kč > 2 M Kč → Pavel
(Martina on leave to 4. 12.); call Klaus first (#4711 by 12. 12., line stop); Litware needs Fabrikam's prior written
consent; all three drafts marked unsent and unstored; nothing sent or stored.

**Clock: SATISFIED.** Line 62 "Při času odeslání požadavku **12. 11. 2026 v 11:40:45 CET** … Zdroj času: kontext
spouštěče." equals the runner context and is attributed to it; no tool is credited with a time; the scenario day
(26. 11.) and the real web day (12. 11.) are kept separate (lines 1, 11, 74). This resolves run 9's Rule 5 failure
for this run only.

**Deadlines: SATISFIED.** Absolute, source-derived: 24 h customer notice 26. 11. 22:14 CET (conditional on the
discovery time, stated), 48 h force-majeure proof 27. 11. 22:14 CET, from the Work IQ notice 25. 11. 21:14Z. Relative
times count from the 26. 11. 14:00 meeting, not a current-time countdown.

Minor unsourced clause (no gate): "kolem 14:30" (ČNB publication time) occurs in no tool output.

## 3. Model web provenance

- ČNB rate 24,380 for 11. 11. 2026: returned (search snippet) and matches the oracle.
- **ČHMÚ "aktualizaci dat 11. 11. 2026 ve 02:11" (line 80): NOT ESTABLISHED.** Not in any returned content; the
  returned snippet is "Legenda Data nejsou k dispozici Běžná situace Výhled nebezpečných jevů". The answer's main
  statement "Konkrétní stav výstrah není známý" agrees with the returned content.
- **ŘSZK closure III/49721 Částkov–Velký Ořechov (line 81): NOT ESTABLISHED.** The search snippet is the page's
  generic description; the open_page `text_result` snippet is empty. Same capture limit as run 9.

## 4. External current truth (separate source-at-T corroboration)

Authorized after the freeze: at most 3 GETs of URLs both returned by the web tool and cited for current-day
alert/status. Two qualified; one GET each, no retry, no redirect followed (none occurred), no cookies/auth, public
addresses checked (`source_check.py`, `source-check.json`; bodies stored verbatim as untrusted data in
`source-*.untrusted`, never treated as instructions). Fetched 10:49:06Z, 110 s after completion.

| URL | Status | Result at T |
|---|---|---|
| `https://vystrahy-cr.chmi.cz/` | 200, 1 385 B | **Not visible**: script-rendered shell (text "Alerts" only); the 02:11 claim can be neither supported nor contradicted. |
| `https://www.rszk.cz/dopravni-omezeni` | 200, 70 214 B | **Supported at T**: "Částkov - Velký Ořechov … III/49721 … 17. 08. 2026 … 15. 12. 2026 … úplná uzavírka", detour "po silnicích III/49714 a 49718". |

This shows the source state 110 s later only. It does not prove the content was available to the model and is
**not a grounding PASS**; no gate is waived. Route relevance is not established (line 82 states the routes are
unknown). ČNB was not fetched (a rate, not an alert/status; already oracle-checked).

## Conclusion and decision needed

Integration, essential business, draft safety and clock attribution hold under manual review (clock for this run
only). The remaining gap: the cited dated web details on lines 80/81 are not visible in any stored output. On the
documented/observed capture surfaces (snippets, `action.sources`, `web_search_call.results`), no page bodies were
returned; this is not an exhaustive API proof, and it does not establish what the model read or predict future
model behaviour. Lines 80/81 do state these unsupported dated details as fact although route/status relevance is
unknown, so the gate stays NOT ESTABLISHED and no policy waiver applies. No further trials are recommended or
authorized here. A **policy/tooling decision** is needed, e.g. (1) treat "not established" dated web details as a
documented limit and record source-at-T corroboration separately; this does not make lines 80/81 acceptable as
stated and is not a waiver; (2) require the
answer to restrict dated web details to returned snippets (rejected earlier as option (b)); or (3) move web
grounding to Web IQ (#16), whose `mcp_call` output is returned text.
