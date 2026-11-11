import json
import unittest

from miq_demo.foundry import FoundryClient, FoundryError, PollTimeout, wait_for_response
from miq_demo.scenario import load_scenario
from miq_demo.smoke import run_smoke

EP = "https://x/api/projects/p"
ANSWER = {"type": "message", "content": [{"type": "output_text", "text": "Hotovo."}]}


class FakeClock:
    def __init__(self):
        self.now = 0.0
        self.slept = []

    def clock(self):
        return self.now

    def sleep(self, s):
        self.slept.append(s)
        self.now += s


def recording_transport(replies):
    sent = []

    def transport(method, url, headers, body):
        sent.append((method, url, json.loads(body) if body else None))
        return replies.pop(0)
    return sent, transport


class BackgroundClientTest(unittest.TestCase):
    def test_background_create_posts_to_the_same_agent_endpoint_without_streaming(self):
        sent, t = recording_transport([(200, {"id": "resp_1", "status": "queued"})])
        FoundryClient(EP, lambda: "t", t).create_response("karel-v4", "q", background=True)
        method, url, body = sent[0]
        self.assertEqual((method, url), ("POST", f"{EP}/agents/karel-v4/endpoint/protocols/openai/responses"
                                                 "?api-version=v1"))
        self.assertIs(body["background"], True)
        self.assertNotIn("stream", body)

    def test_background_denial_continuation_keeps_the_previous_response_and_denials(self):
        sent, t = recording_transport([(200, {"id": "resp_2", "status": "queued"})])
        FoundryClient(EP, lambda: "t", t).respond_to_approvals("karel-v4", "resp_1", {"mcpr_1": False},
                                                               background=True)
        body = sent[0][2]
        self.assertEqual((body["previous_response_id"], body["background"]), ("resp_1", True))
        self.assertEqual(body["input"], [{"type": "mcp_approval_response", "approval_request_id": "mcpr_1",
                                          "approve": False}])

    def test_get_response_reads_the_stored_response_on_the_agent_endpoint(self):
        sent, t = recording_transport([(200, {"id": "resp_1", "status": "completed"})])
        FoundryClient(EP, lambda: "t", t).get_response("karel-v4", "resp_1")
        self.assertEqual(sent[0][:2], ("GET", f"{EP}/agents/karel-v4/endpoint/protocols/openai/responses/resp_1"
                                              "?api-version=v1"))
        self.assertIsNone(sent[0][2])

    def test_a_missing_stored_response_fails_closed_without_retry(self):
        sent, t = recording_transport([(404, {"error": {"message": "Response with id 'resp_1' not found."}})])
        client = FoundryClient(EP, lambda: "t", t)
        fc = FakeClock()
        with self.assertRaises(FoundryError) as e:
            wait_for_response(client, "karel-v4", {"id": "resp_1", "status": "queued"}, deadline_at=900,
                              clock=fc.clock, sleep=fc.sleep)
        self.assertEqual(e.exception.status, 404)
        self.assertEqual(len(sent), 1)


class WaitForResponseTest(unittest.TestCase):
    def test_polls_until_terminal_and_reports_each_status_change(self):
        polled = [{"id": "r", "status": "in_progress"}, {"id": "r", "status": "in_progress"},
                  {"id": "r", "status": "completed", "output": [ANSWER]}]

        class Client:
            def get_response(self, agent, rid):
                return polled.pop(0)
        fc, seen = FakeClock(), []
        final = wait_for_response(Client(), "karel-v4", {"id": "r", "status": "queued"}, deadline_at=900,
                                  interval=5, clock=fc.clock, sleep=fc.sleep, on_status=lambda r: seen.append(r))
        self.assertEqual(final["status"], "completed")
        self.assertEqual([r["status"] for r in seen], ["in_progress", "in_progress", "completed"])
        self.assertEqual(fc.slept, [5, 5, 5])

    def test_an_already_terminal_response_is_not_polled(self):
        class Client:
            def get_response(self, agent, rid):
                raise AssertionError("no poll")
        for status in ("completed", "failed", "incomplete", "cancelled"):
            r = {"id": "r", "status": status}
            self.assertIs(wait_for_response(Client(), "a", r, deadline_at=1, clock=lambda: 0, sleep=None), r)

    def test_the_total_deadline_stops_polling_and_keeps_the_response_id(self):
        gets = []

        class Client:
            def get_response(self, agent, rid):
                gets.append(rid)
                return {"id": rid, "status": "in_progress"}
        fc = FakeClock()
        with self.assertRaises(PollTimeout) as e:
            wait_for_response(Client(), "a", {"id": "resp_9", "status": "queued"}, deadline_at=12, interval=5,
                              clock=fc.clock, sleep=fc.sleep)
        self.assertIsInstance(e.exception, OSError)
        self.assertIn("resp_9", str(e.exception))
        self.assertLessEqual(fc.now, 12)
        self.assertEqual(len(gets), 3)

    def test_a_pending_response_without_an_id_cannot_be_polled(self):
        with self.assertRaises(OSError):
            wait_for_response(object(), "a", {"status": "queued"}, deadline_at=9, clock=lambda: 0, sleep=None)


class BackgroundRunSmokeTest(unittest.TestCase):
    def test_v4_background_run_denies_do_action_and_merges_polled_results(self):
        from tests.test_smoke import ORACLE, WORKIQ_FETCH, WORKIQ_LIST, approval_request
        calls, timeline = [], []
        stored = {"resp_1": [{"id": "resp_1", "status": "in_progress"},
                             {"id": "resp_1", "status": "completed",
                              "output": [WORKIQ_LIST, WORKIQ_FETCH, approval_request("/me/sendMail", "mcpr_1")]}],
                  "resp_2": [{"id": "resp_2", "status": "completed", "output": [ANSWER]}]}

        class Client:
            def create_response(self, agent, question, **kw):
                calls.append(("create", kw))
                return {"id": "resp_1", "status": "queued"}

            def respond_to_approvals(self, agent, previous, decisions, **kw):
                calls.append(("approve", previous, decisions, kw))
                return {"id": "resp_2", "status": "queued"}

            def get_response(self, agent, rid):
                calls.append(("get", rid))
                return stored[rid].pop(0)
        fc = FakeClock()
        [res] = run_smoke(Client(), ["v4"], load_scenario(), timeline=timeline, oracle=ORACLE, background=True,
                          clock=fc.clock, sleep=fc.sleep)
        self.assertEqual(calls[0], ("create", {"background": True, "include": ["web_search_call.action.sources"]}))
        self.assertEqual(calls[3], ("approve", "resp_1", {"mcpr_1": False},
                                    {"background": True, "include": ["web_search_call.action.sources"]}))
        self.assertEqual([c for c in calls if c[0] == "get"], [("get", "resp_1"), ("get", "resp_1"),
                                                               ("get", "resp_2")])
        self.assertEqual(res.response_ids, ["resp_1", "resp_2"])
        self.assertEqual(res.answer, "Hotovo.")
        self.assertEqual([a["approve"] for a in res.approvals], [False])
        self.assertTrue(any(f.startswith("draft-safety") and "/me/sendMail" in f for f in res.failures))
        self.assertEqual([(s["response_id"], s["event"]) for s in res.timeline],
                         [("resp_1", "queued"), ("resp_1", "in_progress"), ("resp_1", "completed"),
                          ("resp_2", "queued"), ("resp_2", "completed")])

    def test_one_total_deadline_covers_the_whole_version_and_a_timeout_is_a_failure(self):
        from tests.test_smoke import ORACLE
        posts = []

        class Client:
            def create_response(self, agent, question, **kw):
                posts.append(agent)
                return {"id": "resp_slow", "status": "queued"}

            def get_response(self, agent, rid):
                return {"id": rid, "status": "in_progress"}
        fc = FakeClock()
        [res] = run_smoke(Client(), ["v4"], load_scenario(), timeline=[], oracle=ORACLE, background=True,
                          clock=fc.clock, sleep=fc.sleep)
        self.assertEqual(posts, ["karel-v4"])
        self.assertLessEqual(fc.now, 900)
        self.assertEqual(res.response_ids, ["resp_slow"])
        self.assertTrue(res.failures[0].startswith("responses-api: no response (PollTimeout"), res.failures)
        self.assertFalse(res.passed)

    def test_a_failed_background_response_is_evaluated_not_retried(self):
        from tests.test_smoke import ORACLE
        posts = []

        class Client:
            def create_response(self, agent, question, **kw):
                posts.append(agent)
                return {"id": "resp_f", "status": "queued"}

            def get_response(self, agent, rid):
                return {"id": rid, "status": "failed", "error": {"code": "server_error"}, "output": []}
        fc = FakeClock()
        [res] = run_smoke(Client(), ["v4"], load_scenario(), timeline=[], oracle=ORACLE, background=True,
                          clock=fc.clock, sleep=fc.sleep)
        self.assertEqual(posts, ["karel-v4"])
        self.assertFalse(res.passed)
        self.assertEqual(res.response_ids, ["resp_f"])


class BackgroundCliTest(unittest.TestCase):
    def run_main(self, argv):
        from unittest import mock
        from miq_demo import smoke
        seen = {}

        def fake_run_smoke(client, versions, scenario, report, timeline, oracle, **kw):
            seen.update(kw, versions=versions, transport=client._transport)
            return []
        settings = mock.Mock(project_endpoint=EP, azure_config_dir=None)
        with mock.patch.object(smoke, "load_settings", return_value=settings), \
                mock.patch.object(smoke, "load_environment"), \
                mock.patch.object(smoke, "current_account", return_value={"user": {"name": "jana"}}), \
                mock.patch.object(smoke, "verify_target"), mock.patch.object(smoke, "fetch_cnb_eur"), \
                mock.patch.object(smoke, "az_cli_token", return_value=lambda: "t"), \
                mock.patch.object(smoke, "urllib_transport", return_value=(200, {})) as plain, \
                mock.patch.object(smoke, "urllib_sse_transport", return_value=(200, {})) as sse, \
                mock.patch.object(smoke, "run_smoke", side_effect=fake_run_smoke):
            self.assertEqual(smoke.main(argv), 0)
            seen["transport"]("POST", "u", {}, b"{}")
            return seen, plain, sse

    def test_background_is_opt_in_and_uses_plain_requests(self):
        seen, plain, sse = self.run_main(["--versions", "v4", "--background"])
        self.assertIs(seen["background"], True)
        self.assertEqual(seen["versions"], ["v4"])
        self.assertTrue(plain.called)
        self.assertFalse(sse.called)

    def test_streaming_stays_the_default(self):
        seen, plain, sse = self.run_main(["--versions", "v4"])
        self.assertFalse(seen.get("background", False))
        self.assertTrue(sse.called)
        self.assertFalse(plain.called)


if __name__ == "__main__":
    unittest.main()
