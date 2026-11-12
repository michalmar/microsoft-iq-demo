import copy
import io
import os
import subprocess
import sys
import tomllib
import unittest
from contextlib import redirect_stdout
from datetime import date

from miq_demo.scenario import SCENARIO_FILE, load_scenario
from miq_demo.validate import ScenarioValidationError, check, main, validate


def mutated(edit, demo_date=date(2026, 11, 26)):
    with SCENARIO_FILE.open("rb") as f:
        data = tomllib.load(f)
    edit(data)
    return load_scenario(demo_date, data=copy.deepcopy(data))


def failed_facts(scenario):
    return {f.fact for f in validate(scenario)}


class ValidatorTest(unittest.TestCase):
    def test_shipped_scenario_is_valid_for_several_demo_dates(self):
        for d in [
            date(2026, 11, 26),  # Thursday (default)
            date(2026, 11, 30),  # Monday: notice lands on Sunday
            date(2026, 12, 4),   # Friday
            date(2027, 1, 4),    # Monday across year end
            date(2028, 2, 29),   # leap day, Tuesday
        ]:
            with self.subTest(demo_date=d):
                self.assertEqual(validate(load_scenario(d)), [])

    def test_weekend_demo_date_fails_named_fact(self):
        for d in (date(2026, 11, 28), date(2026, 11, 29)):
            self.assertEqual(failed_facts(load_scenario(d)), {"demo-date-is-working-day"})

    def test_changed_order_value_names_total_fact(self):
        s = mutated(lambda d: d["orders"][1].update(value_czk="4200000"))
        self.assertIn("at-risk-orders-total-21.62M-CZK", failed_facts(s))

    def test_changed_facts_are_each_named(self):
        cases = {
            "order-4711-8.9M-CZK": lambda d: d["orders"][0].update(value_czk="9000000"),
            "order-4711-due-12-12": lambda d: d["orders"][0].update(due_in_days=15),
            "stock-covers-5-days": lambda d: d["product"].update(stock_units=3600),
            "shortage-9600-units": lambda d: d["product"].update(delay_days=22),
            "tailwind-otif-96": lambda d: d["suppliers"][1].update(otif_percent=95),
            "tailwind-price-9.20-EUR": lambda d: d["suppliers"][1].update(price_eur="9.30"),
            "litware-price-9.80-EUR": lambda d: d["suppliers"][2].update(price_eur="9.90"),
            "penalty-0.5-percent-per-day-44500-CZK": lambda d: d["contract"].update(
                penalty_rate_per_day_percent="0.6"
            ),
            "penalty-cap-10-percent-890k-CZK": lambda d: d["contract"].update(penalty_cap_percent="11"),
            "cfo-approval-above-2M-CZK": lambda d: d["directive"].update(cfo_approval_above_czk="3000000"),
            "single-source-92000-EUR": lambda d: d["product"].update(purchase_units=9000),
            "split-94400-EUR": lambda d: d["workiq"].update(tailwind_december_capacity_units=5000),
            "purchase-demand-10000-units": lambda d: d["product"].update(purchase_units=11000),
            "notice-sent-d-1-22:14": lambda d: d["notice"].update(sent_time="22:15"),
            "notice-deadline-today-22:14": lambda d: d["contract"].update(notice_hours=23),
            "force-majeure-proof-within-48h": lambda d: d["northwind_contract"].update(
                force_majeure_proof_hours=72
            ),
        }
        for fact, edit in cases.items():
            with self.subTest(fact=fact):
                self.assertIn(fact, failed_facts(mutated(edit)))

    def test_tailwind_capacity_leak_into_fabric_data_is_named(self):
        s = mutated(lambda d: d["suppliers"][1].update(december_capacity_units=6000))
        self.assertIn("tailwind-capacity-only-in-workiq", failed_facts(s))
        s = mutated(lambda d: d["orders"][0].update(note="Tailwind max 6 000 ks"))
        self.assertIn("tailwind-capacity-only-in-workiq", failed_facts(s))

    def test_capacity_leak_variants_are_caught(self):
        for leak in ("6_000", "6 000", "6\u00a0000", "6,000", 6000, "max 6000 ks"):
            with self.subTest(leak=leak):
                s = mutated(lambda d: d["orders"][0].update(note=leak))
                self.assertIn("tailwind-capacity-only-in-workiq", failed_facts(s))

    def test_capacity_in_any_new_non_workiq_section_is_caught(self):
        s = mutated(lambda d: d.update(notes={"x": "Tailwind capacity 6000"}))
        self.assertIn("tailwind-capacity-only-in-workiq", failed_facts(s))

    def test_benign_numbers_containing_6000_are_not_leaks(self):
        for ok in (16000, "16000", "16 000", 6000000, "6000000", 26000):
            with self.subTest(ok=ok):
                s = mutated(lambda d: d["orders"][0].update(note=ok))
                self.assertEqual(failed_facts(s), set())

    def test_missing_supplier_price_is_a_named_failure_not_a_crash(self):
        s = mutated(lambda d: d["suppliers"][1].pop("price_eur"))
        facts = failed_facts(s)
        self.assertIn("tailwind-price-9.20-EUR", facts)
        self.assertIn("single-source-92000-EUR", facts)

    def test_partial_day_stock_shortage_is_exact(self):
        s = mutated(lambda d: d["product"].update(stock_units=3100))
        self.assertEqual(s.shortage_units, 9500)
        self.assertIn("shortage-9600-units", failed_facts(s))

    def test_missing_workiq_capacity_is_named(self):
        s = mutated(lambda d: d["workiq"].pop("tailwind_december_capacity_units"))
        self.assertIn("tailwind-capacity-only-in-workiq", failed_facts(s))

    def test_check_raises_listing_every_broken_fact(self):
        s = mutated(lambda d: d["product"].update(stock_units=3600))
        with self.assertRaises(ScenarioValidationError) as ctx:
            check(s)
        self.assertIn("stock-covers-5-days", str(ctx.exception))


class CliTest(unittest.TestCase):
    def test_main_ok_and_nonzero_on_bad_date(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["--date", "2026-12-01"]), 0)
        self.assertIn("OK", out.getvalue())
        with redirect_stdout(io.StringIO()) as bad:
            self.assertEqual(main(["--date", "2026-11-28"]), 1)
        self.assertIn("demo-date-is-working-day", bad.getvalue())

    def test_module_runs_with_demo_date_env(self):
        env = {**os.environ, "DEMO_DATE": "2026-11-27"}
        r = subprocess.run(
            [sys.executable, "-m", "miq_demo.validate"], env=env, capture_output=True, text=True
        )
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
