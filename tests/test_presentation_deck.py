from __future__ import annotations

import importlib.util
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
BUILD_DECK_PATH = REPO_ROOT / "presentations" / "microsoft-iq-demo" / "build_deck.py"


def load_build_deck_module():
    if not BUILD_DECK_PATH.exists():
        raise FileNotFoundError(f"Missing presentation builder module: {BUILD_DECK_PATH}")
    spec = importlib.util.spec_from_file_location("miq_presentation_build_deck", BUILD_DECK_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    import sys

    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class DeckFactsDerivationTest(unittest.TestCase):
    def test_derive_deck_facts_matches_canonical_scenario(self):
        mod = load_build_deck_module()
        facts = mod.derive_deck_facts(date(2026, 11, 26))

        self.assertEqual(facts.company_name, "Contoso Moravia a.s.")
        self.assertEqual(facts.company_city, "Zlín")
        self.assertEqual(facts.component_code, "K-200")
        self.assertEqual(facts.finished_good_code, "CM-100")
        self.assertEqual(
            facts.question,
            "Northwind posouvá dodávky K-200 o 3 týdny. Co mám udělat? Připrav mi doporučení na poradu vedení ve 14:00.",
        )
        self.assertEqual(facts.stock_units, 3000)
        self.assertEqual(facts.daily_consumption_units, 600)
        self.assertEqual(facts.stock_cover_days, 5)
        self.assertEqual(facts.delay_days, 21)
        self.assertEqual(facts.shortage_units, 9600)
        self.assertEqual(facts.batch_buffer_units, 400)
        self.assertEqual(facts.purchase_units, 10000)

        self.assertEqual(len(facts.orders), 6)
        self.assertEqual(facts.at_risk_total_czk, Decimal("21620000"))
        self.assertEqual(facts.order_4711_value_czk, Decimal("8900000"))
        self.assertEqual(facts.order_4711_due_cs, "12.\u00a012.\u00a02026")
        self.assertEqual(facts.earliest_order_id, "4712")
        self.assertEqual(facts.earliest_order_due_cs, "8.\u00a012.\u00a02026")

        self.assertEqual(facts.notice_sent_cs, "25.\u00a011.\u00a02026 22:14")
        self.assertEqual(facts.notice_deadline_cs, "26.\u00a011.\u00a02026 22:14")
        self.assertEqual(facts.force_majeure_deadline_cs, "27.\u00a011.\u00a02026 22:14")
        self.assertEqual(facts.penalty_per_day_czk, Decimal("44500"))
        self.assertEqual(facts.penalty_cap_czk, Decimal("890000"))

        self.assertEqual(facts.v1_tailwind_9600_eur, Decimal("88320.00"))
        self.assertEqual(facts.v1_litware_9600_eur, Decimal("94080.00"))

        self.assertEqual(facts.v3_cost_eur, Decimal("92000.00"))
        self.assertEqual(facts.v3_threshold_rate, Decimal("21.7"))
        self.assertEqual(facts.historical_cnb_rate, Decimal("24.380"))
        self.assertEqual(facts.v3_cost_czk_at_historical_rate, Decimal("2242960.00"))

        self.assertEqual(facts.tailwind_capacity_units, 6000)
        self.assertEqual(facts.litware_split_units, 4000)
        self.assertEqual(facts.v4_tailwind_eur, Decimal("55200.00"))
        self.assertEqual(facts.v4_litware_eur, Decimal("39200.00"))
        self.assertEqual(facts.v4_total_eur, Decimal("94400.00"))
        self.assertEqual(facts.v4_extra_eur, Decimal("2400.00"))
        self.assertEqual(facts.v4_threshold_rate, Decimal("21.19"))
        self.assertEqual(facts.v4_cost_czk_at_historical_rate, Decimal("2301472.00"))
        self.assertEqual(facts.v4_extra_czk_at_historical_rate, Decimal("58512.00"))
        self.assertEqual(facts.v4_extra_in_penalty_days, Decimal("1.3"))
        self.assertEqual(facts.leave_until_cs, "4.\u00a012.\u00a02026")

    def test_rendered_slides_shift_dates_with_demo_date(self):
        import tempfile

        mod = load_build_deck_module()
        shifted = mod.derive_deck_facts(date(2026, 12, 3))
        html = mod.render_source_html(shifted).replace("\u00a0", " ")
        self.assertIn("2.12. 22:14", html)
        self.assertIn("3.12. 22:14", html)
        self.assertIn("4.12. 22:14", html)
        self.assertNotIn("25.11.", html)
        self.assertNotIn("26.11.", html)
        self.assertNotIn("27.11.", html)

        with tempfile.TemporaryDirectory() as tmp:
            rc = mod.main(["--date", "2026-12-03", "--out", tmp])
            self.assertEqual(rc, 0)
            built = (Path(tmp) / "karel-microsoft-iq-prezentace.html").read_text(encoding="utf-8")
            self.assertIn("2.12. 22:14", built)


class SlideDeckProgressiveDisclosureTest(unittest.TestCase):
    def test_slides_preserve_progressive_disclosure_and_word_budget(self):
        from html.parser import HTMLParser
        import re

        class SlideExtractor(HTMLParser):
            def __init__(self):
                super().__init__()
                self.slides: dict[str, dict[str, object]] = {}
                self.h1_count = 0
                self._cur_id: str | None = None
                self._section_depth = 0
                self._texts: list[str] = []
                self._frag_count = 0

            def handle_starttag(self, tag, attrs):
                attr_map = dict(attrs)
                classes = set(attr_map.get("class", "").split())
                if tag == "h1":
                    self.h1_count += 1
                if tag == "section" and "slide" in classes and self._cur_id is None:
                    self._cur_id = attr_map["id"]
                    self._section_depth = 1
                    self._texts = []
                    self._frag_count = 0
                    return
                if self._cur_id is not None:
                    if tag == "section":
                        self._section_depth += 1
                    if "frag" in classes:
                        self._frag_count += 1

            def handle_endtag(self, tag):
                if self._cur_id is not None and tag == "section":
                    self._section_depth -= 1
                    if self._section_depth == 0:
                        full_text = "".join(self._texts)
                        words = [w for w in re.split(r"\s+", full_text.strip()) if w]
                        self.slides[self._cur_id] = {
                            "text": full_text,
                            "word_count": len(words),
                            "frag_count": self._frag_count,
                        }
                        self._cur_id = None

            def handle_data(self, data):
                if self._cur_id is not None:
                    self._texts.append(data)

        mod = load_build_deck_module()
        facts = mod.derive_deck_facts(date(2026, 11, 26))
        html = mod.render_source_html(facts)

        parser = SlideExtractor()
        parser.feed(html)

        expected_ids = [f"S{i:02d}" for i in range(1, 14)]
        self.assertEqual(list(parser.slides.keys()), expected_ids)
        self.assertEqual(parser.h1_count, 1)

        for sid, info in parser.slides.items():
            self.assertLessEqual(
                info["word_count"],
                65,
                f"{sid} exceeds 65-word deck limit ({info['word_count']} words): {info['text']!r}",
            )

        frag_by_slide = {sid: info["frag_count"] for sid, info in parser.slides.items() if info["frag_count"]}
        self.assertEqual(frag_by_slide, {"S05": 2, "S09": 2, "S10": 2})

        def norm(sid: str) -> str:
            return str(parser.slides[sid]["text"]).replace("\u00a0", " ")

        # Currency normalization (CR-12): always CZK/Kč and EUR, never € symbol on slides
        for sid in expected_ids:
            self.assertNotIn("€", norm(sid), f"{sid} used € instead of EUR")

        # Anti-leak: S01..S04 cannot reveal Fabric IQ (v1) numbers
        for sid in ("S01", "S02", "S03", "S04"):
            t = norm(sid)
            for forbidden in ("3 000", "9 600", "21,62", "88 320", "94 080", "4711"):
                self.assertNotIn(forbidden, t, f"{sid} leaked v1+ fact {forbidden!r}")

        # Anti-leak: S01..S05 cannot reveal Foundry IQ (v2) clauses/batches
        for sid in ("S01", "S02", "S03", "S04", "S05"):
            t = norm(sid)
            for forbidden in ("22:14", "44 500", "890 000", "10 000", "92 000", "SM-NAK-07", "NP-2026/118"):
                self.assertNotIn(forbidden, t, f"{sid} leaked v2+ fact {forbidden!r}")

        # Anti-leak: S01..S07 cannot reveal Web IQ (v3) exchange rate or traffic
        for sid in ("S01", "S02", "S03", "S04", "S05", "S06", "S07"):
            t = norm(sid)
            for forbidden in ("24,380", "2 242 960", "D55", "TudyNE"):
                self.assertNotIn(forbidden, t, f"{sid} leaked v3+ fact {forbidden!r}")

        # Anti-leak: S01..S08 cannot reveal Work IQ (v4) capacity cap, split, or Martina's leave
        for sid in ("S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08"):
            t = norm(sid)
            for forbidden in ("6 000", "94 400", "55 200", "39 200", "2 301 472", "4. 12.", "dovolen", "December is critical"):
                self.assertNotIn(forbidden, t, f"{sid} leaked v4 fact {forbidden!r}")

        # Positive scenario & storyboard v2 truth checks across slides S01..S13
        self.assertNotIn("Živé demo", norm("S01"))
        self.assertIn("nemám k dispozici", norm("S04").lower())
        self.assertIn("ohrožen", norm("S05").lower())
        self.assertIn("9 600", norm("S05"))
        self.assertIn("4712", norm("S05"))
        self.assertIn("88 320", norm("S05"))

        # CR-03: v2 split cleanly across S06 (deadlines + #4711 penalty) and S07 (10 000 batch + CFO limit)
        self.assertIn("22:14", norm("S06"))
        self.assertIn("44 500", norm("S06"))
        self.assertIn("890 000", norm("S06"))
        self.assertNotIn("92 000", norm("S06"))

        self.assertIn("9 600", norm("S07"))
        self.assertIn("10 000", norm("S07"))
        self.assertIn("92 000", norm("S07"))
        self.assertIn("NP-2026/118", norm("S07"))
        self.assertIn("SM-NAK-07", norm("S07"))

        # S08 = v3 Web IQ
        self.assertIn("21,7", norm("S08"))
        self.assertIn("11. 11. 2026", norm("S08"))
        self.assertIn("24,380", norm("S08"))
        self.assertIn("2 242 960", norm("S08"))
        self.assertIn("TudyNE", norm("S08"))
        self.assertIn("počasí", norm("S08").lower())

        self.assertIn("6 000", norm("S09"))
        self.assertIn("4. 12. 2026", norm("S09"))
        self.assertIn("Pavel", norm("S09"))
        self.assertIn("Klaus", norm("S09"))
        self.assertNotIn("OOO", norm("S09"))

        # CR-04 + Spec conversion rule: S10 shows both units (ks, EUR) and explicit rate + unit (24,380 Kč/EUR, 21,19 Kč/EUR)
        self.assertIn("10 000 ks", norm("S10"))
        self.assertIn("94 400", norm("S10"))
        self.assertIn("24,380 Kč/EUR", norm("S10"))
        self.assertIn("21,19 Kč/EUR", norm("S10"))
        self.assertIn("2 301 472", norm("S10"))
        self.assertIn("58 512", norm("S10"))
        self.assertIn("1,3", norm("S10"))

        self.assertIn("neodeslan", norm("S11").lower())
        self.assertIn("0×", norm("S11"))
        self.assertIn("Plán 14:00:", norm("S11"))
        self.assertIn("web-iq", norm("S12"))
        self.assertIn("work_iq", norm("S12"))
        self.assertIn("OBO", norm("S12"))
        self.assertIn("Managed Identity", norm("S12"))
        self.assertNotIn("bing_grounding", norm("S12"))
        self.assertIn("v0 → v1–v2", norm("S13"))
        self.assertIn("v3–v4", norm("S13"))


class OfflineDeliverablesPackageTest(unittest.TestCase):
    def test_built_package_is_offline_self_contained_with_presenter_artifacts(self):
        import re
        import tempfile

        mod = load_build_deck_module()
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            paths = mod.build_deliverables(out_dir, demo_date=date(2026, 11, 26))

            standalone = paths["standalone_html"].read_text(encoding="utf-8")
            guide_md = paths["presenter_guide_md"].read_text(encoding="utf-8")
            console_html = paths["presenter_console_html"].read_text(encoding="utf-8")

            self.assertIn("Copyright (c) 2026 Tomáš Kubica", standalone)
            self.assertIn("THE SOFTWARE IS PROVIDED", standalone)
            self.assertEqual(re.findall(r'(?:href|src)=["\']https?://', standalone), [])
            self.assertEqual(re.findall(r'(?:href|src)=["\']assets/', standalone), [])

            backup_phrase = "Toto je zaznamenaný běh, ne právě dokončená živá odpověď."
            for doc_name, content in (("presenter-guide.md", guide_md), ("presenter-console.html", console_html)):
                for i in range(1, 14):
                    sid = f"S{i:02d}"
                    self.assertIn(sid, content, f"{doc_name} missing slide ID {sid}")
                self.assertIn(backup_phrase, content, f"{doc_name} missing verbatim backup disclosure")
                self.assertIn("Cutoff 30:00", content, f"{doc_name} missing full 30:00 cutoff for karel-v4")
                self.assertNotIn("Cutoff 28:45", content, f"{doc_name} has premature karel-v4 cutoff")
                self.assertIn("Jana Králová", content, f"{doc_name} missing Jana identity context")

            self.assertEqual(re.findall(r'(?:href|src)=["\']https?://', console_html), [])


if __name__ == "__main__":
    unittest.main()
