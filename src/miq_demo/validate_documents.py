"""Document validator (#9): checks the actual clauses of the generated Czech documents.

Expected values are literals from the talk script, independent of the scenario data and of the
generator's formatting. Cross-artifact checks compare the documents with the scenario model.
"""
from __future__ import annotations

import re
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
        ("doc-no-december-capacity-leak",
         lambda: (False, _has(corpus, r"(?<![\d.,])6[ _.,]?000(?!\d)") or _has(corpus, r"kapacit"))),
        ("doc-no-cfo-leave-leak", lambda: (False, _has(corpus, r"dovolen"))),
    ]


def validate_documents(s: Scenario, files: Mapping[str, bytes]) -> list[Failure]:
    """Validate document bytes (``filename -> DOCX bytes``) against the scenario."""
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
