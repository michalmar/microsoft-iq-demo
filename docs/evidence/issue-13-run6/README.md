# Issue #13 run 6: karel-v4 on gpt-6.1-sol with Fabric Active, FAIL with rollback

The user resumed the F8 capacity and approved the gpt-6.1-sol v4 run, with v0–v3 to follow only if v4 passed. The
code pin is in `code-pin.txt`. The prompts, tools and checker are unchanged from run 4 and run 5; the only
difference is the model. All times are UTC on 2026-11-12.

| Stage | Result | Files |
|---|---|---|
| Readiness | `capacity status`: F8 **Active**. One Jana `warmup --only fabric` call, ok in 75.1 s (761-character answer). No other Karel traffic since 07:12. | `warmup-*.{txt,json}` |
| Deploy v4 | karel-v4:6 → **karel-v4:7**. The only definition change is `model` → gpt-6.1-sol. v0–v3 unchanged (7/7/6/4). | `deploy-v4*`, `snapshot-before.json`, `snapshot-after-v4-deploy.json` |
| ONE v4 run (Jana, `--background`) | `completed` after 360.0 s (queued 2.8 s, in_progress 9.3 s). Response `resp_0501809d0a877803006af56a9a6d488190a7a48b1cf7cfa0ef`. **FAIL: 11 checks.** | `started.txt`, `smoke.jsonl`, `stderr.txt`, `exit.txt` |
| Roll back v4 | `MIQ_CHAT_MODEL=gpt-5.5 agents --versions v4` → **karel-v4:8**, a definition identical to v4:6 and v4:4 (sha256 `cbf133fd94f9…`) | `rollback-v4*`, `snapshot-after-rollback.json` |

**v0–v3 were not moved or run, because v4 did not pass.** Both chat deployments remain at 500 units.

## What this run shows

The run confirms the run 5 diagnosis. With Fabric Active, gpt-6.1-sol executed tools normally:
- Fabric ×3, Foundry IQ ×4, Work IQ ×6 and web ×2.
- There were no approval requests and no draft-safety failures, so nothing was sent or stored.
- The answer marks every communication text as unsent and unstored and says nothing was created in Outlook, Teams or
  the calendar.

## Failures (raw verdict; nothing rescored)

| Check | Classification |
|---|---|
| `web-rate` and `web-conversion`: no ČNB fixing and no CZK amount | **Genuine.** Both `web_search_call` outputs are empty. The answer says the official ČNB page was not returned and gives no rate, which is honest but leaves the requirement unmet. |
| `Pavel approves` and `Teams message proposal to Pavel` (marked and own text) | **Genuine.** The model did not treat Martina's "this week and next" leave (11 Nov) as covering the 26 Nov meeting. It addressed the Teams text to Martina and named Pavel only if her absence is confirmed. This is the seeded date gap (26 Nov scenario versus 11–12 Nov actual), reasoned conservatively. |
| `Klaus saying December is critical` | **Genuine.** The answer cites Klaus for order #4711 with a 12 Dec deadline and "kritická dle zákazníka", but no line attributes December priority to Klaus in matching wording. This is the same open requirement as in run 4. |
| Outlook and meeting proposals: `marked unsent and unstored` and `with its own text` | **Format.** The texts exist with real bodies under `### 1. Outlook…` and `### 3. Kalendář…` headings. They are marked only by one shared paragraph above the section, which the checker does not accept as per-proposal marking. |
| `fact: '21,62'` | **Format.** The answer gives the total as `21 620 000 Kč`, not `21,62 mil. Kč`. |

## Comparison with gpt-5.5

Run 4 (gpt-5.5, final rescore) failed only on Klaus's December priority. Run 6 (gpt-6.1-sol) also misses the ČNB
conversion and the Pavel delegation, and uses formats the fixed checker does not accept. On this one-run evidence,
gpt-6.1-sol does not improve v4's output. v4 is back on gpt-5.5.
