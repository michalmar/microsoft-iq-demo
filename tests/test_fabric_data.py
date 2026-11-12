import csv
import io
import tempfile
import unittest
from datetime import date
from pathlib import Path

from miq_demo.fabric_data import TABLES, generate_csvs, write_csvs
from miq_demo.scenario import load_scenario
from miq_demo.validate import validate_fabric_csvs

S = load_scenario(date(2026, 11, 26))


def rows(csvs, table):
    return list(csv.DictReader(io.StringIO(csvs[table])))


def failed(scenario, csvs):
    return {f.fact for f in validate_fabric_csvs(scenario, csvs)}


class GenerationTest(unittest.TestCase):
    def test_exactly_the_seven_czech_tables(self):
        self.assertEqual(
            sorted(generate_csvs(S)),
            sorted(["dodavatele", "komponenty", "kusovnik", "objednavky_zakazniku", "zasoby",
                    "vykonnost_dodavatelu", "udalosti_dodavatelu"]),
        )
        self.assertEqual(len(TABLES), 7)

    def test_generation_is_deterministic_and_written_byte_identical(self):
        self.assertEqual(generate_csvs(S), generate_csvs(load_scenario(date(2026, 11, 26))))
        with tempfile.TemporaryDirectory() as d:
            paths = write_csvs(S, Path(d))
            first = {p.name: p.read_bytes() for p in paths}
            write_csvs(S, Path(d))
            self.assertEqual(first, {p.name: p.read_bytes() for p in paths})
            self.assertEqual(sorted(first), sorted(f"{t}.csv" for t in TABLES))

    def test_six_at_risk_orders_with_dates_relative_to_demo_date(self):
        orders = rows(generate_csvs(S), "objednavky_zakazniku")
        self.assertEqual(len(orders), 6)
        self.assertEqual(next(o for o in orders if o["cislo_objednavky"] == "4711")["termin_dodani"], "2026-12-12")
        moved = rows(generate_csvs(load_scenario(date(2026, 12, 4))), "objednavky_zakazniku")
        self.assertEqual(next(o for o in moved if o["cislo_objednavky"] == "4711")["termin_dodani"], "2026-12-20")

    def test_northwind_notice_is_the_evening_before(self):
        (event,) = rows(generate_csvs(S), "udalosti_dodavatelu")
        self.assertEqual(event["dodavatel_id"], "northwind")
        self.assertEqual(event["cas_udalosti"], "2026-11-25T22:14:00")

    def test_text_is_czech_with_diacritics(self):
        self.assertIn("Řídicí modul", generate_csvs(S)["kusovnik"])


class ValidatorOnCsvTest(unittest.TestCase):
    def test_generated_csvs_pass_for_several_demo_dates(self):
        for d in [date(2026, 11, 26), date(2026, 11, 30), date(2027, 1, 4), date(2028, 2, 29)]:
            s = load_scenario(d)
            self.assertEqual(validate_fabric_csvs(s, generate_csvs(s)), [], d)

    def test_tailwind_december_capacity_in_fabric_fails_named_fact(self):
        csvs = generate_csvs(S)
        csvs["dodavatele"] = csvs["dodavatele"].replace("alternativa", "alternativa; kapacita prosinec 6 000 ks", 1)
        self.assertIn("fabric-tailwind-capacity-absent", failed(S, csvs))

    def test_bare_6000_number_also_counts_as_capacity_leak(self):
        csvs = generate_csvs(S)
        csvs["zasoby"] += "K-999,6000,1,1,2026-11-26\n"
        self.assertIn("fabric-tailwind-capacity-absent", failed(S, csvs))

    def test_wrong_order_total_names_the_fact(self):
        csvs = generate_csvs(S)
        csvs["objednavky_zakazniku"] = csvs["objednavky_zakazniku"].replace("8900000", "8000000")
        self.assertIn("fabric-at-risk-total-21.62M-CZK", failed(S, csvs))

    def test_missing_table_fails_named_fact(self):
        csvs = generate_csvs(S)
        del csvs["zasoby"]
        self.assertIn("fabric-table-zasoby-present", failed(S, csvs))

    def test_notice_timestamp_drift_fails(self):
        csvs = generate_csvs(S)
        csvs["udalosti_dodavatelu"] = csvs["udalosti_dodavatelu"].replace("22:14", "21:14")
        self.assertIn("fabric-notice-d-1-22:14", failed(S, csvs))

    def test_order_missing_from_data_fails_cross_artifact_check(self):
        csvs = generate_csvs(S)
        csvs["objednavky_zakazniku"] = "\n".join(
            l for l in csvs["objednavky_zakazniku"].splitlines() if not l.startswith("4720")) + "\n"
        self.assertIn("fabric-order-ids-match-scenario", failed(S, csvs))

    def test_stock_cover_and_prices_are_checked(self):
        csvs = generate_csvs(S)
        csvs["vykonnost_dodavatelu"] = csvs["vykonnost_dodavatelu"].replace("9.20", "9.90")
        self.assertIn("fabric-tailwind-price-9.20-EUR", failed(S, csvs))
        csvs = generate_csvs(S)
        csvs["zasoby"] = csvs["zasoby"].replace(",5,", ",7,")
        self.assertIn("fabric-stock-cover-column-5-days", failed(S, csvs))


if __name__ == "__main__":
    unittest.main()
