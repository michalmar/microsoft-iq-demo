# Run 8: read-only `web_search_call.results` include probe (coordinator-authorized; diagnostic only)

- **Request:** ONE `GET …/agents/karel-v4/endpoint/protocols/openai/responses/resp_005cbe50…` with
  `include[]=web_search_call.action.sources&include[]=web_search_call.results`, a 60 s timeout and no retry
  (`results-probe.py`, `results-probe-request.json`).
- **Not done:** no POST, inference, tool call, cancel or deploy. The live POST include (`WEB_INCLUDE`) was not
  changed.
- **Result:** HTTP 200 in 2.3 s, finished 10:01:39Z (`results-probe-status.json`). The full response is in
  `results-probe-response.json` (sha256 29fcd080…).
- **Comparison with `recover-4.json`** (`results-probe-compare.txt`):
  - same id, status `completed` and 26 items, with no other difference;
  - the only change is a new `results` list on each of the 5 `web_search_call` items;
  - each result has `type`, `url`, `title` and `snippet`;
  - the 3 non-calculator `search` items have 22, 24 and 11 results;
  - `open_page` (cnb.cz `denni_kurz.txt`) and the calculator have `results: []`, so no page text comes back for
    `open_page`.

## What this shows and does not show

- The Foundry agent endpoint **accepts** `web_search_call.results` together with `action.sources` on a GET, and
  it returns per-result search **snippets**. This is enrichment beyond URLs, but not full page bodies.
- It does **not** show what the model read: the snippets are what the stored response exposes.
- For the run 8 alert lines:
  - **Line 86, ČHMÚ:** the snippet for `vystrahy-cr.chmi.cz` reads "Legenda Data nejsou k dispozici Běžná
    situace Výhled nebezpečných jevů". It carries no date and no route status. "02:11" occurs in no result
    snippet.
  - **Line 88:** the `rszk.cz/dopravni-omezeni` snippet is a generic page description. "49721" and "Částkov"
    occur in no snippet.
  - **So:** the returned results do not support these dated details. This is not proof that they were
    fabricated, since the model may have had more context than the stored snippet. The run 8 web-grounding
    assessment, "not established", stands.
- **Follow-up (coordinator-directed, under review):** smoke `--background` poll GETs now add
  `web_search_call.results` and save them as `web_results` (captured, never provenance; see
  `score-probe-invariance.txt`). POST includes are unchanged because POST-time acceptance is untested; only GET
  was probed here.
