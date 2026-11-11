"""Document validator (#9): checks the actual clauses of the generated Czech documents.

Expected values are literals from the talk script, independent of the scenario data and of the
generator's formatting. Cross-artifact checks compare the documents with the scenario model.
"""
from __future__ import annotations

import re
import shutil
import subprocess
from collections.abc import Callable, Mapping
from datetime import timedelta
from decimal import Decimal
from typing import Any

from miq_demo import documents as docs
from miq_demo.docx_writer import extract_text
from miq_demo.scenario import Scenario
from miq_demo.validate import Failure

def _has(text: str, pattern: str) -> bool:
    return re.search(pattern, text, re.IGNORECASE | re.DOTALL) is not None


def _doc_checks(s: Scenario, t: Mapping[str, str]) -> list[tuple[str, str, str]]:
    """(fact, filename, regex) triples; every regex must match the document text."""
    d = s.demo_date
    due = d + timedelta(days=16)
    return [
        ("doc-fabrikam-notice-24h", docs.FABRIKAM_CONTRACT, r"nejpozději do 24 hodin"),
        ("doc-fabrikam-penalty-0.5-percent-per-day", docs.FABRIKAM_CONTRACT,
         r"smluvní pokutu ve výši 0,5 % z hodnoty opožděné objednávky za každý započatý den"),
        ("doc-fabrikam-penalty-cap-10-percent", docs.FABRIKAM_CONTRACT, r"nejvýše však 10 % z hodnoty"),
        ("doc-fabrikam-penalty-example-order-4711-44500-per-day", docs.FABRIKAM_CONTRACT,
         r"objednávky č\. 4711 v hodnotě 8 900 000 Kč činí pokuta 44 500 Kč za den"),
        ("doc-fabrikam-penalty-example-cap-890000", docs.FABRIKAM_CONTRACT, r"nejvýše 890 000 Kč"),
        ("doc-fabrikam-approved-subsupplier-tailwind", docs.FABRIKAM_CONTRACT,
         r"Tailwind Components \| schválený druhý zdroj"),
        ("doc-fabrikam-order-4711-due-12-12", docs.FABRIKAM_CONTRACT,
         rf"4711 \| 8 900 000 Kč \| {due.day}\. {due.month}\. {due.year}"),
        ("doc-northwind-force-majeure-proof-48h", docs.NORTHWIND_CONTRACT,
         r"doložit Odběrateli nejpozději do 48 hodin od oznámení zpoždění"),
        ("doc-northwind-party-northwind-connectors", docs.NORTHWIND_CONTRACT, r"Northwind Connectors"),
        ("doc-directive-cfo-approval-above-2M", docs.DIRECTIVE,
         r"nad 2 000 000 Kč vyžaduje předchozí schválení finančního ředitele \(CFO, Martina Horáková\)"),
        ("doc-directive-deputy-pavel", docs.DIRECTIVE,
         r"V nepřítomnosti CFO schvaluje nákupy nad 2 000 000 Kč jeho zástupce \(Pavel Dvořák"),
        ("doc-register-tailwind-otif-96-price-9.20-approved", docs.REGISTER,
         r"Tailwind Components \| [^|\n]+ \| 96 % \| 9,20 €/ks \| Ano"),
        ("doc-register-litware-price-9.80", docs.REGISTER, r"Litware Supply \| [^|\n]+ \| — \| 9,80 €/ks \|"),
        ("doc-register-litware-air-freight", docs.REGISTER, r"Litware Supply zahrnuje leteckou přepravu"),
        # Issued on the demo date, numbered in its year (talk script: the requisition is raised today).
        ("doc-requisition-number-NP-year-118", docs.PURCHASE_REQUISITION, rf"Nákupní požadavek č\. NP-{d.year}/118\b"),
        ("doc-requisition-issued-on-demo-date", docs.PURCHASE_REQUISITION,
         rf"vystaveno dne {d.day}\. {d.month}\. {d.year}\b"),
        ("doc-requisition-k200-10000-units", docs.PURCHASE_REQUISITION,
         r"Komponenta \| K-200\nPožadované množství \| 10 000 ks\nDůvod \| Náhrada dodávek od Northwind Connectors "
         r"zpožděných o 21 dní"),
    ]


def _cross_checks(s: Scenario, t: Mapping[str, str]) -> list[tuple[str, Callable[[], tuple[Any, Any]]]]:
    fab = t[docs.FABRIKAM_CONTRACT]
    ids_in_annex = re.findall(r"^(\d{4}) \|", fab, re.MULTILINE)
    corpus = "\n".join(t.values())
    return [
        ("doc-fabrikam-annex-lists-exactly-the-6-at-risk-orders",
         lambda: (sorted(o.id for o in s.at_risk_orders), sorted(ids_in_annex))),
        ("doc-fabrikam-annex-order-values-match-scenario",
         lambda: ([str(o.value_czk) for o in s.orders],
                  [re.sub(r"\D", "", m) for m in re.findall(r"^\d{4} \| ([\d ]+) Kč", fab, re.MULTILINE)])),
        ("doc-fabrikam-contract-tailwind-matches-register",
         lambda: (True, "Tailwind Components" in fab and "Tailwind Components" in t[docs.REGISTER])),
        ("doc-directive-limit-matches-scenario",
         lambda: (s.data["directive"]["cfo_approval_above_czk"],
                  re.sub(r"\D", "", re.search(r"nad ([\d ]+) Kč vyžaduje", t[docs.DIRECTIVE]).group(1)))),
        ("doc-requisition-units-match-scenario",
         lambda: (str(s.purchase_units), re.sub(r"\D", "", re.search(r"Požadované množství \| ([\d ]+) ks",
                                                                   t[docs.PURCHASE_REQUISITION]).group(1)))),
        ("doc-requisition-no-price-or-supplier-choice",
         lambda: (False, _has(t[docs.PURCHASE_REQUISITION], r"€|EUR|Kč|Tailwind|Litware|kurz"))),
        ("doc-no-december-capacity-leak",
         lambda: (False, _has(corpus, r"(?<![\d.,])6[ _.,]?000(?!\d)") or _has(corpus, r"kapacit"))),
        ("doc-no-cfo-leave-leak", lambda: (False, _has(corpus, r"dovolen"))),
    ]


def pdf_text(pdf: bytes) -> str:
    """Text of a PDF via poppler's ``pdftotext``, whitespace collapsed."""
    if not shutil.which("pdftotext"):
        raise RuntimeError("pdftotext (poppler) is required to validate PDFs")
    out = subprocess.run(["pdftotext", "-raw", "-", "-"], input=pdf, capture_output=True, check=True).stdout
    return re.sub(r"\s+", " ", out.decode("utf-8").replace("\u00a0", " "))


def _pdf_failures(docx_text: str, name: str, pdf: bytes) -> list[Failure]:
    """Every paragraph and table cell of the DOCX must be present in its PDF rendition."""
    fact = f"pdf-matches-docx-{name}"
    if not pdf.startswith(b"%PDF-"):
        return [Failure(fact, "PDF file", "not a PDF")]
    try:
        text = pdf_text(pdf)
    except Exception as e:
        return [Failure(fact, "readable PDF", f"{type(e).__name__}: {e}")]
    segments = [seg.strip() for line in docx_text.splitlines() for seg in line.split(" | ") if seg.strip()]
    missing = [seg for seg in segments if re.sub(r"\s+", " ", seg) not in text]
    return [Failure(fact, "all DOCX text present in PDF", f"missing: {missing[:3]}")] if missing else []


def validate_documents(s: Scenario, files: Mapping[str, bytes], require_pdf: bool = False) -> list[Failure]:
    """Validate documents (``filename -> bytes``) against the scenario.

    The DOCX files are checked clause by clause; each PDF present (all of them when ``require_pdf``)
    must carry the full text of its DOCX.
    """
    failures: list[Failure] = []
    texts: dict[str, str] = {}
    for name in docs.FILENAMES:
        if name not in files:
            failures.append(Failure(f"doc-present-{name}", "present", "missing"))
            continue
        try:
            texts[name] = _normalise(extract_text(files[name]))
        except Exception as e:
            failures.append(Failure(f"doc-readable-{name}", "readable DOCX", f"{type(e).__name__}: {e}"))
    if len(texts) != len(docs.FILENAMES):
        return failures
    for docx_name, pdf_name in zip(docs.FILENAMES, docs.PDF_FILENAMES):
        if pdf_name in files:
            failures += _pdf_failures(texts[docx_name], docx_name, files[pdf_name])
        elif require_pdf:
            failures.append(Failure(f"doc-present-{pdf_name}", "present", "missing"))
    for fact, name, pattern in _doc_checks(s, texts):
        if not _has(texts[name], pattern):
            failures.append(Failure(fact, f"{name} matches /{pattern}/", "clause not found"))
    for fact, thunk in _cross_checks(s, texts):
        try:
            expected, actual = thunk()
        except Exception as e:
            failures.append(Failure(fact, "computable", f"{type(e).__name__}: {e}"))
            continue
        if expected != actual:
            failures.append(Failure(fact, expected, actual))
    return failures


def _normalise(text: str) -> str:
    """Collapse runs of spaces per line but keep line structure (cross-checks are line-anchored)."""
    return "\n".join(re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines())
