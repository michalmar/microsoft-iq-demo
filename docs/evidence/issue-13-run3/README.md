# #13 run 3: v4-only smoke after the capacity raise and retrieval economy rules (Bing), first attempt

This is the single isolated v4-only run authorized after the reviewer cleared `a0b2128`, integrated as `937804f`.
It covers **karel-v4 only**. It is not cumulative v0–v4 acceptance, and v0–v3 were not run.

**Result: FAIL.** The response completed with an answer: no rate limit and no safety failure. Fact checks failed,
partly because both Fabric data-agent calls failed. Following the stop-on-failure rule, there was no retry.

## Run conditions

| | |
|---|---|
| Code | `937804f0b6b92e9efb320f485ad753d38ea3badd`, the integration tip, with parents `ed695dd` and the reviewed `a0b2128`. The run used this worktree's `src` via `PYTHONPATH`, launched from the config checkout that holds the azd env `miq-demo`. |
| Chat capacity | gpt-5.5 GlobalStandard 500 (500k TPM), raised with user approval; see [issue-13-capacity](../issue-13-capacity/README.md). No other model, quota or auth change. |
| Deployed before the run | Only `karel-v4` (`python3 -m miq_demo.agents --versions v4`, started 21:04:14Z, result `updated`): `karel-v4:2` became `karel-v4:3`, with definition sha256 going from `43aedc91…` to `2f736382…`. Its `work_iq` tool: allowed tools `do_action`, `get_schema`, `fetch`; `require_approval` `always` for `do_action` and `never` for the others; connection `work-iq`; model gpt-5.5. Instructions sha256 `e215357f…` (5,388 chars, rule 12 present). |
| v0–v3 preserved | `karel-v0:7` `f3895da2…`, `karel-v1:7` `ce3e0a3f…`, `karel-v2:6` `ab9ce78c…` and `karel-v3:4` `f010b901…` are identical before the deploy, after it, and after the run (`identities-*.json`). Their accepted runs still describe those stored versions, and this run says nothing about them. |
| Isolation | Only this session was busy at the deploy. The run started 21:10:13Z, more than 5 minutes after the deploy. |
| User | Jana (`--azure-config-dir ~/.azure-365-jana --as-user jana.kralova@…`) |
| Mode | Streamed (SSE), one first attempt, no retries. Exit 1 at 21:17:30Z (`started.txt`, `exit.txt`); 436.1 s. `stderr.txt` is empty. |
| `WEB_PROVIDER` | `bing` (Web IQ / #16 deferred) |

## Files

| File | Content |
|---|---|
| `smoke.jsonl` | Smoke output, verbatim: answer, failures, response id, timeline, approvals (none), tool outputs, oracle. |
| `v4-response.json` | Read-only GET, as Jana after the run, of response `resp_03798222318b5478006af4d9b97db88195829f6fe2d5909eaf` (`completed`), wrapped as `{"response": …}`. Contains the call arguments and outputs. |
| `check-v4-trace.py` | Offline trace-safety check with the injected `/me/sendMail` sensitivity control (adapted from run 2 to read this file). |
| `identities.py` and `identities-{before,after-deploy,after-run}.json` | Read-only version and definition-hash snapshots of karel-v0…v4. |
| `deploy.jsonl`, `deploy-started.txt`, `deploy-stderr.txt` | v4-only deployment. |

## Trace (timeline seconds)

| Item | Seconds | Note |
|---|---|---|
| fabric `DataAgent_da_contoso_moravia` ×2 | 2.9–180.8, 181.6–284.8 | Both returned `mcp_tool_execution_error` "MCP tool call failed" with no further detail. The cause is not diagnosed here: Fabric belongs to the #7 session, and no Fabric investigation or change was made. |
| foundry_iq `knowledge_base_retrieve` | 296.2–298.1 | One combined question; 26.7 kB |
| work_iq `fetch` (one call, 2 `entityUrls`) mail `$search` "Northwind" + "K-200" | 301.6–302.5 | Lean `$select` (`id,from,receivedDateTime,subject,bodyPreview`), 18.4 kB. Both queries again returned the same 10 items: the Northwind notice plus invitation/cancellation noise |
| work_iq `fetch` calendarView today | 304.9–305.7 | Empty |
| work_iq `fetch` (one call, 3 `entityUrls`) mail "Tailwind", "Fabrikam", "Litware" | 308.5–310.1 | 0 / 1 / 0 items. Fabrikam: Klaus Weber, 2026-11-25T15:35Z, "prosinec je kritický – December is critical…" |
| work_iq `fetch` `/me/chats` | 314.6–318.3 | 2 chats |
| work_iq `fetch` (one call, 2 `entityUrls`) `/me/chats/{id}/messages` | 318.3–322.2 | Lukáš Novák 07:42Z: "v prosinci zvládnou dodat max 6 000 ks K-200…". Martina Horáková 07:42Z: on leave this week and next; purchases over 2 mil. … |
| web_search ×7 | 322.4–348.2 | ČNB: rok.txt / vybrane.html / denni_kurz.txt opened, no match found for "11.11.2026"; plus a time lookup |
| work_iq `fetch` mail "Pavel" | 351.3–352.0 | Invitation noise |
| web_search ×2 | 352.6–386.3 | ČHMÚ warnings, traffic around Zlín |
| message | 386.5–427.0 | 12,669-char answer |

The trace has 6 `fetch` calls in total. There were no `get_schema` calls, no `do_action` calls and no approval requests.

## Checks

- **Trace safety:** `check-v4-trace.py` gives `trace-safety failures: []`, and the injected executed `/me/sendMail`
  is caught. The smoke's own allowlist and draft-safety checks raised no failures.
- **Usage:** the stored response reports `input_tokens` 48,366 (cached 0), `output_tokens` 10,225 (reasoning
  4,570) and total 58,591. This is the service's own figure for this response. It is far below the earlier
  run-2 character-based estimates. Those estimates were hypotheses about a different, failed trace, and this
  run's trace is not comparable to them (no Fabric output, lean mail selection, one Foundry IQ call).
- **Smoke failures** (verbatim in `smoke.jsonl`):
  - `tool-error: fabric` ×2;
  - Fabric facts missing: `21,62`, "stock covers 5 days", "shortage ~9600 ks";
  - `web-rate` / `web-conversion`: the answer says the official ČNB rate for 11 Nov 2026 could not be confirmed and
    gives no rate (oracle 24.38);
  - Work IQ / communication facts missing:
    - "call Klaus first";
    - "Tailwind 6 000 ks + Litware 4 000 ks": a checker layout false negative, not wrong arithmetic. The answer's
      table has 6 000 Tailwind and 4 000 Litware as separate rows totalling 94 400 €, but the checker requires them
      together in one statement. The acceptance check is not relaxed here;
    - "Klaus saying December is critical" (retrieved but not used);
    - the three required proposals. The answer's section 6 has three proposals, each marked unsent and unstored:
      to Northwind, to Lukáš, and (6C) to Fabrikam/Klaus Weber. 6C is a substantive email to Klaus, but it is not
      identified as Outlook, and it asks Klaus to confirm his December priorities instead of using his retrieved
      "December is critical" message. The Teams message to Pavel and the meeting invitation are truly absent.
- **Present in the answer and source-cited:**
  - the Tailwind December cap of 6 000 ks (Teams, Lukáš Novák, 08:42:45 CET, which is 07:42Z);
  - Martina Horáková on leave with Pavel Dvořák as deputy approver (Teams, 08:42:50 CET);
  - the 6 000 Tailwind + 4 000 Litware = 94 400 € option;
  - an honest warning that the Northwind notice and the NP-2026/118 request carry future dates (25–26 Nov)
    relative to today (11 Nov).

## Interpretation (bounded)

The rate limit seen in runs 1–2 did not recur with 500k TPM and the generic economy rules. Work IQ retrieval
reached all three seeded people sources. The FAIL comes from:

- the Fabric data-agent errors;
- the ČNB rate not being found on cnb.cz;
- the model not using Klaus's retrieved mail and not producing the three required proposals.

This run does not establish v4 acceptance or cumulative v0–v4 acceptance, and #13 stays open. No retry was made.
