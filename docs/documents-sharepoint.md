# Contract documents and SharePoint (#9)

**Live evidence update (2026-11-11): #9 is closed.** A genuinely delegated Jana token from an isolated,
MFA-backed device-code sign-in returned `/me` as Jana and listed all 8 documents (4 DOCX + 4 PDF) in the
Contoso Moravia – Provoz library. Idempotent re-uploads overwrote the existing items without duplicates.
The temporary token/profile was discarded. See [#9 verification](https://github.com/michalmar/microsoft-iq-demo/issues/9#issuecomment-6789760950).
This was a separate delegated verification, not evidence that the CLI's ROPC check below works with MFA;
no additional code merge was needed.

## Documents

`python3 -m miq_demo.documents [--out generated/documents] [--date YYYY-MM-DD] [--no-pdf]` writes four Czech
documents as DOCX and PDF (8 files; same names, `.pdf`), derived only from `scenario.toml` (the `[documents]`
section holds just contract numbers and relative dates). DOCX output is byte-deterministic (dependency-free
writer, fixed zip timestamps and properties). PDFs are converted with LibreOffice (`soffice`) and the only varying
bytes (timestamps, file ID, checksum) are pinned afterwards, so they are byte-identical across runs for the same
LibreOffice build. `--no-pdf` skips them.

| File | Key clauses |
|---|---|
| `01-ramcova-smlouva-fabrikam.docx` | 24 h notice; 0,5 %/day, max 10 % (order 4711: 44 500 Kč/day, 890 000 Kč); approved sub-suppliers incl. Tailwind; annex with the 6 open orders |
| `02-smlouva-northwind.docx` | force-majeure proof within 48 h of delay notice |
| `03-smernice-nouzove-nakupy.docx` | purchases over 2 000 000 Kč need the CFO; deputy approves in her absence |
| `04-registr-kvalifikovanych-dodavatelu.docx` | Tailwind OTIF 96 %, 9,20 €/ks, approved second source; Litware 9,80 €/ks incl. air freight |

The documents deliberately omit Tailwind's December capacity and the CFO's leave (Work IQ only).

## Validation

`python3 -m miq_demo.validate [--documents DIR]` now also checks the document text (default: freshly generated
DOCX; `--documents` checks files on disk, DOCX and PDF, PDFs required). Each PDF must contain every paragraph and
table cell of its DOCX (read with poppler `pdftotext`). Each failure names the broken fact (`doc-…`). Checks live in
`validate_documents.py`; expected values are literals, plus cross-artifact checks (annex orders/values vs scenario,
Tailwind in contract and register, directive limit, no capacity/leave leak).

## Team and site

`python3 -m miq_demo.sharepoint [--root DIR] [--date …] [--skip-jana-check]` (root holds the azd env and
`.env.apps`/`.env.users`, as for identities). Idempotent: finds the M365 group "Contoso Moravia – Provoz" by name
(refuses duplicates), adds missing members (Jana, Lukáš, Martina, Pavel; the admin operator owns it), teamifies only
when it is not yet a Team, and uploads all 8 files (DOCX + PDF) with `conflictBehavior=replace` so re-runs overwrite files in place (same item
ids). It publishes non-secret `MIQ_M365_GROUP_ID`, `MIQ_TEAM_SITE_URL`, `MIQ_TEAM_SITE_ID`, `MIQ_TEAM_DRIVE_ID`
to the azd env. SharePoint rewrites Office files on upload, so verification compares the listing with the sizes
SharePoint reported, not local sizes.

Jana's view is checked with her delegated token (ROPC on the seeder app). If tenant policy requires MFA
enrollment (AADSTS50079) the stage reports `janaView.error` and exits 3; resolve via M2 (Jana's first interactive
sign-in/MFA enrollment and any required consent), then verify with an MFA-backed delegated token.
Completing MFA does not make the ROPC check compatible with that policy.
