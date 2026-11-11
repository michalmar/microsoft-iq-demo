"""Fabric CSV generator: scenario model -> the 7 Czech lakehouse tables (deterministic).

Only data that belongs in Fabric is emitted. Work IQ-only facts (e.g. Tailwind's December
capacity) never reach this module: it reads ``Scenario.fabric_data`` semantics only.
Run: uv run python -m miq_demo.fabric_data [--date YYYY-MM-DD] [--out generated/fabric]
"""
from __future__ import annotations

import argparse
import csv
import io
import os
import sys
from datetime import date
from pathlib import Path

from miq_demo.scenario import Scenario, load_scenario

TABLES = (
    "dodavatele",
    "komponenty",
    "kusovnik",
    "objednavky_zakazniku",
    "zasoby",
    "vykonnost_dodavatelu",
    "udalosti_dodavatelu",
)
DEFAULT_OUT = Path("generated") / "fabric"
ROLES = {"current": "stávající", "alternative": "alternativa"}


def _supplier_rows(s: Scenario) -> list[dict]:
    return [{"dodavatel_id": x.key, "nazev": x.name, "role": ROLES[x.role]} for x in s.suppliers]


def _component_rows(s: Scenario) -> list[dict]:
    p = s.data["product"]
    return [{"komponenta_id": p["component"], "nazev": f"Konektor {p['component']}", "jednotka": "ks",
             "dodavatel_id": p["primary_supplier"]}]


def _bom_rows(s: Scenario) -> list[dict]:
    p = s.data["product"]
    return [{"vyrobek_id": p["finished_good_code"], "vyrobek_nazev": p["finished_good_name"],
             "komponenta_id": p["component"], "mnozstvi_na_kus": p["bom_units_per_finished_good"]}]


def _order_rows(s: Scenario) -> list[dict]:
    customers = {c["key"]: c["name"] for c in s.data["customers"]}
    code = s.data["product"]["finished_good_code"]
    return [{"cislo_objednavky": o.id, "zakaznik": customers[o.customer], "vyrobek_id": code,
             "hodnota_czk": int(o.value_czk), "termin_dodani": o.due_date.isoformat(), "stav": "otevřená"}
            for o in s.orders]


def _stock_rows(s: Scenario) -> list[dict]:
    p = s.data["product"]
    return [{"komponenta_id": p["component"], "sklad_ks": p["stock_units"],
             "spotreba_ks_denne": p["daily_consumption_units"], "pokryti_dnu": s.stock_cover_days,
             "datum_stavu": s.demo_date.isoformat()}]


def _performance_rows(s: Scenario) -> list[dict]:
    notes = {"litware": "cena včetně letecké přepravy"}
    return [{"dodavatel_id": x.key,
             "otif_procent": "" if x.otif_percent is None else x.otif_percent,
             "cena_eur_ks": "" if x.price_eur is None else x.price_eur,
             "poznamka": notes.get(x.key, "")}
            for x in s.suppliers]


def _event_rows(s: Scenario) -> list[dict]:
    p = s.data["product"]
    return [{"udalost_id": "UD-001", "dodavatel_id": p["primary_supplier"], "komponenta_id": p["component"],
             "typ": "zpoždění dodávky", "cas_udalosti": s.notice_sent_at.isoformat(),
             "zpozdeni_dni": p["delay_days"],
             "popis": f"Northwind Connectors oznámil zpoždění dodávek {p['component']} "
                      f"o {p['delay_days'] // 7} týdny po požáru ve výrobním závodě."}]


_BUILDERS = {
    "dodavatele": _supplier_rows,
    "komponenty": _component_rows,
    "kusovnik": _bom_rows,
    "objednavky_zakazniku": _order_rows,
    "zasoby": _stock_rows,
    "vykonnost_dodavatelu": _performance_rows,
    "udalosti_dodavatelu": _event_rows,
}


def _to_csv(rows: list[dict]) -> str:
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


def generate_csvs(s: Scenario) -> dict[str, str]:
    return {t: _to_csv(_BUILDERS[t](s)) for t in TABLES}


def write_csvs(s: Scenario, out: Path) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for table, text in generate_csvs(s).items():
        path = out / f"{table}.csv"
        path.write_bytes(text.encode("utf-8"))
        paths.append(path)
    return paths


def read_csvs(directory: Path) -> dict[str, str]:
    return {t: (directory / f"{t}.csv").read_text(encoding="utf-8") for t in TABLES if (directory / f"{t}.csv").is_file()}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="miq_demo.fabric_data", description=__doc__)
    ap.add_argument("--date", default=os.environ.get("DEMO_DATE"))
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args(argv)
    s = load_scenario(date.fromisoformat(args.date) if args.date else None)
    from miq_demo.validate import validate_fabric_csvs

    failures = validate_fabric_csvs(s, generate_csvs(s))
    for f in failures:
        print(f)
    if failures:
        return 1
    for p in write_csvs(s, args.out):
        print(f"wrote {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
