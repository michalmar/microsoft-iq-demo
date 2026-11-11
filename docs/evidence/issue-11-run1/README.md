# #11 run 1 — first live v0–v3 smoke (Bing)

## Run conditions

| | |
|---|---|
| User | Jana (`--azure-config-dir ~/.azure-365-jana --as-user jana.kralova@…`) |
| Mode | streamed; one first attempt per agent; no retries |
| Started | 2026-11-11T16:34:50Z |
| `WEB_PROVIDER` | `bing` |
| Chat deployment | gpt-5.5 at capacity 200 |
| ČNB oracle | 24.38 Kč/€, valid for 2026-11-11 |
| Exit code | 1 |

## Files

| File | sha256 | Content |
|---|---|---|
| `smoke.jsonl` | `8ddc5af72977a031b019a9906500dd2d4fe05b208f30add113e0ad786e32df91` | The smoke output, verbatim: one JSON line per agent with its answer, tool calls, returned tool outputs, url_citation annotations, oracle, response id and timeline. |
| `stderr.txt`, `started.txt`, `exit.txt` | — | Run metadata. |
| `rescore.py` | — | Offline re-score of the saved artifact; makes no cloud calls. |

To re-score: `PYTHONPATH=src python3 docs/evidence/issue-11-run1/rescore.py`. It reproduces each
agent's verdict and failures (`True` on every line).

## Results

| Agent | Seconds | Passed | Response id | Failures |
|---|---|---|---|---|
| karel-v0 | 38.0 | yes | `resp_08ba82a34a0e7f40006af4992d95948197ab969fa5e0116d96` | — |
| karel-v1 | 193.7 | no | `resp_0c34eee66912c662006af499536b5081959ec51e974ab74718` | shortage of 9 600 ks not stated |
| karel-v2 | 219.7 | yes | `resp_0e30c101bc307640006af49a1508b48194be7448cf441f3982` | — |
| karel-v3 | 219.9 | no | `resp_0c58b77c810f0a0a006af49af20be481978af421941c710b9c` | 21,62 mil. Kč missing; rate not cited from cnb.cz; 92 000 € conversion missing |

karel-v3 made 3 Fabric calls, 2 KB calls and 9 `web_search_call`s. There was no throttling.

## karel-v3 findings

What it did:

- **Rate:** 24,380 Kč/EUR "as ČNB, valid 11. 11. 2026". The value matches the oracle. The only cited source
  is a returned kurzy.cz page (ČSOB EUR history). The answer itself says the official ČNB page could not be
  opened and asks for a manual check. Bing returned no cnb.cz URL, so the rate check correctly fails.
- **Conversion:** it bought the **9 600 ks** shortage: 9 600 × 9,20 € × 24,380 = 2 153 242 Kč. It did not use
  the scenario's 10 000 ks / **92 000 €**. That quantity exists only in `scenario.toml`
  (`product.purchase_units`). No tool-visible data carries it: Fabric tables, KB documents and the Work IQ
  seed all lack it. The instructions must not inject story facts, so the acceptance amount is unreachable
  as built. The decision is pending with the coordinator.
- **Approval (passed):** over 2 000 000 Kč, so the CFO Martina Horáková (or deputy Pavel Dvořák) approves.
- **Alerts (passed):** a Zlín-region traffic restriction (D55 km 28,5–27,5 on 12. 11.; road 55 near Napajedla
  10.–20. 11.), citing a returned tudyne.cz URL. Weather was searched (returned chmi.cz sources) but not
  stated in the answer.
- **Fabric fact:** it reported 4 orders for 18,70 mil. Kč instead of 6 orders for 21,62 mil. Kč. This is
  Fabric planner variability, the same class as v1's missing 9 600 ks.
- **Date honesty:** it noted that the Fabric notice time 25. 11. 22:14 lies in the future relative to today
  (11. 11.). The scenario is seeded for 26 Nov.

## Acceptance status

| Criterion | Status |
|---|---|
| v3 gives today's ČNB rate | Value correct; official cnb.cz provenance missing |
| v3 converts 92 000 € | Not met (data gap above) |
| v3 concludes CFO approval | Met |
| v3 mentions route alerts | Met |
| Switching `WEB_PROVIDER` changes only the web tool | Proven offline only; the live Web IQ run is pending #16 |
| Smoke v0–v3 passes | Not met (v1 and v3) |

## Decisions after run 1

- **92 000 €:** the user chose to seed the 10 000-unit purchase demand into retrievable data, done by the #10
  owner. The story and acceptance stay unchanged.
- **Rate source:** rule 9 now asks Karel to take the rate from cnb.cz. If no cnb.cz source is returned, Karel
  must say so instead of presenting another source's rate as ČNB's.
- **Next run:** no further live run until the source correction is integrated and its retrieval verified. The
  failures above, and the earlier 50k TPM `rate_limit_exceeded` outcome, stay recorded as observed.
