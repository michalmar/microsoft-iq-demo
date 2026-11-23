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
        from html.parser import HTMLParser
        import tempfile

        class SlideOnlyText(HTMLParser):
            def __init__(self):
                super().__init__()
                self._depth = 0
                self.chunks: list[str] = []

            def handle_starttag(self, tag, attrs):
                classes = set(dict(attrs).get("class", "").split())
                if tag == "section" and "slide" in classes and self._depth == 0:
                    self._depth = 1
                elif self._depth > 0 and tag == "section":
                    self._depth += 1

            def handle_endtag(self, tag):
                if self._depth > 0 and tag == "section":
                    self._depth -= 1

            def handle_data(self, data):
                if self._depth > 0:
                    self.chunks.append(data)

        mod = load_build_deck_module()
        shifted = mod.derive_deck_facts(date(2026, 12, 3))
        html = mod.render_source_html(shifted)
        p = SlideOnlyText()
        p.feed(html)
        slides_text = "".join(p.chunks).replace("\u00a0", " ")
        self.assertIn("Frontier Transformation day", slides_text)
        self.assertIn("3. 12. 2026", slides_text)
        self.assertNotIn("26. 11. 2026", slides_text)
        # Meanwhile immutable historical backup records preserve 12. 11. 2026 capture date & 11. 11. 2026 ČNB date:
        full_norm = html.replace("\u00a0", " ")
        self.assertIn("12. 11. 2026", full_norm)
        self.assertIn("11. 11. 2026", full_norm)

        with tempfile.TemporaryDirectory() as tmp:
            rc = mod.main(["--date", "2026-12-03", "--out", tmp])
            self.assertEqual(rc, 0)
            built = (Path(tmp) / "karel-microsoft-iq-prezentace.html").read_text(encoding="utf-8")
            self.assertIn("3.\u00a012.\u00a02026", built)
            self.assertTrue((Path(tmp) / "zaznamy-vysledku.html").is_file())


class RecordedEvidenceExtractionAndSanitizationTest(unittest.TestCase):
    def test_sanitize_evidence_text_redacts_all_tenant_graph_and_infra_identifiers(self):
        mod = load_build_deck_module()
        raw_sample = (
            "User martina.horakova@mngenvmcap372348.onmicrosoft.com in tenantId "
            '"tenantId": "a7b1484c-f66a-496a-b1cf-35631a50396c" '
            "chat 19:e1106a9a-967b-45cd-b135-4412e250a13c_e51e18c5-32f5-47f4-af02-a585760c169b@unq.gbl.spaces "
            "encoded 19%3Ae1106a9a-967b-45cd-b135-4412e250a13c%40unq.gbl.spaces "
            "msg AQMkAGVjNmJjMTUyLTBlOTAtNDg3MS1hMjc2LTU5MDkwNDQANWQxMGUARgAA== "
            "cal AAMkAGVjNmJjMTUyLTBlOTAtNDg3MS1hMjc2LTU5MDkwNDQANWQxMGUARgAA== "
            "sp /drives/b!J-NLDg0V8ECjN7GLgehz0NNv42wQQnlGtowFLtAQXahGDwRT8dWGQYZWv4bDfEOS/root:/03-smernice.docx "
            "uid 52aa94259c64_bW5nZW52bWNhcDM3MjM0OC5zaGFyZXBvaW50LmNvbSwwZTRiZTMyNy0xNTBk_pages_0 "
            "ws workspaces/1f683c76-8a8d-4ef5-bece-256b6f39c17a/dataagents/8ec5951c-7245-4165-99e4-a9317bdcce86 "
            "usr /users/e51e18c5-32f5-47f4-af02-a585760c169b/mailboxSettings users('e1106a9a-967b-45cd-b135-4412e250a13c') "
            "org 8:orgid:e51e18c5-32f5-47f4-af02-a585760c169b srch-miq-wpztnyltbku34.search.windows.net "
            "$skiptoken=abcDEF123_456 https://api.microsoft.ai/ck/a?!&&p=deadbeef https://api.microsoft.ai/api/ping/llmLog?IG=123 "
            "safe klaus.weber@fabrikam.example"
        )
        cleaned = mod.sanitize_evidence_text(raw_sample)
        for forbidden in (
            "mngenvmcap",
            "onmicrosoft.com",
            "unq.gbl.spaces",
            "AQMk",
            "AAMk",
            "b!J-NLDg0V",
            "bW5nZW52",
            "1f683c76-8a8d-4ef5-bece-256b6f39c17a",
            "8ec5951c-7245-4165-99e4-a9317bdcce86",
            "e51e18c5-32f5-47f4-af02-a585760c169b",
            "e1106a9a-967b-45cd-b135-4412e250a13c",
            "a7b1484c-f66a-496a-b1cf-35631a50396c",
            "srch-miq",
            "skiptoken=",
            "api.microsoft.ai/ck",
            "api.microsoft.ai/api/ping",
        ):
            self.assertNotIn(forbidden, cleaned)
        self.assertIn("klaus.weber@fabrikam.example", cleaned)

    def test_load_recorded_runs_verifies_digests_and_preserves_verbatim_answers(self):
        import base64
        import json
        import re

        mod = load_build_deck_module()
        runs = mod.load_recorded_runs()
        self.assertEqual([r.rung for r in runs], ["v0", "v1", "v2", "v3", "v4"])

        by_rung = {r.rung: r for r in runs}
        for rung in ("v0", "v1", "v2", "v3"):
            self.assertTrue(by_rung[rung].primary_live)
            self.assertFalse(by_rung[rung].is_backup_only)
            self.assertIn("issue-13-run12", by_rung[rung].source_relpath)
        self.assertTrue(by_rung["v4"].primary_live)
        self.assertTrue(by_rung["v4"].is_backup_only)
        self.assertIn("issue-13-run11", by_rung["v4"].source_relpath)

        self.assertEqual(by_rung["v0"].automated_verdict, "PASS")
        self.assertEqual(by_rung["v1"].automated_verdict, "PASS")
        self.assertEqual(by_rung["v2"].automated_verdict, "PASS")
        self.assertEqual(by_rung["v3"].automated_verdict, "FAIL")
        self.assertEqual(by_rung["v4"].automated_verdict, "FAIL")
        for r in runs:
            self.assertEqual(r.manual_verdict, "PASS")
            self.assertEqual(r.captured_date_iso, "2026-11-12")
            self.assertEqual(r.do_action_count, 0)
            self.assertEqual(r.approval_request_count, 0)
            raw = json.loads((REPO_ROOT / r.source_relpath).read_text(encoding="utf-8"))
            raw_assistant = raw["output"][-1]["content"][0]["text"]
            self.assertEqual(r.assistant_markdown, raw_assistant)
            self.assertTrue(r.bdm_headline)
            self.assertNotEqual(r.bdm_headline, r.assistant_markdown)

            blob = json.dumps(
                {
                    "summary": r.bdm_summary,
                    "tdm": r.tdm_summary,
                    "calls": [c.__dict__ for c in r.tool_calls],
                    "assistant": r.assistant_markdown,
                },
                ensure_ascii=False,
            )
            for forbidden in (
                "mngenvmcap",
                "onmicrosoft.com",
                "unq.gbl.spaces",
                "AQMk",
                "AAMk",
                "b!J-NLDg0V",
                "bW5nZW52",
                "srch-miq",
                "skiptoken=",
                "api.microsoft.ai/ck",
                "api.microsoft.ai/api/ping",
                "Seznam.cz",
                "pocasicesko.cz",
            ):
                self.assertNotIn(forbidden, blob, f"{r.rung} leaked {forbidden!r}")
            for token in re.findall(r"[A-Za-z0-9+/=_-]{40,}", blob):
                try:
                    padded = token + "=" * (-len(token) % 4)
                    decoded = base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8", errors="ignore")
                except Exception:
                    continue
                self.assertNotIn("mngenvmcap", decoded, f"{r.rung} base64 leaked tenant")
                self.assertNotIn("sharepoint.com", decoded, f"{r.rung} base64 leaked sharepoint host")

        # Verify ASSETS.md and verification doc match canonical SHA-256s, paths, and response IDs
        assets_md = (mod.DECK_DIR / "ASSETS.md").read_text(encoding="utf-8")
        verif_md = (mod.DECK_DIR / "process" / "24-simplified-live-first-verification.md").read_text(encoding="utf-8")
        for r in runs:
            self.assertIn(r.source_relpath, assets_md, f"ASSETS.md missing {r.source_relpath}")
            self.assertIn(r.sha256, assets_md, f"ASSETS.md missing sha256 for {r.rung}")
            self.assertIn(r.source_relpath, verif_md, f"24-verification missing {r.source_relpath}")
            self.assertIn(r.sha256, verif_md, f"24-verification missing sha256 for {r.rung}")
            self.assertIn(r.response_id, verif_md, f"24-verification missing response_id for {r.rung}")

        # Verify v0 ordered list with nested bullets renders as a single continuous 5-item <ol>
        from html.parser import HTMLParser

        class TopLevelOlCounter(HTMLParser):
            def __init__(self):
                super().__init__()
                self.depth = 0
                self.top_li = 0

            def handle_starttag(self, tag, attrs):
                if tag in ("ol", "ul"):
                    self.depth += 1
                elif tag == "li" and self.depth == 1:
                    self.top_li += 1

            def handle_endtag(self, tag):
                if tag in ("ol", "ul"):
                    self.depth -= 1

        v0_html = mod._render_verbatim_markdown_safe_html(by_rung["v0"].assistant_markdown)
        ol_blocks = re.findall(r"<ol[^>]*>.*?</ol>", v0_html, flags=re.DOTALL)
        self.assertEqual(len(ol_blocks), 1, f"Expected 1 continuous <ol> in v0, got {len(ol_blocks)}")
        counter = TopLevelOlCounter()
        counter.feed(ol_blocks[0])
        self.assertEqual(counter.top_li, 5)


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

        expected_ids = [f"S{i:02d}" for i in range(1, 13)]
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
        self.assertEqual(frag_by_slide, {"S03": 4, "S07": 1, "S09": 1, "S10": 1})

        # S03 progressive fragment order must be Foundry IQ -> Fabric IQ -> Work IQ -> Web IQ
        s03_match = re.search(r'<section class="slide[^"]*" id="S03"[^>]*>(.*?)</section>', html, re.S)
        self.assertIsNotNone(s03_match)
        s03_html = s03_match.group(1)
        s03_frag_titles = re.findall(
            r'<article class="iq-pillar-card frag">.*?<h3[^>]*>([^<]+)</h3>',
            s03_html,
            re.S,
        )
        self.assertEqual(s03_frag_titles, ["Foundry IQ", "Fabric IQ", "Work IQ", "Web IQ"])

        def norm(sid: str) -> str:
            return str(parser.slides[sid]["text"]).replace("\u00a0", " ")

        # Currency & spoken cast discipline across projected slides:
        # Only Jana and Karel appear as named people on slides; secondary actors stay in roles.
        for sid in expected_ids:
            t = norm(sid)
            self.assertNotIn("€", t, f"{sid} used € instead of EUR")
            for secondary_person in ("Lukáš", "Martina", "Pavel", "Klaus", "Kučera"):
                self.assertNotIn(secondary_person, t, f"{sid} leaked secondary person {secondary_person!r} onto slide")

        # Progressive anti-leak gates across cumulative IQ steps S01..S10
        anti_leak_gates = (
            ("S06", "v1+", ("3 000", "600 ks", "5 dní", "zasoby")),
            ("S07", "v2+", ("2 000 000", "2 mil.", "SM-NAK-07", "NP-2026/118", "10 000")),
            ("S08", "v3+", ("92 000", "24,380", "2 242 960", "11. 11. 2026", "ČNB")),
            ("S09", "v4", ("6 000", "4 000", "94 400", "55 200", "39 200", "2 301 472", "Teams")),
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

        # Intro slides S02..S03: Microsoft IQ concept, 4 pillars without status badges, and authentic icons
        self.assertIn("Microsoft IQ", norm("S02"))
        for pillar in ("Work IQ", "Fabric IQ", "Foundry IQ", "Web IQ"):
            self.assertIn(pillar, norm("S03"))
        for removed_status in ("GA", "Preview", "Vybraní zákazníci"):
            self.assertNotIn(removed_status, norm("S03"))
        self.assertNotIn("iq-status-pill", html)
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
        ):
            self.assertIn(bg_asset, html, f"Source HTML missing Ignite FY27 Pathways background {bg_asset}")

        # S04: Simple setup (Jana + Karel (AI) + DODAVATEL -> NAŠE VÝROBA -> ZÁKAZNÍK + A/B)
        self.assertIn("Jana", norm("S04"))
        self.assertIn("Karel (AI)", norm("S04"))
        for node_label in ("DODAVATEL", "NAŠE VÝROBA", "ZÁKAZNÍK"):
            self.assertIn(node_label, norm("S04").upper())

        # S05: Exact canonical question + 5 rungs v0..v4 with steep box height progression
        self.assertIn(facts.question, re.sub(r"\s+", " ", norm("S05")).strip())
        for rung in ("v0", "v1", "v2", "v3", "v4"):
            self.assertIn(rung, norm("S05"))
        s05_match = re.search(r'<section class="slide[^"]*" id="S05"[^>]*>(.*?)</section>', html, re.S)
        self.assertIsNotNone(s05_match)
        s05_box_heights = [
            int(h)
            for h in re.findall(r'<rect x="\d+" y="\d+" width="204" height="(\d+)" rx="14"', s05_match.group(1))
        ]
        self.assertEqual(len(s05_box_heights), 5)
        self.assertEqual(s05_box_heights, sorted(s05_box_heights))
        self.assertEqual(len(set(s05_box_heights)), 5)
        self.assertGreaterEqual(s05_box_heights[-1], 3 * s05_box_heights[0])

        # S06..S10: Five crisp revelations (BDM + TDM + data-backup-rung)
        self.assertIn("Mám obecnou radu, ne konkrétní rozhodnutí.", norm("S06"))
        self.assertIn("0", norm("S06"))

        self.assertIn("Zásoby vydrží jen 5 dní.", norm("S07"))
        self.assertIn("3 000", norm("S07"))
        self.assertIn("600", norm("S07"))
        self.assertNotIn("4711", norm("S07"))
        self.assertNotIn("21,62", norm("S07"))

        self.assertIn("Nákup nad 2 miliony musí schválit finance.", norm("S08"))
        self.assertIn("SM-NAK-07", norm("S08"))
        self.assertIn("NP-2026/118", norm("S08"))
        self.assertIn("10 000", norm("S08"))

        self.assertIn("Náš náhradní nákup je nad schvalovacím limitem.", norm("S09"))
        self.assertIn("92 000 EUR", norm("S09"))
        self.assertIn("11. 11. 2026", norm("S09"))
        self.assertIn("24,380", norm("S09"))
        self.assertIn("2 242 960", norm("S09"))

        # S10 must co-equally show BOTH Work IQ findings: supplier split + deputy approval due to CFO unavailability
        self.assertIn("Jeden dodavatel nestačí: 6 000 + 4 000.", norm("S10"))
        self.assertIn("94 400 EUR", norm("S10"))
        self.assertIn("CFO", norm("S10"))
        self.assertIn("zástupce", norm("S10"))
        self.assertIn("0×", norm("S10"))

        for sid, rung in (("S06", "v0"), ("S07", "v1"), ("S08", "v2"), ("S09", "v3"), ("S10", "v4")):
            self.assertIn(f'data-backup-rung="{rung}"', html)

        # S11: Traces & 5-step auditability
        self.assertIn("Traces", norm("S11"))
        self.assertIn("OBO", norm("S11"))
        self.assertIn("0×", norm("S11"))

        # S12: Platform governance & security closing (Microsoft Agent 365) with exact bookend header
        s12_flat = re.sub(r"\s+", " ", norm("S12")).strip()
        self.assertIn("Agent 365 - od jednoho agenta k řízenému prostředí", s12_flat)
        for pillar in ("Dohled", "Observe", "Správa", "Govern", "Zabezpečení", "Secure"):
            self.assertIn(pillar, norm("S12"))
        for unrelated in ("Carlos", "Caldova"):
            self.assertNotIn(unrelated, norm("S12"))

        # Embedded backup dialog + floating dock outside .deck-stage
        self.assertIn('id="ig-backup-dialog"', html)
        self.assertIn('id="ig-backup-dock"', html)
        self.assertIn("ZÁZNAM VÝSLEDKU – není živý běh", html)
        self.assertIn("BACKUP", html)


class OfflineDeliverablesPackageTest(unittest.TestCase):
    def test_built_package_is_offline_self_contained_with_presenter_and_records_artifacts(self):
        import base64
        import re
        import tempfile

        mod = load_build_deck_module()
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            paths = mod.build_deliverables(out_dir, demo_date=date(2026, 11, 26))
            self.assertIn("records_html", paths)

            source_doc = paths["source_html"].read_text(encoding="utf-8")
            standalone = paths["standalone_html"].read_text(encoding="utf-8")
            records_html = paths["records_html"].read_text(encoding="utf-8")
            guide_md = paths["presenter_guide_md"].read_text(encoding="utf-8")
            console_html = paths["presenter_console_html"].read_text(encoding="utf-8")

            self.assertIn("Copyright (c) 2026 Tomáš Kubica", standalone)
            self.assertIn("THE SOFTWARE IS PROVIDED", standalone)
            self.assertIn("Microsoft Corporation", standalone)

            data_uri_re = re.compile(r"data:[A-Za-z0-9.+-]+/[A-Za-z0-9.+-]+;base64,[A-Za-z0-9+/=]+")
            for html_name, html_doc in (
                ("karel-microsoft-iq-prezentace.source.html", source_doc),
                ("karel-microsoft-iq-prezentace.html", standalone),
                ("zaznamy-vysledku.html", records_html),
                ("presenter-console.html", console_html),
            ):
                self.assertEqual(
                    re.findall(r'(?:href|src)=["\']https?://', html_doc),
                    [],
                    f"{html_name} contains external http(s) href/src",
                )
                text_without_binary_uris = data_uri_re.sub("data:[binary]", html_doc)
                for forbidden in (
                    "mngenvmcap",
                    "onmicrosoft.com",
                    "unq.gbl.spaces",
                    "AQMk",
                    "AAMk",
                    "b!J-NLDg0V",
                    "bW5nZW52",
                    "srch-miq",
                    "skiptoken=",
                    "api.microsoft.ai/ck",
                    "api.microsoft.ai/api/ping",
                    "Seznam.cz",
                    "pocasicesko.cz",
                ):
                    self.assertFalse(
                        forbidden in text_without_binary_uris,
                        f"{html_name} leaked {forbidden!r}",
                    )

            for token in re.findall(r"[A-Za-z0-9+/=_-]{48,}", records_html):
                try:
                    padded = token + "=" * (-len(token) % 4)
                    decoded = base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8", errors="ignore")
                except Exception:
                    continue
                self.assertNotIn("mngenvmcap", decoded)
                self.assertNotIn("sharepoint.com", decoded)

            self.assertEqual(re.findall(r'(?:href|src)=["\']assets/', standalone), [])
            self.assertEqual(re.findall(r'url\(["\']?assets/', standalone), [])
            self.assertNotIn("assets/icon-", standalone)
            self.assertNotIn("assets/ignite/", standalone)
            self.assertNotIn("assets/backup-records.js", standalone)
            self.assertIn("data:image/jpeg;base64,", standalone)

            # Verify all 5 historical records + explicit labels + collapsible defaults + verbatim highlights
            records = mod.load_recorded_runs()
            for rec in records:
                plain_html = mod._render_verbatim_markdown_safe_html(rec.assistant_markdown, rung=None)
                highlighted_html = mod._render_verbatim_markdown_safe_html(rec.assistant_markdown, rung=rec.rung)
                marks = re.findall(r'<mark class="ig-finding-mark">(.*?)</mark>', highlighted_html, re.S)
                self.assertGreaterEqual(len(marks), 2, f"{rec.rung} should highlight key findings")
                self.assertEqual(
                    re.sub(r"</?mark[^>]*>", "", highlighted_html),
                    plain_html,
                    f"{rec.rung} highlight annotation modified verbatim rendered HTML",
                )
                if rec.rung == "v4":
                    joined_marks = " ".join(marks)
                    self.assertIn("6 000", joined_marks)
                    self.assertIn("4 000", joined_marks)
                    self.assertIn("Martina Horáková", joined_marks)
                    self.assertIn("Pavel Dvořák", joined_marks)

            for doc_label, doc_text, id_prefix in (
                ("standalone", standalone, "ig-deck-rec"),
                ("records_html", records_html, "standalone-rec"),
            ):
                self.assertIn("ZÁZNAM VÝSLEDKU – není živý běh", doc_text, doc_label)
                self.assertIn("BACKUP", doc_text, doc_label)
                for resp_prefix in (
                    "resp_06162c96",
                    "resp_0de97946",
                    "resp_0eff9b36",
                    "resp_0c0ad1e0",
                    "resp_0f4d5939",
                ):
                    self.assertIn(resp_prefix, doc_text, f"{doc_label} missing {resp_prefix}")

                for rung in ("v0", "v1", "v2", "v3", "v4"):
                    art_match = re.search(
                        rf'<article class="ig-rec-article" id="{id_prefix}-{rung}">(.*?)</article>',
                        doc_text,
                        re.S,
                    )
                    self.assertIsNotNone(art_match, f"{doc_label} missing article for {rung}")
                    art_html = art_match.group(1)
                    # Permanent historical banner must precede the first <details> so it never collapses
                    first_details_pos = art_html.find("<details")
                    banner_pos = art_html.find('class="ig-rec-banner"')
                    self.assertGreaterEqual(banner_pos, 0)
                    self.assertLess(banner_pos, first_details_pos)

                    details_tags = re.findall(r"<details\b([^>]*)>", art_html)
                    self.assertEqual(len(details_tags), 5, f"{doc_label} {rung} expected 5 collapsible boxes")
                    open_sections = []
                    all_sections = []
                    for attrs in details_tags:
                        sec_m = re.search(r'data-rec-section="([^"]+)"', attrs)
                        self.assertIsNotNone(sec_m)
                        sec_name = sec_m.group(1)
                        all_sections.append(sec_name)
                        if re.search(r"\bopen\b", attrs):
                            open_sections.append(sec_name)
                    self.assertEqual(
                        all_sections,
                        ["answer", "commentary", "tools", "provenance", "raw-markdown"],
                    )
                    self.assertEqual(
                        open_sections,
                        ["answer"],
                        f"{doc_label} {rung} must leave ONLY answer expanded by default, got {open_sections}",
                    )
                    self.assertIn('<mark class="ig-finding-mark">', art_html)

            # Standalone records_html intro card is also collapsed by default
            intro_tag = re.search(r'<details\b[^>]*data-rec-section="intro"[^>]*>', records_html)
            self.assertIsNotNone(intro_tag)
            self.assertIsNone(re.search(r"\bopen\b", intro_tag.group(0)))

            # Webapp-unified light-blue Contoso Moravia + Karel chat styling & anti-fabrication checks
            base_facts_check = mod.derive_deck_facts(date(2026, 11, 26))
            for doc_label, doc_text in (("standalone", standalone), ("records_html", records_html)):
                self.assertIn("Contoso Moravia ERP", doc_text, doc_label)
                self.assertIn("Karel · AI asistent provozu a nákupu", doc_text, doc_label)
                self.assertIn("--cp-bg: #f3f6fb", doc_text, doc_label)
                self.assertIn("--cp-accent: #1d4ed8", doc_text, doc_label)
                self.assertIn('class="cm-msg cm-msg-user"', doc_text, doc_label)
                self.assertIn(base_facts_check.question, doc_text, doc_label)
                for rung in ("v0", "v1", "v2", "v3", "v4"):
                    self.assertIn(f"Karel {rung}", doc_text, f"{doc_label} missing Karel {rung} tab")
                for fake_live in (
                    "Foundry MI připojeno",
                    "Odhlásit",
                    "Nová konverzace",
                    "Vlákno: conv_",
                    "conv_v4_",
                    "Odeslat (",
                    "<textarea",
                ):
                    self.assertNotIn(fake_live, doc_text, f"{doc_label} must not contain fake live UI {fake_live!r}")
            self.assertEqual(len(re.findall(r"<h1\b", standalone)), 1, "Deck must preserve exactly one <h1>")

            backup_phrase = "Toto je zaznamenaný běh, ne právě dokončená živá odpověď."
            expected_title = "Od jednoho agenta k řízenému prostředí (Work IQ, Fabric IQ, Foundry IQ a Web IQ)"
            for doc_name, content in (("presenter-guide.md", guide_md), ("presenter-console.html", console_html)):
                self.assertIn(expected_title, content, f"{doc_name} missing canonical presentation title")
                self.assertIn("Frontier Transformation day", content, f"{doc_name} missing event name")
                self.assertIn("30:00", content, f"{doc_name} missing 30:00 target duration")
                self.assertNotIn("Stopáž 35:00", content, f"{doc_name} still advertises old 35:00 header")
                for i in range(1, 13):
                    sid = f"S{i:02d}"
                    self.assertIn(sid, content, f"{doc_name} missing slide ID {sid}")
                for stale in ("S13", "S14", "S15", "S16", "S17", "17 snímků", "17 stran"):
                    self.assertNotIn(stale, content, f"{doc_name} still contains stale slide reference '{stale}'")
                self.assertIn(backup_phrase, content, f"{doc_name} missing verbatim backup disclosure")
                self.assertIn("Jana Králová", content, f"{doc_name} missing Jana identity context")
                self.assertIn("mcp_list_tools", content, f"{doc_name} missing Traces mcp_list_tools guidance")
                self.assertIn("ProjectManagedIdentity", content, f"{doc_name} missing ProjectManagedIdentity table detail")

            from dataclasses import replace

            base_facts = mod.derive_deck_facts(date(2026, 11, 26))
            shifted_facts = replace(
                base_facts,
                meeting_time="15:30",
                question=base_facts.question.replace("14:00", "15:30"),
            )
            self.assertNotIn("ve 14:00", mod.render_presenter_guide(shifted_facts))
            self.assertNotIn("ve 14:00", mod.render_presenter_console(shifted_facts))


if __name__ == "__main__":
    unittest.main()
