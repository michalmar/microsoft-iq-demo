import json
import unittest
from datetime import date, datetime, timedelta, timezone

from miq_demo.foundry import FoundryClient
from miq_demo.scenario import load_scenario
from miq_demo.smoke import run_context, run_smoke
from tests import test_foundry_background as bg
from tests.test_foundry_background import ANSWER, EP, FakeClock, recording_transport

RUN = datetime(2026, 11, 12, 10, 13, 38, tzinfo=timezone.utc)


class RunContextFormatTest(unittest.TestCase):
    def test_states_the_real_utc_send_time_its_company_zone_time_and_the_scenario_date_with_separate_labels(self):
        text = run_context(load_scenario(), RUN)
        self.assertIn("2026-11-12T10:13:38Z", text)
        self.assertIn("Europe/Prague 2026-11-12 11:13:38 (UTC+01:00)", text)
        self.assertIn("Datum firemního scénáře", text)
        self.assertIn("2026-11-26", text)
        self.assertIn("nejde o výstup žádného nástroje", text)
        self.assertIn("ne skutečné dnešní datum", text)

    def test_uses_the_zone_offset_valid_on_the_run_day(self):
        self.assertIn("Europe/Prague 2026-07-01 12:00:00 (UTC+02:00)",
                      run_context(load_scenario(), datetime(2026, 7, 1, 10, 0, tzinfo=timezone.utc)))

    def test_a_non_utc_aware_time_is_normalised_to_utc(self):
        cet = timezone(timedelta(hours=1))
        self.assertIn("2026-11-12T10:13:38Z", run_context(load_scenario(), RUN.astimezone(cet)))

    def test_a_naive_time_is_refused(self):
        with self.assertRaises(ValueError):
            run_context(load_scenario(), datetime(2026, 11, 12, 10, 13, 38))

    def test_the_scenario_date_follows_demo_date(self):
        self.assertIn("2027-01-26", run_context(load_scenario(date(2027, 1, 26)), RUN))

    def test_carries_no_story_facts(self):
        scenario = load_scenario()
        text = run_context(scenario, RUN)
        data = scenario.data
        facts = [data["meta"]["question"], data["meta"]["meeting_time"], data["company"]["name"],
                 data["company"]["city"], data["product"]["component"]]
        facts += [p["name"] for p in data["people"]]
        facts += [str(v) for v in data["product"].values() if isinstance(v, int) and v > 31]
        for fact in facts:
            self.assertNotIn(str(fact), text)


class RunContextRequestTest(unittest.TestCase):
    def test_context_is_a_separate_input_message_before_the_unchanged_question(self):
        sent, t = recording_transport([(200, {"id": "resp_1", "status": "queued"})])
        FoundryClient(EP, lambda: "t", t).create_response("karel-v4", "otázka", background=True, context="kontext")
        self.assertEqual(sent[0][2]["input"], [{"role": "user", "content": "kontext"},
                                               {"role": "user", "content": "otázka"}])

    def test_without_context_the_request_is_unchanged(self):
        sent, t = recording_transport([(200, {"id": "resp_1", "status": "queued"})])
        FoundryClient(EP, lambda: "t", t).create_response("karel-v4", "otázka", background=True)
        self.assertEqual(sent[0][2]["input"], [{"role": "user", "content": "otázka"}])


class RunSmokeContextTest(unittest.TestCase):
    def run_v4(self, now=None):
        from tests.test_smoke import ORACLE, WORKIQ_FETCH, WORKIQ_LIST, approval_request
        calls, reads = [], []
        stored = {"resp_1": [{"id": "resp_1", "status": "completed",
                              "output": [WORKIQ_LIST, WORKIQ_FETCH, approval_request("/me/sendMail", "mcpr_1")]}],
                  "resp_2": [{"id": "resp_2", "status": "completed", "output": [ANSWER]}]}

        class Client:
            def create_response(self, agent, question, **kw):
                calls.append(("create", question, kw))
                return {"id": "resp_1", "status": "queued"}

            def respond_to_approvals(self, agent, previous, decisions, **kw):
                calls.append(("approve", previous, kw))
                return {"id": "resp_2", "status": "queued"}

            def get_response(self, agent, rid, **kw):
                return stored[rid].pop(0)

        def clock_now():
            reads.append(len(calls))
            return RUN
        fc = FakeClock()
        kw = {} if now is None else {"now": clock_now}
        [res] = run_smoke(Client(), ["v4"], load_scenario(), oracle=ORACLE, background=True,
                          clock=fc.clock, sleep=fc.sleep, **kw)
        return calls, reads, res

    def test_the_first_post_carries_context_read_at_send_time_and_continuations_do_not(self):
        calls, reads, res = self.run_v4(now=True)
        scenario = load_scenario()
        self.assertEqual(calls[0][1], scenario.data["meta"]["question"])
        self.assertEqual(calls[0][2]["context"], run_context(scenario, RUN))
        self.assertEqual(reads, [0])
        self.assertNotIn("context", calls[1][2])
        self.assertEqual(res.run_context, run_context(scenario, RUN))

    def test_without_a_clock_no_context_is_sent_or_recorded(self):
        calls, reads, res = self.run_v4()
        self.assertNotIn("context", calls[0][2])
        self.assertIsNone(res.run_context)


class RunContextCliTest(unittest.TestCase):
    run_main = bg.BackgroundCliTest.run_main

    def test_run_context_is_opt_in_and_recorded_in_json(self):
        seen, _, _ = self.run_main(["--versions", "v4", "--background", "--json"])
        self.assertNotIn("now", seen)
        self.assertIsNone(json.loads(seen["out"])["run_context"])
        seen, _, _ = self.run_main(["--versions", "v4", "--background", "--json", "--run-context"])
        self.assertEqual(seen["now"]().tzinfo, timezone.utc)


if __name__ == "__main__":
    unittest.main()
