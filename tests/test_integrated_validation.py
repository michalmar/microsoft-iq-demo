import copy
import io
import unittest
from contextlib import redirect_stdout
from datetime import date
from unittest.mock import patch

from miq_demo import documents
from miq_demo.fabric_data import generate_csvs
from miq_demo.scenario import load_scenario
from miq_demo.validate import main


class IntegratedValidationTest(unittest.TestCase):
    def test_cli_checks_scenario_fabric_workiq_and_documents_together(self):
        data = copy.deepcopy(load_scenario().data)
        data["workiq"]["chats"]["lukas"]["text"] = "No capacity information"
        scenario = load_scenario(date(2026, 11, 28), data=data)
        csvs = generate_csvs(scenario)
        csvs.pop("zasoby")
        files = documents.build_documents(scenario)
        files.pop(documents.FABRIKAM_CONTRACT)
        out = io.StringIO()
        with (
            patch("miq_demo.validate.load_scenario", return_value=scenario),
            patch("miq_demo.validate.generate_csvs", return_value=csvs),
            patch("miq_demo.documents.build_documents", return_value=files),
            redirect_stdout(out),
        ):
            self.assertEqual(main(["--date", "2026-11-28"]), 1)
        for fact in (
            "demo-date-is-working-day",
            "fabric-table-zasoby-present",
            "m365-lukas-tailwind-6000-december",
            f"doc-present-{documents.FABRIKAM_CONTRACT}",
        ):
            self.assertIn(fact, out.getvalue())

    def test_cli_reports_combined_fact_count_and_documents(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["--date", "2026-11-26"]), 0)
        self.assertIn("57 story facts + documents verified", out.getvalue())
