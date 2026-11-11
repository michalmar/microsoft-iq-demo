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
                "📊 Fabrikam 21,62 mil. Kč, #4711, zásoba na 5 dní, chybí ≈ 9 600 ks, termín 22:14, sankce 890 tis. Kč, kurz 24,3 Kč/€ – nutné schválení.")
        r = evaluate("v4", response(text, {"type": "mcp_call", "server_label": "work_iq"}), load_scenario())
        self.assertEqual([f for f in r.failures if not f.startswith("tool")], [])


V1_ANSWER = (CZECH_GENERIC + " 📊 Ohroženo je 6 objednávek za 21,62 mil. Kč, největší #4711 (8,9 mil. Kč). "
             "Zásoba K-200 vystačí na 5 dní, chybí ≈ 9\u00a0600 ks. Alternativy: Tailwind (OTIF 96 %, 9,20 €/ks) "
             "a Litware (9,80 €/ks vč. letecké dopravy).")
FABRIC_LIST = {"type": "mcp_list_tools", "server_label": "fabric", "tools": [{"name": "DataAgent_da_contoso_moravia"}]}
FABRIC_CALL = {"type": "mcp_call", "server_label": "fabric", "name": "DataAgent_da_contoso_moravia", "output": "…"}


class V1SmokeTest(unittest.TestCase):
    def setUp(self):
        self.s = load_scenario()

    def test_fabric_answer_with_every_v1_fact_passes(self):
        r = evaluate("v1", response(V1_ANSWER, FABRIC_LIST, FABRIC_CALL), self.s)
        self.assertTrue(r.passed, r.failures)
        self.assertEqual(r.tool_calls, ["fabric", "fabric"])

    def test_each_missing_v1_fact_is_named(self):
        for token, label in [("5 dní", "stock covers 5 days"), ("9\u00a0600", "shortage"), ("Tailwind", "Tailwind"),
                             ("Litware", "Litware"), ("📊", "📊")]:
            r = evaluate("v1", response(V1_ANSWER.replace(token, "?"), FABRIC_CALL), self.s)
            self.assertTrue(any(label in f for f in r.failures), (token, r.failures))

    def test_facts_without_a_fabric_call_fail(self):
        r = evaluate("v1", response(V1_ANSWER, FABRIC_LIST), self.s)
        self.assertTrue(any("never called 'fabric'" in f for f in r.failures), r.failures)

    def test_any_other_tool_in_the_v1_trace_fails(self):
        r = evaluate("v1", response(V1_ANSWER, FABRIC_CALL, {"type": "mcp_call", "server_label": "work_iq"}), self.s)
        self.assertTrue(any("'work_iq' is not allowed" in f for f in r.failures), r.failures)

    def test_failed_fabric_call_is_reported(self):
        call = dict(FABRIC_CALL, error={"message": "401 Unauthorized"})
        r = evaluate("v1", response(V1_ANSWER, call), self.s)
        self.assertTrue(any(f.startswith("tool-error") and "401" in f for f in r.failures), r.failures)

    def test_citing_the_data_agents_working_file_fails(self):
        # observed live: the data agent appends "Zdroj: `k200_ohrozene_objednavky_a_alternativy.json`"
        for name in ("k200_ohrozene_objednavky_a_alternativy.json", "podklady_K200_20260319.csv"):
            r = evaluate("v1", response(V1_ANSWER + f" 📊 Zdroj: `{name}`", FABRIC_CALL), self.s)
            self.assertTrue(any(f.startswith("citation") and name in f for f in r.failures), r.failures)

    def test_real_fabric_tables_and_tool_label_are_valid_citations(self):
        text = V1_ANSWER + " 📊 Zdroj: Fabric IQ (datový agent), tabulky objednavky_zakazniku a zasoby.csv"
        r = evaluate("v1", response(text, FABRIC_CALL), self.s)
        self.assertTrue(r.passed, r.failures)

    def test_v0_still_must_not_know_the_shortage(self):
        r = evaluate("v0", response(CZECH_GENERIC + " Chybí 9 600 ks."), self.s)
        self.assertTrue(any("9600" in f for f in r.failures), r.failures)


class CanonicalQuestionTest(unittest.TestCase):
    def test_question_comes_from_the_scenario(self):
        self.assertTrue(canonical_question(load_scenario()).startswith("Northwind posouvá dodávky K-200 o 3 týdny."))


if __name__ == "__main__":
    unittest.main()
