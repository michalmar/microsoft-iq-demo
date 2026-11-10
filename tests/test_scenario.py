import unittest
from datetime import date, datetime
from decimal import Decimal

from miq_demo.scenario import load_scenario


class OrderImpactTest(unittest.TestCase):
    def test_six_at_risk_orders_total_21_62_million(self):
        s = load_scenario(date(2026, 11, 26))
        self.assertEqual(len(s.at_risk_orders), 6)
        self.assertEqual(s.at_risk_total_czk, Decimal("21620000"))

    def test_order_4711_is_8_9_million_due_12_december(self):
        s = load_scenario(date(2026, 11, 26))
        o = s.order("4711")
        self.assertEqual(o.value_czk, Decimal("8900000"))
        self.assertEqual(o.due_date, date(2026, 12, 12))


class SupplyAndMoneyTest(unittest.TestCase):
    def setUp(self):
        self.s = load_scenario(date(2026, 11, 26))

    def test_stock_covers_5_days_and_shortage_is_9600(self):
        self.assertEqual(self.s.stock_cover_days, 5)
        self.assertEqual(self.s.shortage_units, 9600)

    def test_penalty_is_890k_capped_at_44500_per_day(self):
        self.assertEqual(self.s.penalty_per_day_czk, Decimal("44500"))
        self.assertEqual(self.s.penalty_cap_czk, Decimal("890000"))

    def test_supplier_options_in_eur_with_cfo_thresholds(self):
        single = self.s.single_source_option
        self.assertEqual(single.cost_eur, Decimal("92000"))
        self.assertEqual(single.threshold_rate, Decimal("21.7"))
        split = self.s.split_option
        self.assertEqual(split.cost_eur, Decimal("94400"))
        self.assertEqual(split.threshold_rate, Decimal("21.19"))
        self.assertTrue(single.exceeds_cfo_limit(Decimal("24.30")))
        self.assertFalse(single.exceeds_cfo_limit(Decimal("21.70")))

    def test_supplier_facts(self):
        t = self.s.supplier("tailwind")
        self.assertEqual((t.otif_percent, t.price_eur), (96, Decimal("9.20")))
        self.assertEqual(self.s.supplier("litware").price_eur, Decimal("9.80"))


class DeadlineTest(unittest.TestCase):
    def test_default_demo_date_is_thursday_26_november_2026(self):
        s = load_scenario()
        self.assertEqual(s.demo_date, date(2026, 11, 26))
        self.assertEqual(s.demo_date.strftime("%A"), "Thursday")
        self.assertTrue(s.is_working_day)

    def test_notice_at_d_minus_1_2214_and_deadlines(self):
        s = load_scenario(date(2026, 11, 26))
        self.assertEqual(s.notice_sent_at, datetime(2026, 11, 25, 22, 14))
        self.assertEqual(s.notice_deadline, datetime(2026, 11, 26, 22, 14))
        self.assertEqual(s.force_majeure_proof_deadline, datetime(2026, 11, 27, 22, 14))
        self.assertEqual(s.meeting_at, datetime(2026, 11, 26, 14, 0))

    def test_monday_demo_has_notice_on_sunday_but_deadline_today(self):
        s = load_scenario(date(2026, 11, 30))
        self.assertEqual(s.notice_sent_at, datetime(2026, 11, 29, 22, 14))
        self.assertEqual(s.notice_deadline, datetime(2026, 11, 30, 22, 14))
        self.assertTrue(s.is_working_day)

    def test_weekend_demo_date_is_not_a_working_day(self):
        self.assertFalse(load_scenario(date(2026, 11, 28)).is_working_day)
        self.assertFalse(load_scenario(date(2026, 11, 29)).is_working_day)

    def test_dates_shift_with_demo_date(self):
        s = load_scenario(date(2026, 12, 3))
        self.assertEqual(s.order("4711").due_date, date(2026, 12, 19))
        self.assertEqual(s.notice_sent_at, datetime(2026, 12, 2, 22, 14))


if __name__ == "__main__":
    unittest.main()
