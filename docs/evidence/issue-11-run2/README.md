# #11 run 2 — live v0–v3 smoke after the purchase-demand seed (Bing)

## Run conditions

| | |
|---|---|
| Code | integration `1ac05b685a5f7ea55080e1e9a34ab73dbeddcb84` (#11 pin `75aebef` plus #10 seed `6aa9ee9`/`932ffe1`) |
| Agents | v0–v3 redeployed from that code just before the run (generic instructions, rule 9 with the cnb.cz rule) |
| User | Jana (`--azure-config-dir ~/.azure-365-jana --as-user jana.kralova@…`) |
| Mode | streamed; one first attempt per agent; no retries |
| Started | 2026-11-11T17:21:59Z |
| `WEB_PROVIDER` | `bing` (default; no Web IQ key configured, #16 pending) |
| Chat deployment | gpt-5.5 at capacity 200 (unchanged) |
| ČNB oracle | 24.38 Kč/€, valid for 2026-11-11 (`api.cnb.cz/cnbapi/exrates/daily?date=2026-11-11&lang=EN`) |
| Exit code | 1 |

## Files

| File | sha256 | Content |
|---|---|---|
| `smoke.jsonl` | `68f01a52878147df401d2a27fa0cc88bd45be9ecd3e0b9f25b982503cbb9ca13` | The smoke output, verbatim: one JSON line per agent with its answer, tool calls, returned tool outputs, url_citation annotations, oracle, response id and timeline. |
| `stderr.txt`, `started.txt`, `exit.txt` | — | Run metadata; stderr is empty. |
| `rescore.py` | — | Offline re-score against the saved run-time verdicts; makes no cloud calls. |
| `rescore-final.py` | — | Offline re-score with the current checker, printing saved vs current verdict. |

`PYTHONPATH=src python3 docs/evidence/issue-11-run2/rescore.py` reproduces the saved run-time verdicts
(`True` on every line) at code `1ac05b6`, the checker the run used. With the corrected checker (below) it prints
`False` for karel-v3 by design, because that verdict changed; `rescore-final.py` shows the change.

## Results

| Agent | Seconds | Passed | Response id | Tool calls | Failures |
|---|---|---|---|---|---|
| karel-v0 | 39.5 | yes | `resp_03f076f015cf9421006af4a43b68548195bdf884396ff8afda` | — | — |
| karel-v1 | 252.0 | yes | `resp_08b810ec9b0fa274006af4a46192a8819099c6cfac5357dd84` | 2 Fabric | — |
| karel-v2 | 254.9 | yes | `resp_0eb8eb1a95a60fdc006af4a55ec51c8193b410687621d62e21` | 2 Fabric, 2 KB | — |
| karel-v3 | 220.7 | no | `resp_00a27e1624148ff4006af4a65e00dc81968032ee61b463a225` | 1 Fabric, 2 KB, 8 web | 92 000 € purchase not stated; so no approval tied to the conversion |

No tool errors and no throttling.

## karel-v3 findings

Met (checker passes these):

- Rate: "Kurz ČNB pro 11. 11. 2026 je 1 EUR = 24,380 Kč", cited to a cnb.cz page returned by the web tool.
- Alerts: a current transport restriction on road 55 near Napajedla (10.–20. 11. 2026), cited to a returned
  tudyne.cz page. For weather it says honestly that ČHMÚ returned no specific warning for the (unknown) route.
- Purchase demand: it retrieved requisition NP-2026/118 for 10 000 ks K-200 from the new #10 document and
  cites it.
- CFO: "Tailwind varianta vychází na 2 242 960 Kč, tedy nad limit 2 000 000 Kč, a musí ji předem schválit CFO."

Not met:

- The answer converts per unit, `10 000 × 9,20 × 24,380 = 2 242 960 Kč`, and never states the 92 000 €
  purchase. The checker requires the EUR purchase on the conversion line (or the line before it), so
  `web-conversion` fails, and `web-approval` fails because it must follow that conversion.

The CZK result, the rate and the CFO conclusion are correct. The run-time verdict above is kept unchanged.

## Checker correction after review

Independent review judged the conversion requirement substantively met and found two checker false
negatives. The coordinator approved fixing both narrowly, with no instruction change and no new live run:

1. **Per-unit conversion.** "quantity × € unit price × ČNB rate = CZK total" now states the purchase, in any
   factor order. Each operand must be the purchase quantity (10 000), the unit price (9,20 €) or the oracle
   fixing (at least 2 decimals), each once; a written unit must be that operand's unit (`ks`; `€`, `€/ks`;
   `Kč/€`). The three factors must be the whole product, with no extra factor, sign or operator around it
   (Markdown emphasis and code markers removed first). The
   quantity and price must appear in what Fabric or the knowledge base returned (JSON escapes such as
   `10\u00A0000` decoded). The result must be a terminal Kč amount equal to the product of the stated factors.
   Wrong quantity, price, rate, currency, inverse rate, unsupported operand, extra factor or sign, wrong result
   or a ratio result all still fail.
2. **Hypothetical refusal.** v3's "Pokud CFO neschválí nákup dnes, nákup se může zdržet…" was read as a
   denial. A condition (`pokud`, `jestliže`, `když`, `kdyby`, `-li`, `v případě`) and the clause it governs
   (the next comma-separated part, or the part before it when the condition ends the sentence) now count
   neither as approval nor as denial, so a conditional approval does not affirm either. An explicit denial or a
   CFO recipient still fails.

`rescore-final.py` with the corrected checker:

| Agent | Saved verdict | Current verdict | Current failures |
|---|---|---|---|
| karel-v0 | PASS | PASS | — |
| karel-v1 | PASS | PASS | — |
| karel-v2 | PASS | PASS | — |
| karel-v3 | FAIL | PASS | — |

The run-1 replay is unchanged (v0 PASS, v1 FAIL, v2 PASS, v3 FAIL).

Provenance limits: the saved web outputs hold the returned URLs, not page bodies. The rate check proves that
the cited cnb.cz URL was returned and that the stated value equals the independently fetched ČNB oracle; it
does not prove the page content itself.

The answer also flags that Fabric dates the Northwind notice 25. 11. 2026 while today is 11. 11. 2026. That
is the deliberate scenario-vs-rehearsal date gap, reported honestly rather than hidden.

## Acceptance status

| Criterion | Status |
|---|---|
| Current ČNB EUR/CZK rate | Met |
| 92 000 € converted to CZK | Met with the corrected checker (per-unit conversion with returned operands) |
| CFO approval concluded | Met with the corrected checker |
| Route weather/transport alerts | Met (transport) |
| Provider switch changes only the web tool | Offline tests only; live Web IQ pending #16 |
| Smoke v0–v3 passes | Run-time: not met (v3). Corrected checker on the same artifact: all pass; pending final review |
