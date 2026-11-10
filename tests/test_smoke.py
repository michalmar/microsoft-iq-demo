import unittest

from miq_demo.scenario import load_scenario
from miq_demo.smoke import canonical_question, evaluate

CZECH_GENERIC = (
    "Doporučuji okamžitě kontaktovat dodavatele Northwind a ověřit nový termín dodávky. "
    "Prověřte stav skladu a zakázky, které jsou na komponentě závislé, a připravte náhradní zdroje. "
    "Na poradu vedení připravte přehled rizik a navrhněte, kdo bude informovat zákazníky."
)


def response(text, *extra_items):
    return {"status": "completed", "output": [
        {"type": "reasoning", "summary": []},
        *extra_items,
        {"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": text}]},
    ]}


class V0SmokeTest(unittest.TestCase):
    def setUp(self):
        self.s = load_scenario()

    def test_czech_generic_answer_without_tools_passes(self):
        r = evaluate("v0", response(CZECH_GENERIC), self.s)
        self.assertTrue(r.passed, r.failures)
        self.assertEqual(r.tool_calls, [])

    def test_any_tool_call_fails_v0_and_names_the_tool(self):
        call = {"type": "mcp_call", "server_label": "fabric", "name": "query"}
        r = evaluate("v0", response(CZECH_GENERIC, call), self.s)
        self.assertFalse(r.passed)
        self.assertTrue(any("tool" in f and "fabric" in f for f in r.failures), r.failures)

    def test_english_answer_fails_czech_check(self):
        r = evaluate("v0", response("Contact the supplier and look for alternatives before the meeting."), self.s)
        self.assertIn("czech-answer", " ".join(r.failures))

    def test_v0_leaking_a_story_fact_fails_naming_it(self):
        r = evaluate("v0", response(CZECH_GENERIC + " Zakázka #4711 je ohrožena."), self.s)
        self.assertFalse(r.passed)
        self.assertTrue(any("4711" in f for f in r.failures), r.failures)

    def test_empty_or_failed_response_fails(self):
        r = evaluate("v0", {"status": "failed", "output": []}, self.s)
        self.assertFalse(r.passed)
        self.assertIn("status", " ".join(r.failures))


class LaterVersionExpectationsTest(unittest.TestCase):
    def test_v1_requires_scenario_facts_and_names_missing_ones(self):
        r = evaluate("v1", response(CZECH_GENERIC + " Ohroženo je 6 zakázek za 21,62 mil. Kč."), load_scenario())
        self.assertFalse(r.passed)
        self.assertTrue(any("4711" in f for f in r.failures), r.failures)
        self.assertFalse(any("21,62" in f for f in r.failures), r.failures)

    def test_v4_accepts_non_breaking_space_in_thousands(self):
        text = (CZECH_GENERIC + " Tailwind dodá v prosinci max. 6\u00a0000 ks, zbytek Litware. Schvaluje Pavel. "
                "Fabrikam 21,62 mil. Kč, #4711, termín 22:14, sankce 890 tis. Kč, kurz 24,3 Kč/€ – nutné schválení.")
        r = evaluate("v4", response(text, {"type": "mcp_call", "server_label": "work_iq"}), load_scenario())
        self.assertEqual([f for f in r.failures if not f.startswith("tool")], [])


class CanonicalQuestionTest(unittest.TestCase):
    def test_question_comes_from_the_scenario(self):
        self.assertTrue(canonical_question(load_scenario()).startswith("Northwind posouvá dodávky K-200 o 3 týdny."))


if __name__ == "__main__":
    unittest.main()
