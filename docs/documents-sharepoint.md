# Contract documents and SharePoint (#9)

## Documents

`python3 -m miq_demo.documents [--out generated/documents] [--date YYYY-MM-DD] [--pdf]` writes four Czech DOCX
files, derived only from `scenario.toml` (the `[documents]` section holds just contract numbers and relative dates).
Output is byte-deterministic (dependency-free writer, fixed zip timestamps and properties). `--pdf` converts with
LibreOffice for reading/printing; PDFs are not uploaded and not byte-stable.

| File | Key clauses |
|---|---|
| `01-ramcova-smlouva-fabrikam.docx` | 24 h notice; 0,5 %/day, max 10 % (order 4711: 44 500 Kč/day, 890 000 Kč); approved sub-suppliers incl. Tailwind; annex with the 6 open orders |
| `02-smlouva-northwind.docx` | force-majeure proof within 48 h of delay notice |
| `03-smernice-nouzove-nakupy.docx` | purchases over 2 000 000 Kč need the CFO; deputy approves in her absence |
| `04-registr-kvalifikovanych-dodavatelu.docx` | Tailwind OTIF 96 %, 9,20 €/ks, approved second source; Litware 9,80 €/ks incl. air freight |

The documents deliberately omit Tailwind's December capacity and the CFO's leave (Work IQ only).

## Validation

`python3 -m miq_demo.validate [--documents DIR]` now also checks the document text (default: freshly generated
documents; `--documents` checks files on disk). Each failure names the broken fact (`doc-…`). Checks live in
`validate_documents.py`; expected values are literals, plus cross-artifact checks (annex orders/values vs scenario,
Tailwind in contract and register, directive limit, no capacity/leave leak).

## Team and site

`python3 -m miq_demo.sharepoint [--root DIR] [--date …] [--skip-jana-check]` (root holds the azd env and
`.env.apps`/`.env.users`, as for identities). Idempotent: finds the M365 group "Contoso Moravia – Provoz" by name
(refuses duplicates), adds missing members (Jana, Lukáš, Martina, Pavel; the admin operator owns it), teamifies only
when it is not yet a Team, and uploads with `conflictBehavior=replace` so re-runs overwrite files in place (same item
ids). It publishes non-secret `MIQ_M365_GROUP_ID`, `MIQ_TEAM_SITE_URL`, `MIQ_TEAM_SITE_ID`, `MIQ_TEAM_DRIVE_ID`
to the azd env. SharePoint rewrites Office files on upload, so verification compares the listing with the sizes
SharePoint reported, not local sizes.

Jana's view is checked with her delegated token (ROPC on the seeder app). If tenant policy requires MFA
enrollment (AADSTS50079) the stage reports `janaView.error` and exits 3; resolve via M2 (Jana's first interactive
sign-in/MFA enrollment and consent), then re-run.
