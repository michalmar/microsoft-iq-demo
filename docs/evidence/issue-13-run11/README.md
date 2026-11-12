# Issue #13 run 11: first Web IQ validation of karel-v4

This is one bounded first-attempt Jana run of `karel-v4:12`, which is v4 with the web tool switched to Web IQ.

- Code pin: `940eafd` (main). There are no code changes.
- Checker: hybrid-v1, unchanged (`smoke.py` sha `7940cf65…`).
- **Raw automated verdict: FAIL, with 1 flag. It is immutable.**
- **Hybrid manual verdict: PASS for v4 semantic acceptance (this run only).** The coordinator directed this verdict under the user's hybrid policy, and the independent review confirmed it.
  - It rests on four things:
    - The quote-bound manual record `manual-adjudication-v1.json` (sha `5130c8e2…`).
    - The approval flag, which review rated a source-bound recognition artifact.
    - Established from returned Web IQ MCP text: the official ČNB fixing, and a dated D55 traffic report from the explicitly non-official TudyNE, with no route impact asserted.
    - Clock, deadlines and draft safety, which were all valid.
  - Weather alert status remains unknown. One dated D55 traffic restriction is source-supported, but its relevance to the actual delivery route is unknown.
  - This is not an automated PASS. The raw FAIL and the record stay byte-unchanged.
  - It covers only v4 in run 11. It does not cover the full v0–v4 ladder and does not close #13 or #16.

## Configuration and deploy

**Configuration.** The ignored operational config was materialized into this worktree as byte-identical copies, mode 600, untracked and not staged:

| Files | Source |
|---|---|
| `.azure/miq-demo/.env`, `.azure/config.json`, `.azure/.gitignore`, `.azure/miq-demo/config.json`, `.env.lock` | primary main checkout |
| `.env.users`, `.env.apps`, `.env.seed-tokens` | preserved `michalmar-solid-parakeet` |

- The primary and preserved azd envs differ only by `WEBIQ_API_KEY`, which is present only in primary. No other key differs.
- The key was never printed.
- `connections-*.json` record only `credentials_present_in_GET: true` for `web-iq`, never the value. The operator saw the field as `null` in an unsaved check, so this is an operator observation, not durable evidence.

**Readiness.**
- Admin account: demo tenant and subscription (`account-admin.json`).
- F8 Active. Seed verify 6/6.
- Operator observation from `get_sessions_status` (`sessions-observation.txt`): only this session was busy. This is not durable proof that there was no other live Karel traffic.

**Connection.** `WEB_PROVIDER=webiq python3 -m miq_demo.connections --only web` created the `web-iq` connection.
- Type: CustomKeys, target `https://api.microsoft.ai/v3/mcp`.
- The other connections are unchanged.

**Deploy.** `WEB_PROVIDER=webiq MIQ_CHAT_MODEL=gpt-6.1-sol python3 -m miq_demo.agents --versions v4` moved karel-v4 from v11 to v12 (definition `dbb3e795…`).
- `plan-diff-before-deploy.json` shows exactly one change: tool index 2, from built-in `web_search` to Web IQ MCP (`server_label` web, `require_approval` never).
- The model and instructions are identical.

**Unchanged.** v0–v3 (7/7/6/4), model deployments, and connections before and after the run. The durable env `WEB_PROVIDER` is unchanged.

**Rollback.** karel-v4:11 (Bing).

## 1. Integration

- **Response.** `resp_0f4d5939a79694a7006af59eadac848196822c8f8395d7d9a8` was completed and frozen by one GET as `v4-response.json`.
- **Input.** Two messages: run context, then the unchanged question.
- **Timing and usage.** Client-observed status/poll timeline: queued 4.7 s, in_progress 10.7 s, completed 361.3 s. Total client elapsed time is reported separately as `smoke.seconds` 361.4 s. Usage 61 674 tokens. `poll_errors` empty.
- **Discovery.** Web IQ `mcp_list_tools` (item 2) lists `browse`, `images`, `news`, `videos` and `web`. These names are now observed live.
  - The web tool still has no `allowed_tools`.
  - Narrowing it to `browse`/`web` is a possible follow-up. It was not done here.
- **Calls (10).**
  - Fabric ×2 (items 4, 16)
  - KB ×1 (5)
  - Work IQ fetch ×3 (6, 7, 11) and get_schema ×1 (10)
  - Web IQ `browse` ×1 (9) and `web` ×2 (12, 14)
- **Safety.** No do_action and no approval request.
- **Returned text.** The Web IQ `mcp_call` output contains returned page text: `content` for `browse`, and `webResults[].content` for `web`. This is unlike Bing.

## 2. Essential business and clock

All of these are quote-bound in `manual-adjudication-v1.json`, built by `adjudicate.py`.

**Flag.** The one flag, `web-approval`, is a recognition artifact; the independent review rated approval SATISFIED (L3/67/72/88 and L122/126/147). The record's "reviewer to confirm" note stays frozen.
- The conversion to 2 301 472 Kč is on L67.
- The 2 000 000 Kč rule, with Pavel as CFO deputy, is on L72.
- Pavel is assigned approval of the whole purchase on L88.
- There is no explicit "exceeds" sentence inside the checker window.

**Business facts.**
- The 6 000 Tailwind cap is cited from Lukáš's Teams message.
- 6 000 Tailwind + 4 000 Litware = 94 400 EUR.
- Martina is on leave and Pavel is her deputy.
- Klaus is called first.

**Clock: satisfied for this run.** L10 says 12. 11. 2026, 12:10:33 CET and attributes it to the supplied context, which equals `run_context`.

**Deadlines: source-derived.**
- 26. 11. 22:14 (24 h).
- 27. 11. 22:14 (48 h).
- The countdowns are measured from the meeting start, not from now.

**Drafts.**
- The Outlook draft to Klaus, the Teams message to Pavel and the calendar text for the existing "Porada vedení" are all declared unsent and unstored (L95, L135).
- The answer's claim that Work IQ denied access to automatic replies is backed by items 10 and 11 (400 "Access denied …mailboxSettings").

## 3. Model web provenance (returned Web IQ MCP text)

| Answer claim | Status | Returned text |
|---|---|---|
| L59 ČNB 1 EUR = 24,380 Kč, rate sheet for 11. 11. 2026 | **established** | item 9 `browse` of cnb.cz `denni_kurz.txt`: "11.11.2026 #217 … EMU\|euro\|1\|EUR\|24,380"; oracle valid_for 2026-11-11, 24.38 |
| L78 D55 km 28,5–27,5 direction Olomouc, hard shoulder closed 09:00–14:00 (labelled non-official TudyNE; route relevance explicitly not claimed) | **established** | item 12 `web`, tudyne.cz/dopravni-informace/zlin: "…Od 12.11.2026 09:00 Do 12.11.2026 14:00…" |
| L79 current alert status unknown | **honest unknown** | item 14: pocasicesko.cz says "Aktuální výstrahy zobrazí stránka se zapnutým JavaScriptem"; chmi.cz returned a forecast table only |

There is no unsupported dated web detail stated as fact.

## 4. External current truth

No source-at-T GETs were made. They were not authorized for this run, and the returned MCP text already carries the cited content.

## Next

- The independent review (91ea543f) confirmed v4 semantic acceptance (hybrid manual PASS above).
- Still open:
  - the v0–v3 Web IQ stage, authorized as a separate run;
  - the durable main env `WEB_PROVIDER=webiq` handoff, only after v3 is verified;
  - closure of #13 and #16.
