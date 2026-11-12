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

A proposal body can be substantive and on topic but lack the recognized address wording (a greeting or a
first/second person form). That body gets `needs-review`, not `fact`. A short, off-topic or placeholder body
still fails.

## Evidence

Raw historical runs are never edited. Rescores are versioned files next to their run. They name the policy, the
checker commit and the hashes of the raw inputs.
