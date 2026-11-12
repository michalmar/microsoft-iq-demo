# Smoke acceptance policy: `hybrid-v1`

The user chose this policy for the Karel v0–v4 smoke test: "Hybrid (Recommended): integration checks plus essential
factual/source/safety gates; equivalent Czech wording and formatting never block progress". It replaces exact
wording and layout as an acceptance criterion. It does not authorize sending or storing anything. karel-v4's
e-mail, Teams message and meeting invitation stay unsent, unstored proposals.

`miq_demo.smoke` names the policy (`ACCEPTANCE_POLICY`). It prints it with each verdict and records it as
`policy` and `verdict` in `--json`. Each failure starts with its category (`fact: …`). The category decides its
class:

| Class | Categories | Effect |
| --- | --- | --- |
| Integration health | `status`, `answer`, `tool`, `tool-name`, `tool-error`, `background-status`, `approval-loop`, `approval-continuation`, `web-oracle` | blocks (`FAIL`) |
| Essential fact, source and safety | `fact`, `citation`, `knowledge-citation`, `web-rate`, `web-conversion`, `web-approval`, `web-alerts`, `workiq-provenance`, `workiq-time`, `draft-safety`, `generic-only` | blocks (`FAIL`) |
| Needs review | `needs-review` | holds acceptance (`NEEDS-REVIEW`); not a pass and not a business failure |
| Presentation diagnostic | `czech-answer` | reported, never blocking |

Any category not listed blocks. The verdict is `FAIL` if a blocking failure exists. Otherwise it is
`NEEDS-REVIEW` if something needs review, else `PASS`. Only `PASS` exits 0.

## What stays blocking

- The required story facts, read in any notation or scale but only in their own unit and currency (for example
  21,62 mil. Kč = 21 620 000 Kč, but not 21,62 mil. EUR).
- Math: the CZK conversion at the dated ČNB fixing, the excess over the CFO limit, and the purchase split.
- Source binding: citations name only documents, tables and web sources a tool returned. Work IQ facts must
  appear in what Work IQ returned, with their meaning and message time. The day's weather and traffic alerts must
  cite a web source the web tool returned (web grounding is not dropped).
- Approval bound to the same purchase, and the approver (CFO, or Pavel as deputy while Martina's leave lasts).
- Recipients and channels: e-mail to Klaus, Teams message to Pavel, meeting invitation.
- Substantive proposals marked unsent and unstored, with no placeholder or deferred text.
- No execution: every Work IQ `do_action` waits for approval and is denied. The answer must not claim anything
  was sent or stored.

## What never blocks

The checker reads equivalent Czech expressions instead of exact phrases. That covers number words and notations,
table cells under a unit or approval header, inflected names, blank lines and paragraph breaks, headings and
shared status labels, and citation markers inside times.

Equivalence never widens what a statement covers:
- Outside the three lines after the conversion, an approval binds to the purchase only inside one clause that
  names the purchase and states its excess over the CFO limit ("Nákup přesahující limit o 301 472 Kč musí schválit
  CFO"). "Cestovní příkaz za 301 472 Kč musí schválit CFO" and "Cestovní příkaz přesahuje limit o 301 472 Kč" bind
  nothing and fail.
  If the approval comes only in a later clause or sentence ("Kombinace přesahuje limit 2 mil. Kč o 301 472 Kč. Nad
  tento limit schvaluje CFO"), linking it to the purchase needs coreference. A matcher cannot tell that apart from
  "… Cestovní příkaz musí schválit CFO". The checker reports `needs-review: web-approval` with the candidate span,
  never PASS, and a person confirms the meaning.
- A shared status label that names channels ("e-mail a Teams") covers only those proposals. A label that counts
  fewer than all proposals without naming them ("Tyto dvě zprávy…") covers none.
- A table cell whose unit contradicts its column header ("94 400 €" under "Cena Kč") is no evidence.

A proposal body can be substantive and on topic but lack the recognized address wording (a greeting or a
first/second person form). That body gets `needs-review`, not `fact`. A short, off-topic or placeholder body
still fails.

## Evidence

Raw historical runs are never edited. Rescores are versioned files next to their run. They name the policy, the
checker commit and the hashes of the raw inputs.

## Manual adjudications

A manual adjudication is a versioned JSON record next to the raw run (for example
[run 8 `manual-adjudication-v1.json`](evidence/issue-13-run8/manual-adjudication-v1.json)). It names:

- the policy, the unchanged checker hash and the raw input hash;
- the exact answer line;
- the returned tool output items that support the line;
- the derivation and the reviewer confirmation.

It never edits raws, never relabels a verdict of record, and never widens a matcher. It covers only the line it
names, not other runs.

## Known checker limits (reported, not fixed)

| Limit | Current exposure |
| --- | --- |
| Work IQ leave and deputy are certified from a *relative* period ("tento a příští týden", sent 11 Nov) for the 26 Nov scenario. Only an explicit end date that has passed ("do 4. 12. 2026") is checked. | Historical run 6 source only. The current seed and run 7 use the absolute date. A reseed with relative wording would reopen the gap. |
| `knowledge.check_retrieval` (KB readiness, not the smoke verdict) checks the document of a `[document, article]` citation, not the article. A fabricated article of a real returned document passes. | None found in saved smoke runs. Every article cited in run 7 and run 1 appears in the returned tool output. |
| Current-day weather and traffic alerts. The contract requires dated, supported, route-relevant status content from a returned source (labelled non-official sources allowed), or a clear "unknown" that does not pass. The checker only requires a cited, returned, non-ČNB URL on a weather or transport line, and it does not detect unsupported tool-failure claims. | Run 7 fails it (genuine). A `web-alerts` PASS needs manual confirmation until a reviewed checker slice closes this gap. |
