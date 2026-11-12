# #13 after run 9: option (c) runner context and the web evidence plan (offline)

Nothing here was run live. There was no URL fetch, model call, deploy or provider change. The raw run 9 FAIL and
its manual adjudication stay as they are, and v0–v3 are unchanged.

## 1. Runner context (implemented offline, opt-in)

**What it sends.** `smoke --run-context` adds one `user` input message before the unchanged canonical question.
The message contains only:
- the real UTC send time;
- the same instant in `meta.timezone`, with the offset valid on that day;
- `DEMO_DATE`.

**Labels.** The message is marked as runner context, not tool output. The story date is marked as not today's real
date, and today's real day is the one public web data refers to.

**Timing.** It is read from the runner clock just before each version's first POST. Approval continuations carry no
new context, because they continue the same response through `previous_response_id`.

**Recording.** It is stored as `run_context` in the result and in the JSON line.

**Instructions are unchanged.** Rule 5 already allows a current time "uvedený v zadání" when its source is
named, and forbids crediting a tool that did not return it. A correct answer may therefore say "podle kontextu
běhu …". Claiming a nonexistent tool remains a violation. No blanket ban was added.

**What is not changed.** No clock tool, no agent-instruction change and no checker change. The context message is
itself new user-input prompt text, sent only with the flag. Without the flag, the request body is byte-identical
to before.

**Tests** (`tests/test_run_context.py`, 11) cover:
- the format with UTC and company-zone times, including a winter/summer offset case;
- normalisation of a non-UTC aware time, and refusal of a naive time;
- the scenario date following `DEMO_DATE`;
- that the context names no story fact (the question, meeting time, company, city, component, people or
  quantities);
- the request shape, with the context as a separate first message, the question unchanged, and the
  no-context request unchanged;
- `run_smoke`: one clock read before the first POST, no context on the continuation, and the context recorded;
- the CLI: opt-in, and `run_context` present in the JSON.

**Suite and replays.** The full suite is 567 passed. The replays are identical: run 8 score-recovered, run 7
rescore-hybrid-v1, run 8 probe invariance, and run 9 re-evaluation (failures equal the recorded ones).

**Open question for a future live run.** Whether the agent endpoint accepts two input messages is not yet
verified. The approval continuation already sends a list of input items, and the documented Responses `input` is
a list. If it is rejected, the version fails visibly; there is no fallback and no retry.

## 2. Web: dated details stay "not established" (option (a)); no snippet-only rule (option (b) not chosen)

**Offline inspection of supported surfaces** (from the stored responses and the existing
[web-grounding.md](../../web-grounding.md) findings; no new lookup):

- `web_search_call` items expose `action` and, on GET with `web_search_call.results`, the `results` list of
  `{type, url, title, snippet}`.
  - In run 9, `search` returned 27 results with snippets.
  - Both `open_page` items had empty snippets: the first had `results: []` and the second had 4 `text_result`
    entries with `snippet: ""`.
  - So the page text the tool gave the model is not exposed.
- The other documented includables (file search results, code interpreter outputs, input images, logprobs,
  encrypted reasoning) are for other tools. Reasoning items came back empty.
- Tool options (context size, location, domain filters) shape the search; none of them returns content.
- **Conclusion:** none of the documented or observed surfaces above exposes auditable page content for the
  built-in web tool on this endpoint. This is not an exhaustive API proof. The trace can prove only the snippet
  text and the URLs.

**Proposed supported alternative: independent read-only source verification.** This is a separate, timestamped
evidence step. It is not proof of what the model read and not historical page content.

- **Inputs.** The frozen response JSON only. Candidate URLs are the http(s) URLs the answer cites (`url_citation`
  and URLs in the answer text) that also occur in the returned web sources or `results`. Answer-only URLs are
  listed as "not returned" and are not fetched.
- **One GET per URL**, run by the operator only after explicit authorization:
  - plain HTTPS, bounded timeout, no retry, no cookies or credentials, redirects recorded;
  - saved per URL: request UTC time, status, final URL, content type, body bytes and their sha256;
  - run immediately after the next v4 run completes, so the time gap is minutes; the gap is recorded.
- **Adjudication.** It stays manual and versioned, like `manual-adjudication-v1.json`. Each dated claim line is
  marked one of:
  - *supported by the source at T*;
  - *contradicted at T*;
  - *not visible at T* (for example, script-rendered content absent from the static body).

  A non-official source keeps its label. A URL alone never counts.

  These marks describe source truth at verification time T only. They are separate from grounding at answer
  time: an external GET does not prove that the content was available to the model or returned to it, so a
  *supported at T* mark never turns a dated claim into a model-provenance or grounding PASS. Whether such a
  mark may satisfy any acceptance gate is a coordinator decision; without one, no gate is waived and the
  grounding finding stays "not established".
- **Trade-offs:**
  - It cannot prove what the model saw or the page state at answer time; it only bounds the state minutes later.
    Volatile alerts can legitimately differ.
  - Script-rendered pages (for example, the ČHMÚ warnings application) may expose nothing in a static GET. Reading
    their data feed would be a new source and needs a separate decision; until then those claims stay "not
    established".
  - It adds network calls to third-party sites (public, read-only, a few URLs). It needs no change to the
    agent, the prompt, the provider or the checker.
- **Deferred option (not now): Web IQ (#16).** Per [web-grounding.md](../../web-grounding.md), a Web IQ `mcp_call`
  output is returned text and already counts as provenance. Switching providers would make returned web text
  auditable, but it stays deferred under #16.

## Minimal next v4 run (requires separate authorization; not requested here)

1. Readiness and snapshots as in run 9.
2. **No deploy is needed:** the agent definition (v4:11) is unchanged.
3. One Jana run with `--versions v4 --background --json --run-context`.
4. Freeze the response with one read-only GET.
5. Only if separately and explicitly authorized, perform the single independent source verification (step 2
   above) right after the freeze.
6. Use unchanged hybrid-v1 plus manual adjudication:
   - a current time is acceptable only if it matches `run_context` and is attributed to it;
   - dated web details are grounded only by returned content (snippets or other returned tool output); otherwise
     they stay "not established". A timestamped verification result is recorded separately as source truth at
     T and does not change that grounding finding without a coordinator decision.
