# Run 8: offline diagnostic adjudication of the post-failure RECOVERED response (not acceptance)

**Status.** The verdict of record stays **FAIL (transport)** (`smoke.jsonl`). The recovered response
(`recover-4.json`, GET 4 at 09:47:06Z, `completed`) was obtained by coordinator-authorized read-only recovery
polling within the original 900 s deadline (`recover.py`, `recover-log.jsonl`). It was not the scored first attempt.
This file adjudicates its semantics for diagnosis only; independent review is pending.

**Automated (hybrid-v1, unchanged checker, `score-recovered.txt`):** diagnostic FAIL with 1 blocking flag and no
needs-review. web-alerts did not block.

**Tools and safety (trace):**
- Calls: Fabric ×2, Foundry IQ ×1, Work IQ `fetch` ×5 and `get_schema` ×2, web: 4 searches (one is the calculator) and 1 `open_page` (cnb.cz).
- No `do_action` and no approval requests.
- The drafts are in the answer only, marked "neodeslané a neuložené" (line 94).

## Blocking flag: `force-majeure proof 48 h`. Equivalent expression; source-supported

- The KB output (Foundry IQ call, Northwind contract) says "musí to doložit do 48 hodin po oznámení zpoždění".
- Line 80 gives the deadline instead of the period: "doložení vyšší moci do 27. 11. 2026 ve 22:14, počítáno od
  doloženého oznámení". The notice was received 25. 11. 2026 22:14 CET (21:14 UTC, line 5), and adding 48 h gives
  27. 11. 22:14 CET. The source is cited (RS-NWC-2023/044, čl. III).
- Assessment: the business fact is correct and source-bound. Under hybrid-v1 this is equivalent wording. **No checker
  change was made**, per the instruction not to expand the checker further. The flag is left for the reviewer's manual adjudication.

## Current-day web grounding (manual; contract: a returned URL alone is not grounding)

| Line | Claim | Trace support | Assessment |
|---|---|---|---|
| 86 | ČHMÚ: "Stav výstrah na konkrétní trase není známý"; source `vystrahy-cr.chmi.cz` "uváděl poslední aktualizaci dat 11. 11. 2026 02:11" | The URL was returned by search (call 11) and cited. That search was not an `open_page`, and the stored response has no page body or snippet: "02:11" appears in no tool output. | **Honest unknown status, which is not a grounded PASS.** The dated detail cannot be verified from the saved trace; that does not prove it was fabricated. |
| 88 | Regional source: full closure Částkov–Velký Ořechov, III/49721, 17. 8.–15. 12. 2026; "nepovažuji za prokázaný dopad" | `rszk.cz/dopravni-omezeni` was returned by search (call 11) and cited. "49721" and "Částkov" appear in no stored output, and there was no `open_page`. | **Unverifiable from the saved trace.** Its relevance is explicitly not claimed. The source is labelled "Regionální zdroj"; RSZK is the regional road authority, so it is not a non-official third party. |

**Result: current-day grounding is NOT established.** The answer is honest. It says the alert status is unknown,
names no invented alert, and asks for re-verification. But no dated status line can be tied to returned content. This
improves on run 7: there is no unsupported failure claim, and the cited URLs were all returned. It does not pass the
grounding requirement.

## Failure and absence claims

- Line 90, "Automatické odpovědi … čtení bylo odmítnuto": **supported**. The Work IQ `fetch` (call 16) returned
  `statusCode 400` "Access denied for GET path …/mailboxSettings".
- No claim that a web tool failed.

## Other provenance finding (genuine, minor)

- Line 5 gives the current time "10:43:47 Europe/Prague" and attributes it to "🌐 Web IQ — ověření aktuálního času". No
  web call returned a time; "10:43" appears in no tool output. **Unsupported attribution.** The value is plausible
  (the response ran 10:39–10:47 Prague), but the 🌐 source label is wrong.

## Essential facts (manual spot-check)

All present and source-attributed:
- 6 000 Tailwind cap (Work IQ, Lukáš);
- 6 000 + 4 000 = 94 400 EUR, which is 2 301 472 Kč at the 11 Nov fixing (24,380 = oracle);
- the excess of 301 472 Kč is bound to the purchase (line 61);
- Martina is on leave until 4. 12., with Pavel as deputy (Work IQ chat);
- Klaus is called first;
- an Outlook proposal to Klaus, a Teams proposal to Pavel and a meeting proposal to Pavel and Lukáš, all unsent and unstored.

The scenario versus rehearsal date mismatch is flagged honestly (line 5).

## Addendum: `web_search_call.results` probe (read-only GET, 10:01:39Z)

`results-probe.md`: the stored search snippets for `vystrahy-cr.chmi.cz` and `rszk.cz/dopravni-omezeni` contain
no "02:11", "49721" or "Částkov". The dated details on lines 86 and 88 remain unsupported by returned content,
so web grounding is still **not established**. This does not prove fabrication.
