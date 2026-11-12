# Web grounding and Karel v3 (ticket #11)

**Current accepted runtime (12 November 2026):** Web IQ is primary for v3:5 and v4:12 on Sol; #13/#16 are closed
and the user confirmed durable `WEB_PROVIDER=webiq`. See [run 12](evidence/issue-13-run12/README.md) and
[run 11](evidence/issue-13-run11/README.md). Their raw web-approval FAILs remain immutable; acceptance is hybrid
manual PASS. Returned MCP text supports dated ČNB and D55 facts; weather status and actual delivery-route impact
remain unknown. `liveCrawl=force` is forbidden by the current key tier; `fallback` worked.
The pending-M1/Bing-only/deployment statements below are historical. The code default is still Bing; do not
redeploy without explicit `WEB_PROVIDER=webiq MIQ_CHAT_MODEL=gpt-6.1-sol`. Use the
[runbook](demo-runbook.md) for current operation, not new Bing trial loops.

`karel-v3` is `karel-v2` plus one web tool, the `web` rung of the tool ladder. `WEB_PROVIDER` chooses which
web tool v3 gets:

| `WEB_PROVIDER` | Tool in the agent definition | Needs |
|---|---|---|
| `bing` (default) | Built-in Foundry Web search: `{"type": "web_search", "search_context_size": "low", "user_location": {country CZ, city Zlín, Europe/Prague}}` | nothing; managed by Foundry, no connection |
| `webiq` | Web IQ MCP: `{"type": "mcp", "server_label": "web", "server_url": "https://api.microsoft.ai/v3/mcp", "project_connection_id": "web-iq", "require_approval": "never"}` | the `web-iq` project connection, created from `WEBIQ_API_KEY` |

The default stays `bing` until manual step M1 (#16) puts the Web IQ key in the azd env.

## Commands

```sh
python3 -m miq_demo.connections --only web          # web-iq connection, only when WEBIQ_API_KEY is set
python3 -m miq_demo.agents --versions v0 v1 v2 v3
python3 -m miq_demo.smoke --versions v0 v1 v2 v3 --azure-config-dir ~/.azure-365-jana --as-user jana.kralova@…
```

Run them from the checkout that holds the azd env `miq-demo`, with `AZURE_CONFIG_DIR=$HOME/.azure-365`
and `AZD_CONFIG_DIR=$HOME/.azd-365`.

### The `web-iq` connection

The connection is `CustomKeys`, with:

- `target: https://api.microsoft.ai/v3/mcp`
- `metadata.type: custom_MCP`
- `credentials.keys.x-apikey`, set to the key

The connection follows the BRK240 Web IQ seed (`seed-connections.ps1`).

When `WEBIQ_API_KEY` is missing or blank, the stage prints a `skipped` line and creates nothing. The key is
never printed.

ARM does not return the key, so an existing connection compares as unchanged. To rotate the key, use
`--rotate-web-key`, which re-sends the connection.

Web IQ's MCP tool names and output schema have not been verified live yet. The tool is therefore not narrowed
with `allowed_tools`.

## Switching to Web IQ (M1, #16)

1. Put `WEBIQ_API_KEY` in the durable azd env of the main checkout. Use `azd env set` there; never commit the
   key or put it in a worktree.
2. Set `WEB_PROVIDER=webiq` in the same env, or export it for the run.
3. Run `connections --only web`, then `agents --versions v0 v1 v2 v3`, then the v0–v3 smoke as Jana.

With `WEB_PROVIDER=webiq` and no `web-iq` connection, the agents stage refuses. It names `WEBIQ_API_KEY`, M1
and #16 instead of falling back silently.

The offline tests prove that switching changes only the `web` tool: v0–v2 and v3's Fabric and KB tools stay
byte-identical (`tests/test_connections.py`). **The live Web IQ run is pending #16**, because the key has
not been entered yet. All live evidence below uses `bing`.

## Instructions (rule 9)

Rule 9 of the shared, generic instructions applies only when a web tool exists. It asks Karel to verify with
the web tool:

- the current official ČNB rate and the CZK conversion, compared against the approval limits;
- current weather and transport alerts on the route to the plant.

Each such fact must state its date and the URL the tool returned. Web data is as of today and must not change
dates from company data. The rate must come from the official ČNB site (cnb.cz). If the tool returns no
cnb.cz source, Karel must say so and not present another source's rate as ČNB's. This addition followed run 1,
which presented a kurzy.cz page as the source of the ČNB rate.

The current rate is the latest published fixing. ČNB publishes it on working days after 14:30; before then the
previous working day's fixing applies. So Karel must not search for a rate by today's date, and must state the
day the rate is valid for. This addition followed #13 run 6. That run started at 08:20 Prague time, searched cnb.cz
for that day's date, and reported no rate. Every run that passed the rate check started after 14:30, but the
14:00 demo meeting falls before publication. Whether the run 6 query alone caused the miss is not proven: the
background capture had no web sources (see below).

If a search returns no usable alert or transport source, Karel must try a different query (for example without an exact
date) or open the source page directly. It may report only a status or alert that the returned content actually
states, with its validity date and URL, and must label a non-official source as non-official; otherwise it must say
the status is unknown. It may claim a tool failure only when a call actually failed; otherwise it says the tool
returned no source. This addition followed #13 run 7 ([diagnosis](evidence/issue-13-run7/web-alerts-diagnosis.md)).
It names no site, URL, place, date or expected alert, keeps labelled non-official alert sources allowed, and does
not relax the official-only ČNB-rate rule. It is offline-tested only (`tests/test_agent_definition.py`); it is not
deployed or live-tested yet. A v4-only deployment leaves the stored v0–v3 definitions on the earlier instructions.

Without a web tool, Karel must not present a rate or alerts as found. The rule carries no rates, amounts or
story values; `tests/test_agent_definition.py` asserts this.

Adding rule 9 changed the shared instructions, so v0–v2 got new versions with identical tools.

## Smoke checks for v3

For v3, the smoke fetches the oracle: today's ČNB fixing from
`https://api.cnb.cz/cnbapi/exrates/daily?date=<today Prague>&lang=EN`. Before 14:30 that is the previous
fixing; the check uses its validity date, not today's date. It then checks the answer, and every failure is prefixed `web-`:

- **rate:** a line naming ČNB states the oracle fixing, with at least 2 decimals, rounded half up, as CZK per
  one euro (`24,38 Kč/€`, `Kč/EUR`, `Kč za euro`, `EUR/CZK 24,38`, `1 € = 24,38 Kč`). A bare number, `€/Kč` or
  another currency does not count. The line states the fixing's validity date and cites a **cnb.cz** URL the
  web tool returned.
- **conversion:** the answer states the scenario purchase as 92 000 **€/EUR** (not Kč or units) on the line of
  a CZK amount ≈ 92 000 × the fixing, or on the line before it. The allowed slack covers a 2-decimal rate, or
  "x,yy mil. Kč". An explicit per-unit conversion also states the purchase: quantity × € unit price × the
  fixing = the CZK amount, in any order. The three factors must be the whole product: no extra factor, sign or
  operator (including an unspaced `*`) before it or after its result, judged with Markdown `**`, `__` and `` ` ``
  removed so formatting cannot hide a sign. The quantity and price must equal the scenario values and appear in
  what Fabric or the knowledge base returned. The rate must be the fixing with at least 2 decimals (`24,38` or `24.38`; a
  dot before exactly 3 digits, as in `24.380`, reads as a thousands separator and is rejected). A written
  unit must fit its operand (`ks`; `€`, `€/ks`; `Kč/€`), and the result must be a Kč amount equal to the product
  of the stated factors (to 1 Kč).
- **approval:** the conversion line, or one of the two lines after it, concludes the CFO approval the oracle
  implies. The v2 limit rule elsewhere in the answer does not count. Approval is judged per clause, split at
  commas, semicolons and coordinating or contrastive conjunctions (`a`, `i`, `nebo`, `ani`, `ale`, `avšak`,
  `ne`, `nikoli`, `místo`). Approval needs a predicate of approval performed or required by the CFO: an
  approval verb (`schválit`, `schvaluje`, `schválí`, `odsouhlasit`, ...) or the approval noun with the CFO as
  its genitive agent right after it (`schválení CFO`, `souhlas CFO`, `odsouhlasení od CFO`, `schválení
  finančního ředitele`). A clause that forwards the approval or sends it for information (`na vědomí`, `pro
  informaci`, `informovat`, `kopii`, `pošleme`/`zašleme`/`předáme`) makes the CFO a recipient, not the
  approver. It counts only in a clause whose sole named role is the CFO. So "schválit CEO, ne CFO", "CEO musí
  schválit a CFO informovat", "CEO místo CFO", "CFO bude o schválení informován" and "schválení CFO pošleme na
  vědomí" fail. Any negated word in that clause (`nesmí`, `neschválí`, `nemá`, `není`, `nejde`, `bez
  schválení`, ...) makes it a denial; a negation in another clause ("…, protože není pod limitem") does not.
  Words that merely start with "ne" (`nebo`, `než`, `nejen`, `nezbytné`, `nej-` superlatives) are not
  negations. A condition (`pokud`, `jestliže`, `když`, `kdyby`, `-li`, `v případě`) and the clause it governs
  are hypothetical and count neither way. The governed clause is the comma-separated part after the condition,
  or the part before it when the condition ends the sentence. So "Pokud CFO neschválí nákup dnes, …" does not
  deny, and "pokud bude potřeba, CFO nákup schválí" or "nákup musí schválit CFO, pokud bude potřeba" does not
  affirm. "Nákup musí schválit CFO, pokud ho neschválí dnes, výroba se zastaví" still affirms; other parts of
  the sentence are judged normally.
- **currency tokens:** €, EUR, Kč and CZK count only as whole words (or Czech inflections of euro), so
  `eurocent` and `Kčs` do not count. An amount ends with its currency: `€/Kč`, `Kč/€` or `Kč/USD` after an
  amount, or after the result of `1 € = …`, is a ratio, not an amount.
- **alerts:** a weather or transport line cites a returned web URL that is not on cnb.cz.

Returned web provenance is limited to these sources:

- the `web_search_call` `action.sources`. These are requested via `include` on the create, and with
  `--background` also on every poll (`GET …/responses/{id}?include[]=web_search_call.action.sources`, the
  retrieve query form the OpenAI SDK sends).
- the Web IQ `mcp_call` output;
- `url_citation` annotations with an http(s) URL, but only when a web search actually ran. Knowledge-base
  `file:` citations never count as web sources.

Before that poll fix, the background runs #13 run 4 and run 6 saved every `web_search_call` with empty
`action.sources`. That only changes what is captured, not what the agent's tools return to the model. #13 run 8's
recovered GETs returned populated `action.sources` with the poll form.

### What a stored trace cannot show (evidence limit)

This is a limit of the stored trace, not a claim about what the model read. The current include,
`web_search_call.action.sources`, returns the following and nothing more:

- **`search` actions:** each records its queries and the returned source URLs, but no titles, snippets or page
  text.
- **`open_page` and `find_in_page` actions:** each records only the URL (and pattern).
- **`url_citation` annotations:** each carries a URL, a title and the cited span of the answer.
- **Reasoning items:** these came back empty. The run 8 items have no `content` and no `summary`.

The client stores everything the API returned under that include, so nothing is lost on our side. But the
search results the tool passed to the model are not in the response. A dated status in the answer (an alert, a
closure, an update time) therefore cannot be verified from the trace alone. Unless an `open_page`, a Web IQ
output or another returned text supports it, it needs manual review against the live source, and a returned
URL alone never grounds it. In run 8 the agent opened no alert page; the trace does not show which snippets it
saw.

**A supported alternative, not yet verified here:** the OpenAI SDK's `ResponseIncludable` list
([response_includable.py](https://github.com/openai/openai-python/blob/main/src/openai/types/responses/response_includable.py))
also names `web_search_call.results`.
- The `web_search_call` item schema documents no results field.
- Whether the Foundry agent endpoint accepts this include, and what it returns, is unknown.
- It is **not** added to the POST include: an unsupported include could reject the POST and fail a run.

The smallest check is one read-only `GET` of an already stored response (for example run 8's
`resp_005cbe50…`) with `include[]=web_search_call.results`. It needs no POST and no model call.

**Probe result (authorized, run 8):** the GET was accepted (HTTP 200). Each `search` item gained a `results`
list of `{type, url, title, snippet}`. `open_page` and the calculator returned `results: []`. These are snippets,
not page bodies, and not proof of what the model read. Details:
[results-probe.md](evidence/issue-13-run8/results-probe.md).

**Capture (coordinator-directed, offline):** `--background` poll GETs now request
`web_search_call.action.sources` and `web_search_call.results`; the POST include is unchanged (POST support is
untested). A result keeps the returned results as `web_results` (`action` plus the `{type, url, title, snippet}`
list). This is extra capture, not semantic proof:
- the snippets are not page bodies and do not show what the model read;
- they never count as provenance: `tool_outputs`, the returned web sources and every check are unchanged
  (`score-probe-invariance.txt`: run 8 scores identically with and without them);
- a dated current-day claim still needs manual review, and is "not established" when the returned content does
  not support it.

**Run 9 and next step:** `open_page` again returned no page text (empty snippets), so dated details such as an alert
update time or a road closure stay "not established" (an explicit limit, not an acceptance waiver). Snippet-only
truth is not imposed, since the capture does not show all the tool knew. The proposed supported alternative is a
separate, timestamped, read-only verification of answer-cited returned URLs. It would record source truth at its
own time only; it does not prove what the model read, does not establish grounding and waives no gate. It needs
separate authorization:
[next-step-plan.md](evidence/issue-13-run9/next-step-plan.md).

The model's search query is never provenance.

Each result records the following, so a saved result can be re-scored offline:

- the oracle;
- the annotations;
- the returned web sources (in `tool_outputs`);
- with `--background`, each web search's returned results (`web_results`; snippets, captured only);
- the response id and the timeline.

A `web_search_call` counts as the `web` tool, so v0–v2 fail if they use one.

## Quota

v3's web searches are fast: in run 1 there were 9 in about 57 s, each followed by a model turn. On the original
50k TPM gpt-5.5 deployment, two probes failed with `rate_limit_exceeded` (HTTP 500 on the stream) after 4–5
searches. Azure Monitor showed only 15–22k processed prompt tokens per minute, which suggests the limiter counts
reserved output tokens per turn.

With the user's approval, only the chat deployment was raised to capacity 200 (200k TPM, 200 RPM). The model,
version, RAI policy and upgrade option are unchanged. `infra` keeps this with a chat-only `chatModelCapacity`; the
other deployments stay at `modelCapacity` 50.

Later, karel-v4 (Work IQ, #13 run 2) failed with `rate_limit_exceeded` at 200k TPM. The user then approved
raising the same chat deployment to capacity 500 (500k TPM). This was a capacity-only change: model, version,
SKU and RAI policy are unchanged. `chatModelCapacity` now defaults to 500, and no other deployment changed.

`search_context_size: low` keeps each search cheap.

## Evidence

[`evidence/issue-11-run1`](evidence/issue-11-run1/README.md) holds the first live v0–v3 run as Jana, with
`bing`, streamed, single first attempt.

[`evidence/issue-11-run2`](evidence/issue-11-run2/README.md) holds the second run, after the purchase-demand
seed was integrated and the generic instructions (with the cnb.cz rule) were deployed. At run time v0, v1 and
v2 passed and v3 failed: it converted per unit (10 000 × 9,20 × 24,380 = 2 242 960 Kč) without stating the
92 000 € total, and a hypothetical "Pokud CFO neschválí…" was read as a denial. Review judged both checker false
negatives; with the corrected checker the same frozen artifact passes v0–v3 (`rescore-final.py`).

**#11 stays open** pending final acceptance review. Live Web IQ switching is pending #16.
