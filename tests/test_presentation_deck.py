from __future__ import annotations

import hashlib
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
        self.assertIn("Frontier Transformation day", html)
        self.assertIn("3. 12. 2026", html)
        self.assertNotIn("25.11.", html)
        self.assertNotIn("26.11.", html)
        self.assertNotIn("26. 11. 2026", html)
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
                self.h1_texts: list[str] = []
                self._in_h1 = False
                self._cur_h1: list[str] = []
                self._cur_id: str | None = None
                self._section_depth = 0
                self._texts: list[str] = []
                self._frag_count = 0

            def handle_starttag(self, tag, attrs):
                attr_map = dict(attrs)
                classes = set(attr_map.get("class", "").split())
                if tag == "h1":
                    self.h1_count += 1
                    self._in_h1 = True
                    self._cur_h1 = []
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
                if tag == "h1" and self._in_h1:
                    self.h1_texts.append("".join(self._cur_h1))
                    self._in_h1 = False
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
                if self._in_h1:
                    self._cur_h1.append(data)
                if self._cur_id is not None:
                    self._texts.append(data)

        mod = load_build_deck_module()
        facts = mod.derive_deck_facts(date(2026, 11, 26))
        html = mod.render_source_html(facts)

        parser = SlideExtractor()
        parser.feed(html)

        expected_ids = [f"S{i:02d}" for i in range(1, 18)]
        self.assertEqual(list(parser.slides.keys()), expected_ids)
        self.assertEqual(parser.h1_count, 1)
        expected_deck_title = "Od jednoho agenta k řízenému prostředí (Work IQ, Fabric IQ, Foundry IQ a Web IQ)"
        self.assertEqual(
            re.sub(r"\s+", " ", parser.h1_texts[0].replace("\u00a0", " ")).strip(),
            expected_deck_title,
        )
        self.assertIn(f"<title>{expected_deck_title}</title>", html.replace("\u00a0", " "))

        for sid, info in parser.slides.items():
            self.assertLessEqual(
                info["word_count"],
                65,
                f"{sid} exceeds 65-word deck limit ({info['word_count']} words): {info['text']!r}",
            )

        frag_by_slide = {sid: info["frag_count"] for sid, info in parser.slides.items() if info["frag_count"]}
        self.assertEqual(frag_by_slide, {"S08": 2, "S12": 2, "S13": 2})

        def norm(sid: str) -> str:
            return str(parser.slides[sid]["text"]).replace("\u00a0", " ")

        # Currency normalization (CR-12): always CZK/Kč and EUR, never € symbol on slides
        for sid in expected_ids:
            self.assertNotIn("€", norm(sid), f"{sid} used € instead of EUR")

        # Progressive anti-leak gates across cumulative IQ steps
        anti_leak_gates = (
            ("S07", "v1+", ("3 000", "9 600", "21,62", "88 320", "94 080", "4711")),
            ("S08", "v2+", ("22:14", "44 500", "890 000", "10 000", "92 000", "SM-NAK-07", "NP-2026/118")),
            ("S10", "v3+", ("24,380", "2 242 960", "D55", "TudyNE")),
            ("S11", "v4", ("6 000", "94 400", "55 200", "39 200", "2 301 472", "4. 12.", "dovolen", "December is critical")),
        )
        for cutoff_sid, stage_label, forbidden_tokens in anti_leak_gates:
            cutoff_idx = expected_ids.index(cutoff_sid)
            for sid in expected_ids[: cutoff_idx + 1]:
                t = norm(sid)
                for forbidden in forbidden_tokens:
                    self.assertNotIn(forbidden, t, f"{sid} leaked {stage_label} fact {forbidden!r}")

        # S01: Dedicated title slide for Frontier Transformation day + authentic Microsoft vector logo
        s01_flat = re.sub(r"\s+", " ", norm("S01")).strip()
        self.assertIn(expected_deck_title, s01_flat)
        self.assertIn("Frontier Transformation day", s01_flat)
        self.assertIn("26. 11. 2026", s01_flat)
        self.assertIn('aria-label="Microsoft"', html)
        self.assertIn('<div class="cover-iq-strip" aria-hidden="true">', html)
        self.assertIn('viewBox="0 0 1576 336"', html)
        for ms_color in ("#F25022", "#7FBA00", "#00A4EF", "#FFB900"):
            self.assertIn(ms_color, html)

        # Intro slides S02..S03: Microsoft IQ concept, 4 pillars, L200 status labels, and authentic icons
        self.assertIn("Microsoft IQ", norm("S02"))
        self.assertIn("oprávnění", norm("S02").lower())
        self.assertIn("dohledatelnost", norm("S02").lower())
        self.assertIn("governance", norm("S02").lower())

        for pillar in ("Work IQ", "Fabric IQ", "Foundry IQ", "Web IQ"):
            self.assertIn(pillar, norm("S03"))
        self.assertIn("GA základ · Ontologie Preview", norm("S03"))
        self.assertIn("Vybraní zákazníci", norm("S03"))
        self.assertLessEqual(parser.slides["S03"]["word_count"], 56)
        for icon_asset in (
            "assets/icon-work-iq.png",
            "assets/ignite/icon-fabric-iq-ignite.png",
            "assets/ignite/icon-foundry-iq-ignite.svg",
            "assets/icon-web-iq.svg",
            "assets/ignite/icon-agent-365.svg",
            "assets/ignite/icon-foundry.svg",
            "assets/ignite/icon-entra-id.svg",
            "assets/ignite/icon-observability.svg",
            "assets/ignite/icon-control-plane.svg",
            "assets/ignite/icon-defender.svg",
        ):
            self.assertIn(icon_asset, html, f"Source HTML missing official Ignite/L200 icon {icon_asset}")
        for bg_asset in (
            "assets/ignite/bg-dark-title.jpeg",
            "assets/ignite/bg-light-title.jpeg",
            "assets/ignite/bg-dark-demo.jpeg",
            "assets/ignite/bg-light-demo.jpeg",
        ):
            self.assertIn(bg_asset, html, f"Source HTML missing Ignite FY27 Pathways background {bg_asset}")

        # Positive scenario & storyboard v2/v3 truth checks across Karel arc S04..S16
        self.assertNotIn("Živé demo", norm("S04"))
        self.assertIn("Karel", norm("S04"))
        self.assertIn("nemám k dispozici", norm("S07").lower())
        self.assertIn("ohrožen", norm("S08").lower())
        self.assertIn("9 600", norm("S08"))
        self.assertIn("4712", norm("S08"))
        self.assertIn("88 320", norm("S08"))

        # CR-03: v2 split cleanly across S09 (deadlines + #4711 penalty) and S10 (10 000 batch + CFO limit)
        self.assertIn("22:14", norm("S09"))
        self.assertIn("44 500", norm("S09"))
        self.assertIn("890 000", norm("S09"))
        self.assertNotIn("92 000", norm("S09"))

        self.assertIn("9 600", norm("S10"))
        self.assertIn("10 000", norm("S10"))
        self.assertIn("92 000", norm("S10"))
        self.assertIn("NP-2026/118", norm("S10"))
        self.assertIn("SM-NAK-07", norm("S10"))

        # S11 = v3 Web IQ
        self.assertIn("21,7", norm("S11"))
        self.assertIn("11. 11. 2026", norm("S11"))
        self.assertIn("24,380", norm("S11"))
        self.assertIn("2 242 960", norm("S11"))
        self.assertIn("TudyNE", norm("S11"))
        self.assertIn("počasí", norm("S11").lower())

        self.assertIn("6 000", norm("S12"))
        self.assertIn("4. 12. 2026", norm("S12"))
        self.assertIn("Pavel", norm("S12"))
        self.assertIn("Klaus", norm("S12"))
        self.assertNotIn("OOO", norm("S12"))

        # CR-04 + Spec conversion rule: S13 shows both units (ks, EUR) and explicit rate + unit (24,380 Kč/EUR, 21,19 Kč/EUR)
        self.assertIn("10 000 ks", norm("S13"))
        self.assertIn("94 400", norm("S13"))
        self.assertIn("24,380 Kč/EUR", norm("S13"))
        self.assertIn("21,19 Kč/EUR", norm("S13"))
        self.assertIn("2 301 472", norm("S13"))
        self.assertIn("58 512", norm("S13"))
        self.assertIn("1,3", norm("S13"))

        self.assertIn("neodeslan", norm("S14").lower())
        self.assertIn("0×", norm("S14"))
        self.assertIn("Plán 14:00:", norm("S14"))
        self.assertIn("web-iq", norm("S15"))
        self.assertIn("work_iq", norm("S15"))
        self.assertIn("OBO", norm("S15"))
        self.assertIn("Managed Identity", norm("S15"))
        self.assertNotIn("bing_grounding", norm("S15"))
        self.assertIn("Shrnutí případu Karel", norm("S16"))
        self.assertNotIn("Závěr a diskuse", norm("S16"))
        self.assertIn("v0 → v1–v2", norm("S16"))
        self.assertIn("v3–v4", norm("S16"))

        # S17: Platform governance & security closing (Microsoft Agent 365) with exact bookend header
        s17_flat = re.sub(r"\s+", " ", norm("S17")).strip()
        self.assertIn("Agent 365 - od jednoho agenta k řízenému prostředí", s17_flat)
        self.assertNotIn("Agent 365 mění rozmach agentů v provozní model", s17_flat)
        self.assertIn("Cílová řídicí rovina", s17_flat)
        self.assertIn("Od pilota Karel k flotile", s17_flat)
        self.assertIn("IQ dodává kontext", s17_flat)
        self.assertIn("provozní model", s17_flat)
        for pillar in ("Dohled", "Observe", "Správa", "Govern", "Zabezpečení", "Secure"):
            self.assertIn(pillar, norm("S17"))
        self.assertIn("Přehled o každém agentovi", norm("S17"))
        self.assertIn("vlastníkovi", norm("S17"))
        self.assertIn("vyšetřování hrozeb", norm("S17"))
        self.assertIn("Každý agent viditelný.", norm("S17"))
        self.assertIn("Každý agent odpovědný.", norm("S17"))
        self.assertIn("Každý agent připravený získat důvěru.", norm("S17"))
        for unrelated in ("Carlos", "Caldova"):
            self.assertNotIn(unrelated, norm("S17"))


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
            self.assertIn("Microsoft Corporation", standalone)
            self.assertEqual(re.findall(r'(?:href|src)=["\']https?://', standalone), [])
            self.assertEqual(re.findall(r'(?:href|src)=["\']assets/', standalone), [])
            self.assertEqual(re.findall(r'url\(["\']?assets/', standalone), [])
            self.assertNotIn("assets/icon-", standalone, "standalone still has unbundled assets/icon- path")
            self.assertNotIn("assets/ignite/", standalone, "standalone still has unbundled assets/ignite/ path")
            self.assertIn("data:image/jpeg;base64,", standalone, "standalone missing base64 JPEG Pathways background")
            self.assertNotIn("var(--radius-md)", standalone, "standalone contains undefined --radius-md token")
            self.assertNotIn("var(--warning", standalone, "standalone contains legacy --warning token")
            self.assertEqual(len(re.findall(r'<fieldset class="ig-multi-wrap"', standalone)), 5)
            self.assertIn("ig-stagger-in", standalone)
            self.assertIn("--ig-step-5:", standalone)
            self.assertIn(
                'html[data-theme="dark"][data-accent="green"] .deck-stage {\n      --accent: #8ce082;',
                standalone,
            )
            self.assertIn("--ig-bar-split: #ade5f1;", standalone)

            fabric_icon = mod.DECK_DIR / "assets" / "ignite" / "icon-fabric-iq-ignite.png"
            self.assertEqual(
                hashlib.sha256(fabric_icon.read_bytes()).hexdigest(),
                "c8a43866fa393000eec9e744b7e26d33567d9873b56091fe56e96245bb550ff4",
            )

            sample_css = '<style>.s01 { background-image: url("assets/ignite/bg-dark-title.jpeg"); }</style>'
            bundled_css = mod.bundle_standalone_html(sample_css, mod.DECK_DIR)
            self.assertIn('url("data:image/jpeg;base64,', bundled_css)
            self.assertNotIn("assets/ignite/bg-dark-title.jpeg", bundled_css)

            backup_phrase = "Toto je zaznamenaný běh, ne právě dokončená živá odpověď."
            expected_title = "Od jednoho agenta k řízenému prostředí (Work IQ, Fabric IQ, Foundry IQ a Web IQ)"
            for doc_name, content in (("presenter-guide.md", guide_md), ("presenter-console.html", console_html)):
                self.assertIn(expected_title, content, f"{doc_name} missing canonical presentation title")
                self.assertIn("Frontier Transformation day", content, f"{doc_name} missing event name")
                for i in range(1, 18):
                    sid = f"S{i:02d}"
                    self.assertIn(sid, content, f"{doc_name} missing slide ID {sid}")
                for stale in (
                    "S01–S15",
                    "S01`–`S15",
                    "S01 až S15",
                    "15 snímků",
                    "15 stran",
                    "S01–S16",
                    "S01`–`S16",
                    "S01 až S16",
                    "16 snímků",
                    "16 stran",
                    "závěrečném snímku S16",
                    "závěrečný snímek S16",
                    "poslední snímek S16",
                    "Agent 365 je na S16",
                    "Agent 365 mění rozmach agentů",
                ):
                    self.assertNotIn(stale, content, f"{doc_name} still contains stale slide reference '{stale}'")
                for unrelated in ("Carlos", "Caldova"):
                    self.assertNotIn(unrelated, content, f"{doc_name} mentions unrelated reference persona '{unrelated}'")
                self.assertIn(backup_phrase, content, f"{doc_name} missing verbatim backup disclosure")
                self.assertIn("Cutoff 30:00", content, f"{doc_name} missing full 30:00 cutoff for karel-v4")
                self.assertNotIn("Cutoff 28:45", content, f"{doc_name} has premature karel-v4 cutoff")
                self.assertIn("Jana Králová", content, f"{doc_name} missing Jana identity context")
                self.assertIn("Agent 365", content, f"{doc_name} missing L200 vs demo scope boundary")
                self.assertIn("Managed Identity", content, f"{doc_name} missing Foundry IQ auth boundary")
                self.assertIn("Oficiální tvrzení v L200 Customer Pitch Deck", content, f"{doc_name} missing L200 comparison table")
                self.assertIn("ProjectManagedIdentity", content, f"{doc_name} missing ProjectManagedIdentity table detail")

            self.assertIn("<table", console_html, "presenter-console.html missing L200 vs demo comparison table")
            notes_by_id = {n.id: n for n in mod._slide_presenter_notes(mod.derive_deck_facts(date(2026, 11, 26)))}
            self.assertEqual(notes_by_id["S01"].window, "00:00–00:20")
            self.assertIn("Frontier Transformation day", notes_by_id["S01"].cue)
            self.assertIn("Fabric → Foundry → Web → Work", notes_by_id["S03"].cue)
            self.assertIn("S17", notes_by_id["S03"].cue)
            self.assertEqual(notes_by_id["S16"].window, "32:00–32:45")
            self.assertEqual(notes_by_id["S16"].short_label, "Karel závěr")
            self.assertEqual(notes_by_id["S17"].window, "32:45–35:00")
            self.assertEqual(notes_by_id["S17"].short_label, "Agent 365")
            self.assertEqual(notes_by_id["S17"].title, "Agent 365 - od jednoho agenta k řízenému prostředí")
            for token in ("Observe", "Govern", "Secure", "Purview", "Entra", "Defender"):
                self.assertIn(token, notes_by_id["S17"].cue)
            self.assertIn("miq-demo", notes_by_id["S17"].guardrail)
            self.assertIn("20 s", notes_by_id["S17"].backup)

            from dataclasses import replace

            base_facts = mod.derive_deck_facts(date(2026, 11, 26))
            shifted_facts = replace(
                base_facts,
                meeting_time="15:30",
                question=base_facts.question.replace("14:00", "15:30"),
            )
            self.assertNotIn("ve 14:00", mod.render_presenter_guide(shifted_facts))
            self.assertNotIn("ve 14:00", mod.render_presenter_console(shifted_facts))

            self.assertEqual(re.findall(r'(?:href|src)=["\']https?://', console_html), [])


if __name__ == "__main__":
    unittest.main()
