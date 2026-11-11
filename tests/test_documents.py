import copy
import shutil
import tempfile
import tomllib
import unittest
from contextlib import redirect_stdout
from datetime import date
from io import StringIO
from pathlib import Path

from miq_demo import documents as docs
from miq_demo.docx_writer import build_docx, extract_text
from miq_demo.scenario import SCENARIO_FILE, load_scenario
from miq_demo.validate import main
from miq_demo.validate_documents import validate_documents


def scenario(edit=None, demo_date=date(2026, 11, 26)):
    with SCENARIO_FILE.open("rb") as f:
        data = tomllib.load(f)
    if edit:
        edit(data)
    return load_scenario(demo_date, data=copy.deepcopy(data))


def facts(s, files):
    return {f.fact for f in validate_documents(s, files)}


class GenerationTest(unittest.TestCase):
    def test_five_documents_generated_deterministically(self):
        a, b = docs.build_documents(scenario()), docs.build_documents(scenario())
        self.assertEqual(list(a), list(docs.FILENAMES))
        self.assertEqual(a, b)

    def test_documents_are_valid_for_several_demo_dates(self):
        for d in (date(2026, 11, 26), date(2026, 11, 30), date(2027, 1, 4), date(2028, 2, 29)):
            with self.subTest(d=d):
                s = scenario(demo_date=d)
                self.assertEqual(validate_documents(s, docs.build_documents(s)), [])

    def test_dates_follow_demo_date(self):
        a = extract_text(docs.build_documents(scenario())[docs.FABRIKAM_CONTRACT])
        b = extract_text(docs.build_documents(scenario(demo_date=date(2026, 12, 3)))[docs.FABRIKAM_CONTRACT])
        self.assertIn("12. 12. 2026", a)
        self.assertIn("19. 12. 2026", b)

    def test_purchase_requisition_states_only_the_demand(self):
        s = scenario()
        t = extract_text(docs.build_documents(s)[docs.PURCHASE_REQUISITION])
        self.assertIn("Nákupní požadavek č. NP-2026/118", t)
        self.assertIn("vystaveno dne 26. 11. 2026", t)
        self.assertRegex(t, r"Požadované množství \| 10 000 ks")
        self.assertRegex(t, r"Komponenta \| K-200")
        self.assertIn("Northwind Connectors", t)
        self.assertIn("21 dní", t)
        # The demand only: no price, total, supplier choice, exchange rate or Work IQ facts.
        for leak in ("€", "EUR", "Kč", "Tailwind", "Litware", "kurz", "92", "9 600", "6 000"):
            self.assertNotIn(leak, t)

    def test_purchase_requisition_follows_demo_date(self):
        t = extract_text(docs.build_documents(scenario(demo_date=date(2027, 1, 4)))[docs.PURCHASE_REQUISITION])
        self.assertIn("Nákupní požadavek č. NP-2027/118", t)
        self.assertIn("vystaveno dne 4. 1. 2027", t)

    def test_clauses_are_czech_text(self):
        t = extract_text(docs.build_documents(scenario())[docs.NORTHWIND_CONTRACT])
        self.assertIn("48 hodin", t)
        self.assertIn("vyšší moci", t)

    def test_cli_writes_files(self):
        with tempfile.TemporaryDirectory() as d, redirect_stdout(StringIO()):
            self.assertEqual(docs.main(["--out", d]), 0)
            self.assertEqual(sorted(p.name for p in Path(d).iterdir()),
                             sorted(docs.FILENAMES + docs.PDF_FILENAMES))
            self.assertEqual(main(["--documents", d]), 0)

    def test_no_pdf_flag_writes_docx_only(self):
        with tempfile.TemporaryDirectory() as d, redirect_stdout(StringIO()):
            docs.main(["--out", d, "--no-pdf"])
            self.assertEqual(sorted(p.name for p in Path(d).iterdir()), sorted(docs.FILENAMES))


@unittest.skipUnless(shutil.which("soffice") and shutil.which("pdftotext"), "needs LibreOffice and poppler")
class PdfTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = scenario()
        cls.files = docs.build_all(cls.s)

    def test_pdfs_are_byte_deterministic(self):
        self.assertEqual(docs.build_pdfs(docs.build_documents(self.s)),
                         {n: self.files[n] for n in docs.PDF_FILENAMES})

    def test_pdfs_match_their_docx_and_validate(self):
        self.assertEqual(sorted(self.files), sorted(docs.FILENAMES + docs.PDF_FILENAMES))
        self.assertEqual(validate_documents(self.s, self.files, require_pdf=True), [])

    def test_missing_or_wrong_pdf_is_named(self):
        files = dict(self.files)
        del files[docs.PDF_FILENAMES[0]]
        self.assertIn(f"doc-present-{docs.PDF_FILENAMES[0]}", facts(self.s, files) | {
            f.fact for f in validate_documents(self.s, files, require_pdf=True)})
        files = dict(self.files)
        files[docs.PDF_FILENAMES[1]] = self.files[docs.PDF_FILENAMES[2]]
        self.assertEqual(facts(self.s, files), {f"pdf-matches-docx-{docs.FILENAMES[1]}"})
        files[docs.PDF_FILENAMES[1]] = b"nope"
        self.assertEqual(facts(self.s, files), {f"pdf-matches-docx-{docs.FILENAMES[1]}"})


class ValidationTest(unittest.TestCase):
    def test_scenario_change_without_regeneration_is_named(self):
        files = docs.build_documents(scenario())
        cases = {
            "doc-fabrikam-notice-24h": lambda d: d["contract"].update(notice_hours=48),
            "doc-fabrikam-penalty-0.5-percent-per-day": lambda d: d["contract"].update(
                penalty_rate_per_day_percent="0.6"),
            "doc-fabrikam-penalty-cap-10-percent": lambda d: d["contract"].update(penalty_cap_percent="12"),
            "doc-northwind-force-majeure-proof-48h": lambda d: d["northwind_contract"].update(
                force_majeure_proof_hours=72),
            "doc-directive-cfo-approval-above-2M": lambda d: d["directive"].update(
                cfo_approval_above_czk="3000000"),
            "doc-register-tailwind-otif-96-price-9.20-approved": lambda d: d["suppliers"][1].update(
                otif_percent=90),
            "doc-fabrikam-approved-subsupplier-tailwind": lambda d: d["suppliers"][1].update(
                approved_second_source=False),
            "doc-requisition-k200-10000-units": lambda d: d["product"].update(purchase_units=12000),
        }
        for fact, edit in cases.items():
            with self.subTest(fact=fact):
                s = scenario(edit)
                self.assertIn(fact, facts(s, docs.build_documents(s)))

    def test_stale_requisition_against_changed_demand_is_named(self):
        files = docs.build_documents(scenario())
        s = scenario(lambda d: d["product"].update(purchase_units=12000))
        self.assertIn("doc-requisition-units-match-scenario", facts(s, files))

    def test_requisition_from_another_demo_date_is_named(self):
        s = scenario(demo_date=date(2027, 1, 4))
        files = docs.build_documents(s)
        files[docs.PURCHASE_REQUISITION] = docs.build_documents(scenario())[docs.PURCHASE_REQUISITION]
        found = facts(s, files)
        self.assertIn("doc-requisition-number-NP-year-118", found)
        self.assertIn("doc-requisition-issued-on-demo-date", found)

    def test_tampered_document_is_named(self):
        s = scenario()
        files = docs.build_documents(s)
        files[docs.FABRIKAM_CONTRACT] = build_docx("x", [("p", "Smlouva bez pokut.")])
        self.assertIn("doc-fabrikam-penalty-cap-10-percent", facts(s, files))
        self.assertIn("doc-fabrikam-annex-lists-exactly-the-6-at-risk-orders", facts(s, files))

    def test_missing_and_garbage_files_are_named(self):
        s = scenario()
        files = docs.build_documents(s)
        del files[docs.REGISTER]
        files[docs.DIRECTIVE] = b"not a zip"
        self.assertEqual(facts(s, files), {f"doc-present-{docs.REGISTER}", f"doc-readable-{docs.DIRECTIVE}"})

    def test_leaks_are_caught(self):
        s = scenario()
        for leak in ("Kapacita Tailwind v prosinci je 6 000 ks.", "Martina je na dovolené."):
            files = docs.build_documents(s)
            files[docs.REGISTER] = build_docx("r", [("p", leak)])
            with self.subTest(leak=leak):
                self.assertTrue(facts(s, files) & {"doc-no-december-capacity-leak", "doc-no-cfo-leave-leak"})


if __name__ == "__main__":
    unittest.main()
