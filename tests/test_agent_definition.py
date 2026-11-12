import re
import unittest

from miq_demo.agent_definition import AGENT_VERSIONS, VERSION_TOOLS, agent_name, build_agent_definition, instructions
from miq_demo.config import ConfigError, load_settings


class SharedInstructionsTest(unittest.TestCase):
    def test_v0_is_a_prompt_agent_on_the_configured_chat_model_without_tools(self):
        d = build_agent_definition("v0", load_settings({}))
        self.assertEqual(d["kind"], "prompt")
        self.assertEqual(d["model"], "gpt-5.5")
        self.assertEqual(d["tools"], [])
        self.assertEqual(d["instructions"], instructions())


    def test_instructions_carry_the_presenter_rules_in_czech(self):
        text = instructions()
        for icon in "📊📚🌐👥":
            self.assertIn(icon, text)
        for rule in ("citaci", "termín", "Kvantifikuj riziko", "koncept", "Nikdy nic neodesílej", "výslovného potvrzení"):
            self.assertIn(rule, text)
        self.assertIn("Contoso Moravia a.s.", text)

    def test_citation_rule_forbids_invented_or_working_file_sources(self):
        text = instructions()
        for rule in ("skutečně vrátil", "nikdy nevymýšlej", "nejsou zdroj", "Fabric IQ (datový agent)"):
            self.assertIn(rule, text)

    def test_instructions_contain_no_story_numbers(self):
        text = instructions()
        for fact in ("21,62", "4711", "22:14", "890", "9,20", "6 000", "92 000", "2 mil", "21,7"):
            self.assertNotIn(fact, text)
        self.assertIsNone(re.search(r"\b2\d[,.]\d", text), "no exchange rate may be injected")

    def test_web_rule_asks_for_current_public_data_with_its_date_and_url_only_when_a_web_tool_exists(self):
        text = instructions()
        for rule in ("webový nástroj", "kurz ČNB", "výstrahy", "doprav", "datum", "URL", "termíny z firemních dat"):
            self.assertIn(rule, text)

    def test_web_rule_takes_the_rate_from_the_official_cnb_site_and_admits_when_it_cannot(self):
        rule = next(line for line in instructions().splitlines() if line.startswith("9."))
        self.assertIn("cnb.cz", rule)
        self.assertIn("neuváděj kurz jiného zdroje jako kurz ČNB", rule)

    def test_web_rule_takes_the_latest_published_cnb_fixing_with_its_validity_day(self):
        rule = next(line for line in instructions().splitlines() if line.startswith("9."))
        for guidance in ("poslední vyhlášený kurz", "14:30", "předchozího pracovního dne", "den, pro který platí"):
            self.assertIn(guidance, rule)

    def test_web_rule_retries_alerts_reports_only_returned_dated_status_and_real_failures(self):
        rule = next(line for line in instructions().splitlines() if line.startswith("9."))
        for guidance in ("zkus jiný dotaz", "otevři stránku zdroje přímo", "vrácený obsah skutečně uvádí",
                         "neoficiální", "stav není známý", "volání skutečně selhalo", "nástroj zdroj nevrátil"):
            self.assertIn(guidance, rule)
        self.assertNotRegex(rule, r"https?://|chmi|dopravniinfo|tudyne|\bI/\d|Zlín|Napajed",
                            "the alert guidance names no source, place or expected alert")

    def test_deadline_rule_claims_current_time_only_from_a_returned_source(self):
        rule = next(line for line in instructions().splitlines() if line.startswith("5."))
        for guidance in ("Aktuální čas", "skutečně vrátil nástroj", "absolutní datum a čas", "od doloženého okamžiku",
                         "nepřipisuj ho nástroji", "datum příběhu"):
            self.assertIn(guidance, rule)
        for story in ("Northwind", "Fabrikam", "14:00", "22:14", "48", "Web IQ", "listopad", "11."):
            self.assertNotIn(story, rule)
        self.assertIsNone(re.search(r"\b20\d\d\b", rule), "no date may be injected")

    def test_drafts_are_unsent_unstored_proposals_in_the_answer_and_work_iq_is_read_only(self):
        rules = instructions().splitlines()
        drafts = next(line for line in rules if line.startswith("8."))
        self.assertIn("přímo do odpovědi", drafts)
        self.assertIn("neodeslaný a neuložený návrh", drafts)
        workiq = next(line for line in rules if line.startswith("10."))
        for rule in ("Work IQ", "jen ke čtení", "neodesílej", "neukládej"):
            self.assertIn(rule, workiq)

    def test_work_iq_retrieval_rule_is_generic_and_bounded(self):
        rule = next(line for line in instructions().splitlines() if line.startswith("11."))
        for guidance in ("fetch", "$select", "$top", "get_schema jen", "jeden výrazný pojem", "/me/chats/{id}/messages",
                         "automatick", "časov", "dnešní", "neměň"):
            self.assertIn(guidance, rule)
        for story in ("Tailwind", "Litware", "Northwind", "Fabrikam", "Lukáš", "Klaus", "Martin", "Pavel", "K-200",
                      "6 000", "6000", "4711", "26.", "listopad", "prosin", "19:", "@"):
            self.assertNotIn(story, rule)
        self.assertIsNone(re.search(r"\b20\d\d-\d\d-\d\d\b", rule), "no date may be injected")

    def test_work_iq_mail_selection_keeps_provenance_fields_and_omits_recipients_by_default(self):
        rule = next(line for line in instructions().splitlines() if line.startswith("11."))
        for field in ("id", "from", "receivedDateTime", "subject", "bodyPreview"):
            self.assertIn(field, rule)
        self.assertIn("příjemce jen", rule)

    def test_retrieval_economy_rule_avoids_repeated_queries_without_blocking_needed_follow_ups(self):
        rule = next(line for line in instructions().splitlines() if line.startswith("12."))
        for guidance in ("stejný dotaz", "nevolej znovu", "bez zbytečného opakování", "Foundry IQ",
                         "jednou úplnou otázkou", "ledaže", "pravidlo 4", "chybějící údaj", "odesílatel"):
            self.assertIn(guidance, rule)
        for story in ("Tailwind", "Litware", "Northwind", "Fabrikam", "Lukáš", "Klaus", "Martin", "Pavel", "K-200",
                      "SM-NAK", "6 000", "4711", "listopad", "prosin", "@", "kind:"):
            self.assertNotIn(story, rule)

    def test_retrieval_economy_still_allows_needed_follow_ups(self):
        rule = next(line for line in instructions().splitlines() if line.startswith("12."))
        # A same-topic follow-up stays allowed when a result failed, lacks a reference (rule 4) or omits a needed
        # detail such as a clause, an exact time (rule 5), an amount or the message content.
        for allowed in ("selhalo", "pravidlo 4", "pravidlo 5", "článek", "přesný čas", "částk", "obsah"):
            self.assertIn(allowed, rule)
        self.assertNotIn("jen když předchozí výsledek neobsahuje potřebný dokument nebo odkaz", rule)

    def test_work_iq_leadership_communication_rule_is_scoped_to_work_iq_and_fact_free(self):
        rule = next(line for line in instructions().splitlines() if line.startswith("13."))
        # Only the Work IQ version (v4) acts on it, and only for a leadership recommendation.
        self.assertTrue(rule.startswith("13. Máš-li k dispozici nástroj Work IQ"))
        self.assertIn("doporučení pro poradu vedení", rule)
        # Contact order and priorities follow the stakeholders' own requests in returned messages, cited.
        for guidance in ("výslovných žádostí a priorit", "jako první", "odesílatel a čas"):
            self.assertIn(guidance, rule)
        # The three communication types, recipients derived from returned roles, never invented.
        for guidance in ("e-mail v Outlooku", "zprávu v Teams", "pozvánku na schůzku", "schvaluje", "zástup",
                         "z rolí", "nevymýšlej", "nelze doložit"):
            self.assertIn(guidance, rule)
        # Substantive, explicitly unsent and unstored proposals; nothing is created in the user's apps.
        for guidance in ("úplný text", "zástupný text", "neodeslaný a neuložený návrh", "neodesílej", "neukládej",
                         "nevytvářej"):
            self.assertIn(guidance, rule)
        for story in ("Tailwind", "Litware", "Northwind", "Fabrikam", "Lukáš", "Klaus", "Martin", "Pavel", "Jana",
                      "K-200", "CFO", "6 000", "4 000", "94", "4711", "2 mil", "listopad", "prosin", "14:00", "@"):
            self.assertNotIn(story, rule)

    def test_shared_rules_for_earlier_versions_are_unchanged_by_the_work_iq_communication_rule(self):
        rules = instructions().splitlines()
        self.assertEqual(next(line for line in rules if line.startswith("7.")),
                         "7. Navrhni konkrétní kroky a podklad pro poradu vedení, včetně toho, kdo co schvaluje a "
                         "koho kontaktovat jako prvního.")
        self.assertEqual(next(line for line in rules if line.startswith("8.")),
                         "8. Komunikaci (e-mail, zprávu v Teams, pozvánku na schůzku) pouze připravuj jako koncept: "
                         "celý text napiš přímo do odpovědi a výslovně ho označ jako neodeslaný a neuložený návrh. "
                         "Nikdy nic neodesílej, neukládej, nepřijímej ani nepotvrzuj bez výslovného potvrzení "
                         "uživatele.")

    def test_fallback_model_flows_into_every_definition(self):
        d = build_agent_definition("v0", load_settings({"MIQ_CHAT_MODEL": "gpt-5.4-mini"}))
        self.assertEqual(d["model"], "gpt-5.4-mini")


class ToolLadderTest(unittest.TestCase):
    def test_versions_are_karel_v0_to_v4(self):
        self.assertEqual([agent_name(v) for v in AGENT_VERSIONS],
                         ["karel-v0", "karel-v1", "karel-v2", "karel-v3", "karel-v4"])

    def test_each_version_adds_exactly_one_iq_tool(self):
        self.assertEqual(VERSION_TOOLS["v0"], ())
        self.assertEqual(VERSION_TOOLS["v1"], ("fabric",))
        self.assertEqual(VERSION_TOOLS["v2"], ("fabric", "foundry_iq"))
        self.assertEqual(VERSION_TOOLS["v3"], ("fabric", "foundry_iq", "web"))
        self.assertEqual(VERSION_TOOLS["v4"], ("fabric", "foundry_iq", "web", "work_iq"))

    def test_tool_versions_refuse_to_build_without_their_connections(self):
        with self.assertRaisesRegex(ConfigError, "fabric"):
            build_agent_definition("v1", load_settings({}))

    def test_unknown_version_is_refused(self):
        with self.assertRaises(ConfigError):
            build_agent_definition("v9", load_settings({}))


if __name__ == "__main__":
    unittest.main()
