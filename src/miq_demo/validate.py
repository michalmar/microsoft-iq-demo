"""Offline validator: asserts every story fact against the scenario model.

Expected values below are deliberately literals from the talk script, independent
of the data they check. Run: uv run python -m miq_demo.validate [--date YYYY-MM-DD]
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import re
import sys
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any, Callable

from miq_demo.fabric_data import TABLES, generate_csvs
from miq_demo.scenario import Scenario, load_scenario

D = Decimal


@dataclass(frozen=True)
class Failure:
    fact: str
    expected: Any
    actual: Any

    def __str__(self) -> str:
        return f"FAIL {self.fact}: expected {self.expected!r}, got {self.actual!r}"


class ScenarioValidationError(AssertionError):
    def __init__(self, failures: list[Failure]):
        self.failures = failures
        super().__init__("\n".join(str(f) for f in failures))


CAPACITY_NUMBER = re.compile(r"(?<![\d.,])6[ _\u00a0.,]?000(?![\d])")
CAPACITY_WORD = re.compile(r"kapacit|capacity", re.IGNORECASE)


def _mentions_capacity(node: Any) -> bool:
    if isinstance(node, dict):
        return any(_mentions_capacity(k) or _mentions_capacity(v) for k, v in node.items())
    if isinstance(node, (list, tuple)):
        return any(_mentions_capacity(v) for v in node)
    text = str(node)
    return bool(CAPACITY_WORD.search(text) or CAPACITY_NUMBER.search(text))


def _leak_free(s: Scenario) -> tuple[Any, Any]:
    leaked = _mentions_capacity(s.fabric_data)
    in_workiq = s.data.get("workiq", {}).get("tailwind_december_capacity_units") == 6000
    return (False, True), (leaked, in_workiq)


def _checks(s: Scenario) -> list[tuple[str, Callable[[], tuple[Any, Any]]]]:
    d = s.demo_date
    return [
        ("demo-date-is-working-day", lambda: (True, s.is_working_day)),
        ("at-risk-orders-count-6", lambda: (6, len(s.at_risk_orders))),
        ("at-risk-orders-total-21.62M-CZK", lambda: (D("21620000"), s.at_risk_total_czk)),
        ("order-4711-8.9M-CZK", lambda: (D("8900000"), s.order("4711").value_czk)),
        # 12. 12. for the default DEMO_DATE, i.e. 16 days after "today"
        ("order-4711-due-12-12", lambda: (d + timedelta(days=16), s.order("4711").due_date)),
        ("purchase-demand-10000-units", lambda: (10000, s.purchase_units)),
        ("stock-covers-5-days", lambda: (5, s.stock_cover_days)),
        ("shortage-9600-units", lambda: (9600, s.shortage_units)),
        ("tailwind-otif-96", lambda: (96, s.supplier("tailwind").otif_percent)),
        ("tailwind-price-9.20-EUR", lambda: (D("9.20"), s.supplier("tailwind").price_eur)),
        ("tailwind-approved-second-source", lambda: (True, s.supplier("tailwind").approved_second_source)),
        ("litware-price-9.80-EUR", lambda: (D("9.80"), s.supplier("litware").price_eur)),
        ("penalty-0.5-percent-per-day-44500-CZK", lambda: (D("44500"), s.penalty_per_day_czk)),
        ("penalty-cap-10-percent-890k-CZK", lambda: (D("890000"), s.penalty_cap_czk)),
        ("cfo-approval-above-2M-CZK", lambda: (D("2000000"), D(s.data["directive"]["cfo_approval_above_czk"]))),
        ("single-source-92000-EUR", lambda: (D("92000"), s.single_source_option.cost_eur)),
        ("single-source-92000-EUR-threshold-21.7", lambda: (D("21.7"), s.single_source_option.threshold_rate)),
        ("split-94400-EUR", lambda: (D("94400"), s.split_option.cost_eur)),
        ("split-94400-EUR-threshold-21.19", lambda: (D("21.19"), s.split_option.threshold_rate)),
        ("notice-sent-d-1-22:14", lambda: (_at(d, -1, 22, 14), s.notice_sent_at)),
        ("notice-deadline-today-22:14", lambda: (_at(d, 0, 22, 14), s.notice_deadline)),
        ("force-majeure-proof-within-48h", lambda: (_at(d, 1, 22, 14), s.force_majeure_proof_deadline)),
        ("meeting-today-14:00", lambda: (_at(d, 0, 14, 0), s.meeting_at)),
        ("tailwind-capacity-only-in-workiq", lambda: _leak_free(s)),
    ]


def _at(d: date, offset: int, hh: int, mm: int) -> datetime:
    return datetime.combine(d + timedelta(days=offset), time(hh, mm))


def _table(csvs: dict[str, str], name: str) -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO(csvs[name])))


def _fabric_checks(s: Scenario, csvs: dict[str, str]) -> list[tuple[str, Callable[[], tuple[Any, Any]]]]:
    d = s.demo_date
    orders = lambda: _table(csvs, "objednavky_zakazniku")
    perf = lambda key: next(r for r in _table(csvs, "vykonnost_dodavatelu") if r["dodavatel_id"] == key)
    stock = lambda: _table(csvs, "zasoby")[0]
    event = lambda: _table(csvs, "udalosti_dodavatelu")[0]
    checks: list[tuple[str, Callable[[], tuple[Any, Any]]]] = [
        (f"fabric-table-{t}-present", (lambda t=t: (True, t in csvs and bool(_table(csvs, t))))) for t in TABLES
    ]
    checks += [
        ("fabric-order-ids-match-scenario",
         lambda: (sorted(o.id for o in s.orders), sorted(r["cislo_objednavky"] for r in orders()))),
        ("fabric-at-risk-total-21.62M-CZK", lambda: (D("21620000"), sum(D(r["hodnota_czk"]) for r in orders()))),
        ("fabric-order-4711-8.9M-CZK",
         lambda: (D("8900000"), D(next(r for r in orders() if r["cislo_objednavky"] == "4711")["hodnota_czk"]))),
        ("fabric-order-4711-due-12-12",
         lambda: (d + timedelta(days=16),
                  date.fromisoformat(next(r for r in orders() if r["cislo_objednavky"] == "4711")["termin_dodani"]))),
        ("fabric-stock-covers-5-days",
         lambda: (5, int(stock()["sklad_ks"]) // int(stock()["spotreba_ks_denne"]))),
        ("fabric-stock-cover-column-5-days", lambda: (5, int(stock()["pokryti_dnu"]))),
        ("fabric-shortage-9600-units",
         lambda: (9600, int(event()["zpozdeni_dni"]) * int(stock()["spotreba_ks_denne"]) - int(stock()["sklad_ks"]))),
        ("fabric-tailwind-otif-96", lambda: (96, int(perf("tailwind")["otif_procent"]))),
        ("fabric-tailwind-price-9.20-EUR", lambda: (D("9.20"), D(perf("tailwind")["cena_eur_ks"]))),
        ("fabric-litware-price-9.80-EUR", lambda: (D("9.80"), D(perf("litware")["cena_eur_ks"]))),
        ("fabric-notice-d-1-22:14", lambda: (_at(d, -1, 22, 14), datetime.fromisoformat(event()["cas_udalosti"]))),
        ("fabric-tailwind-capacity-absent",
         lambda: (False, any(_mentions_capacity(cell) for text in csvs.values() for row in csv.reader(io.StringIO(text)) for cell in row))),
    ]
    return checks


def validate_fabric_csvs(s: Scenario, csvs: dict[str, str]) -> list[Failure]:
    """Check generated Fabric CSVs against story facts (literals) and for the Work IQ-only leak."""
    return _run(_fabric_checks(s, csvs))


def validate_all(s: Scenario) -> list[Failure]:
    return validate(s) + validate_fabric_csvs(s, generate_csvs(s))


def all_checks(s: Scenario) -> list[tuple[str, Callable[[], tuple[Any, Any]]]]:
    from miq_demo.m365_content import m365_checks  # Work IQ seed content (#12)
    return _checks(s) + m365_checks(s)


def _run(checks: list[tuple[str, Callable[[], tuple[Any, Any]]]]) -> list[Failure]:
    failures = []
    for fact, thunk in checks:
        try:
            expected, actual = thunk()
        except Exception as e:  # a missing/garbled field is also a broken fact
            failures.append(Failure(fact, "computable", f"{type(e).__name__}: {e}"))
            continue
        if expected != actual:
            failures.append(Failure(fact, expected, actual))
    return failures


def validate(s: Scenario) -> list[Failure]:
    return _run(all_checks(s))


def check(s: Scenario) -> None:
    failures = validate(s)
    if failures:
        raise ScenarioValidationError(failures)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="miq_demo.validate", description=__doc__)
    ap.add_argument("--date", default=os.environ.get("DEMO_DATE"), help="DEMO_DATE (default: scenario default)")
    ap.add_argument("--documents", type=Path, help="validate the DOCX files in this directory instead of "
                                                   "freshly generated ones")
    args = ap.parse_args(argv)
    s = load_scenario(date.fromisoformat(args.date) if args.date else None)
    failures = validate_all(s)
    from miq_demo import documents
    from miq_demo.validate_documents import validate_documents
    names = documents.FILENAMES + documents.PDF_FILENAMES
    files = ({n: (args.documents / n).read_bytes() for n in names if (args.documents / n).is_file()}
             if args.documents else documents.build_documents(s))
    failures += validate_documents(s, files, require_pdf=bool(args.documents))
    for f in failures:
        print(f)
    if failures:
        print(f"{len(failures)} story fact(s) broken for DEMO_DATE={s.demo_date}")
        return 1
    print(f"OK: {len(all_checks(s)) + len(_fabric_checks(s, generate_csvs(s)))} story facts + documents verified for DEMO_DATE={s.demo_date} ({s.demo_date:%A})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
