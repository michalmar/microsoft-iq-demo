# #10 run 5 — frozen karel-v2 provenance

This is the evidence accepted for #10 after independent integration review (integration remote `ae74207`).

## Files

| File | sha256 | Content |
|---|---|---|
| `smoke-v0-v2-run5.json` | `cf80df262d86c24cc0056eaf0b603b94a497304d897ccf1d3e70e3ed1c8a856a` | The client smoke artifact for run 5 (Jana, SharePoint source, streamed, first attempt), saved verbatim. It has one JSON line per agent. |
| `run5-v2-provenance-frozen.json` | `0989b2caff672aaef25bb7001736d85f890f06ea1c0a37ad865ac3b1ddd6b141` | A read-only App Insights export: the raw KQL for both queries plus the raw Log Analytics results. |
| `rescore-run5-v2.py` | — | The offline replay. It makes no cloud calls. |

The App Insights export has two result sets:

- **`byResponseId`:** the rows whose `gen_ai.response.id` is `resp_06ed073e14e74963006af490e6f05081939c74d8aa011f5780`.
- **`operationWide`:** every span of operation `1fb90100be834480224a37c5788b9e63`.

Only the returned tool output (`gen_ai.tool.call.result`) is projected. Model-authored tool arguments and the raw `Properties` bag are excluded. The export contains no credentials or tokens; the data is fictional demo scenario data.

## Replay

Run this from the repository root:

```
PYTHONPATH=src python3 docs/evidence/issue-10-run5/rescore-run5-v2.py
```

The replay checks the linkage from the frozen rows themselves:

- Each row carries the response id.
- All rows share one operation, and every row other than the root `invoke_agent karel-v2:3` (`ec2347fbf4286077`) has that root as its parent.
- The five tool-call ids are pinned in order.
- All 19 operation spans succeeded with `ItemCount=1`, meaning no sampling.
- Each result's length matches the server's length.
- Each knowledge-base output ends with its end-of-content marker, and each Fabric output is complete JSON.
- The client's `mcp_call` order matches the server's.
- Each replayed `mcp_call` takes its server label and tool name from the recorded span's `toolName` (`mcp_<label>.<name>`). This keeps the replay compatible with the strict per-server tool allowlist added in #13, which rejects calls without a name.

The replay then scores the answer with the final checker in `src/`. The expected output:

- with returned outputs: `True []`;
- with the outputs blanked (control): `False`, with 6 failures.

## In-run result vs final-checker replay

- **In-run (old checker, code 39de3d3).** v0 passed in 40.3 s and v1 in 414.2 s (8 Fabric calls). v2 passed in 285.0 s (3 Fabric and 2 `foundry_iq` calls). The in-run v2 verdict predates the citation and attribution fixes, so it is not the acceptance basis on its own.
- **Final checker (1212cfb and later), replayed against these server-side outputs linked to the response id.** v2 passes: all 📚 identifiers (the four #9 documents and SM-NAK-07) occur in the `foundry_iq` output. A text-only re-score with no outputs fails, as expected.

Client timeline offsets are the arrival times of streamed events, so they align with server span times only approximately. Correspondence is therefore established by response id and call order.
