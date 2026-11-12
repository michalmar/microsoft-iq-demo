import io
import json
import unittest
from datetime import date

from miq_demo.foundry import FoundryClient, FoundryError, PollError, PollTimeout, wait_for_response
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

    def test_get_response_asks_for_the_same_extra_fields_as_the_create(self):
        sent, t = recording_transport([(200, {"id": "resp_1", "status": "completed"})])
        FoundryClient(EP, lambda: "t", t).get_response("karel-v4", "resp_1",
                                                       include=["web_search_call.action.sources"])
        self.assertEqual(sent[0][:2], ("GET", f"{EP}/agents/karel-v4/endpoint/protocols/openai/responses/resp_1"
                                              "?api-version=v1&include%5B%5D=web_search_call.action.sources"))

    def test_every_poll_asks_for_the_requested_extra_fields(self):
        sent, t = recording_transport([(200, {"id": "resp_1", "status": "in_progress"}),
                                       (200, {"id": "resp_1", "status": "completed"})])
        fc = FakeClock()
        wait_for_response(FoundryClient(EP, lambda: "t", t), "karel-v4", {"id": "resp_1", "status": "queued"},
                          deadline_at=900, clock=fc.clock, sleep=fc.sleep, include=["web_search_call.action.sources"])
        self.assertEqual(len(sent), 2)
        self.assertTrue(all(url.endswith("&include%5B%5D=web_search_call.action.sources") for _, url, _ in sent))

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
        self.assertEqual(len(gets), 2)  # the sleep that reaches the deadline is not followed by a GET

    def test_a_get_that_returns_after_the_deadline_is_not_accepted(self):
        fc = FakeClock()

        class Client:
            def get_response(self, agent, rid, **kw):
                fc.now = 1019
                return {"id": rid, "status": "completed", "output": [ANSWER]}
        with self.assertRaises(PollTimeout) as e:
            wait_for_response(Client(), "a", {"id": "resp_7", "status": "queued"}, deadline_at=900,
                              clock=fc.clock, sleep=fc.sleep)
        self.assertIn("resp_7", str(e.exception))

    def test_each_get_is_bounded_by_the_remaining_budget(self):
        fc, timeouts = FakeClock(), []
        fc.now = 890

        class Client:
            def get_response(self, agent, rid, **kw):
                timeouts.append(kw.get("timeout"))
                return {"id": rid, "status": "completed"}
        wait_for_response(Client(), "a", {"id": "r", "status": "queued"}, deadline_at=900, interval=5,
                          clock=fc.clock, sleep=fc.sleep, request_timeout=120)
        self.assertEqual(timeouts, [5])

    def test_a_polled_response_must_carry_a_known_status_and_the_polled_id(self):
        for bad in ({"id": "r"}, {"id": "r", "status": "mystery"}, {"id": "other", "status": "completed"},
                    {"status": "completed"}, None, {"id": ["r"], "status": "completed"},
                    {"id": "r", "status": "completed", "error": {"code": "server_error", "message": "failed"}},
                    {"id": "r", "status": "in_progress", "error": {"code": "server_error"}}):
            class Client:
                def get_response(self, agent, rid, **kw):
                    return bad
            with self.subTest(bad=bad), self.assertRaises(PollError):
                wait_for_response(Client(), "a", {"id": "r", "status": "queued"}, deadline_at=900,
                                  clock=FakeClock().clock, sleep=lambda s: None)

    def test_a_failed_response_may_carry_its_error_and_a_null_error_is_fine(self):
        for ok in ({"id": "r", "status": "failed", "error": {"code": "server_error"}},
                   {"id": "r", "status": "completed", "error": None}):
            self.assertIs(wait_for_response(object(), "a", ok, deadline_at=9, clock=lambda: 0, sleep=None), ok)

    def test_a_non_string_or_empty_id_is_rejected_before_polling(self):
        for bad in ({"id": ["r1"], "status": "queued"}, {"id": 7, "status": "completed"},
                    {"id": "", "status": "completed"}):
            with self.subTest(bad=bad), self.assertRaises(PollError):
                wait_for_response(object(), "a", bad, deadline_at=9, clock=lambda: 0, sleep=None)

    def test_a_returned_response_without_known_status_is_rejected_before_polling(self):
        with self.assertRaises(PollError):
            wait_for_response(object(), "a", {"id": "r"}, deadline_at=9, clock=lambda: 0, sleep=None)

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

            def get_response(self, agent, rid, **kw):
                calls.append(("get", rid, kw.get("include")))
                return stored[rid].pop(0)
        fc = FakeClock()
        [res] = run_smoke(Client(), ["v4"], load_scenario(), timeline=timeline, oracle=ORACLE, background=True,
                          clock=fc.clock, sleep=fc.sleep)
        self.assertEqual(calls[0], ("create", {"background": True, "include": ["web_search_call.action.sources"],
                                               "timeout": 120}))
        self.assertEqual(calls[3], ("approve", "resp_1", {"mcpr_1": False},
                                    {"background": True, "include": ["web_search_call.action.sources"],
                                     "timeout": 120}))
        # Only the background GETs also request the search results (snippets); the POSTs above are unchanged.
        web = ["web_search_call.action.sources", "web_search_call.results"]
        self.assertEqual([c for c in calls if c[0] == "get"], [("get", "resp_1", web), ("get", "resp_1", web),
                                                               ("get", "resp_2", web)])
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

            def get_response(self, agent, rid, **kw):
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

            def get_response(self, agent, rid, **kw):
                return {"id": rid, "status": "failed", "error": {"code": "server_error"}, "output": []}
        fc = FakeClock()
        [res] = run_smoke(Client(), ["v4"], load_scenario(), timeline=[], oracle=ORACLE, background=True,
                          clock=fc.clock, sleep=fc.sleep)
        self.assertEqual(posts, ["karel-v4"])
        self.assertFalse(res.passed)
        self.assertEqual(res.response_ids, ["resp_f"])


class BackgroundDeadlineAndIdentityTest(unittest.TestCase):
    """Reviewer controls on 95b5e3c: the deadline is total, polls are correlated, ids survive failures."""

    def run_v4(self, client, fc, timeline=None):
        from tests.test_smoke import ORACLE
        [res] = run_smoke(client, ["v4"], load_scenario(), timeline=timeline, oracle=ORACLE, background=True,
                          clock=fc.clock, sleep=fc.sleep)
        return res

    def test_a_create_that_returns_after_the_deadline_fails_and_keeps_its_id(self):
        fc = FakeClock()

        class Client:
            def create_response(self, agent, question, **kw):
                fc.now = 901
                return {"id": "resp_late", "status": "completed", "output": [ANSWER]}
        res = self.run_v4(Client(), fc)
        self.assertFalse(res.passed)
        self.assertTrue(res.failures[0].startswith("responses-api: no response (PollTimeout"), res.failures)
        self.assertEqual((res.response_id, res.response_ids), ("resp_late", ["resp_late"]))

    def test_no_denial_continuation_is_posted_after_the_deadline(self):
        from tests.test_smoke import approval_request
        fc, posts = FakeClock(), []

        class Client:
            def create_response(self, agent, question, **kw):
                fc.now = 901
                return {"id": "resp_1", "status": "completed", "output": [approval_request("/me/messages")]}

            def respond_to_approvals(self, *a, **kw):
                posts.append(a)
                return {"id": "resp_2", "status": "completed", "output": [ANSWER]}
        res = self.run_v4(Client(), fc, [])
        self.assertEqual(posts, [])
        self.assertFalse(res.passed)
        self.assertEqual(res.response_ids, ["resp_1"])

    def test_each_request_is_bounded_by_the_remaining_budget(self):
        fc, seen = FakeClock(), []

        class Client:
            def create_response(self, agent, question, **kw):
                seen.append(("create", kw.get("timeout")))
                fc.now = 880
                return {"id": "r", "status": "queued"}

            def get_response(self, agent, rid, **kw):
                seen.append(("get", kw.get("timeout")))
                return {"id": rid, "status": "completed", "output": [ANSWER]}
        self.run_v4(Client(), fc)
        self.assertEqual(seen, [("create", 120), ("get", 15)])

    def test_uncorrelated_or_statusless_polls_fail_closed_with_the_ids_kept(self):
        for bad in ({"id": "unrelated", "status": "completed"}, {"id": "r1"}):
            fc = FakeClock()

            class Client:
                def create_response(self, agent, question, **kw):
                    return {"id": "r1", "status": "queued"}

                def get_response(self, agent, rid, **kw):
                    return dict(bad, output=[ANSWER])
            with self.subTest(bad=bad):
                res = self.run_v4(Client(), fc, [])
                self.assertFalse(res.passed)
                self.assertTrue(res.failures[0].startswith("responses-api: no response (PollError"), res.failures)
                self.assertEqual(res.response_ids, ["r1"])

    def test_malformed_created_responses_fail_as_structured_failures(self):
        from tests.test_smoke import V4_ANSWER, FABRIC_CALL, KB_CALL, WORKIQ_LIST, GRAPH_WORKIQ, CNB_URL, \
            CHMI_URL, web_call, response
        for label, edit, ids in (
                ("error envelope", {"error": {"code": "server_error", "message": "failed"}}, ["r1"]),
                ("list id", {"id": ["r1"]}, []),
                ("int id", {"id": 7}, [])):
            full = {**response(V4_ANSWER, FABRIC_CALL, KB_CALL, web_call(CNB_URL, CHMI_URL), WORKIQ_LIST,
                               *GRAPH_WORKIQ), "id": "r1", **edit}

            class Client:
                def create_response(self, agent, question, **kw):
                    return full
            with self.subTest(label):
                res = self.run_v4(Client(), FakeClock(), None)
                self.assertFalse(res.passed)
                self.assertTrue(res.failures[0].startswith("responses-api: no response (PollError"), res.failures)
                self.assertEqual(res.response_ids, ids)

    def test_malformed_ids_stay_out_of_ids_and_timeline_with_or_without_a_timeline(self):
        from tests.test_smoke import V4_ANSWER, FABRIC_CALL, KB_CALL, WORKIQ_LIST, GRAPH_WORKIQ, CNB_URL, \
            CHMI_URL, web_call, response, approval_request
        full = response(V4_ANSWER, FABRIC_CALL, KB_CALL, web_call(CNB_URL, CHMI_URL), WORKIQ_LIST, *GRAPH_WORKIQ)
        for bad in (["r1"], 7, ""):
            for where in ("create", "continuation"):
                for timeline in (None, []):
                    class Client:
                        def create_response(self, agent, question, **kw):
                            if where == "create":
                                return {**full, "id": bad}
                            return {"id": "r1", "status": "completed",
                                    "output": [approval_request("/me/messages")]}

                        def respond_to_approvals(self, *a, **kw):
                            return {**full, "id": bad}
                    with self.subTest(bad=bad, where=where, timeline=timeline):
                        res = self.run_v4(Client(), FakeClock(), timeline)
                        ids = [] if where == "create" else ["r1"]
                        self.assertFalse(res.passed)
                        self.assertTrue(res.failures[0].startswith("responses-api: no response (PollError"),
                                        res.failures)
                        self.assertEqual(res.response_ids, ids)
                        self.assertEqual(res.response_id, ids[0] if ids else None)
                        self.assertTrue(all(isinstance(st.get("response_id"), str) for st in res.timeline),
                                        res.timeline)

    def test_a_polled_or_continued_error_envelope_fails_with_ids_kept(self):
        from tests.test_smoke import approval_request
        err = {"code": "server_error", "message": "failed"}
        for where in ("get", "continuation"):
            class Client:
                def create_response(self, agent, question, **kw):
                    if where == "get":
                        return {"id": "r1", "status": "queued"}
                    return {"id": "r1", "status": "completed", "output": [approval_request("/me/messages")]}

                def respond_to_approvals(self, *a, **kw):
                    return {"id": "r2", "status": "completed", "error": err, "output": [ANSWER]}

                def get_response(self, agent, rid, **kw):
                    return {"id": rid, "status": "completed", "error": err, "output": [ANSWER]}
            with self.subTest(where):
                res = self.run_v4(Client(), FakeClock(), None)
                self.assertTrue(res.failures[0].startswith("responses-api: no response (PollError"), res.failures)
                self.assertEqual(res.response_ids, ["r1"] if where == "get" else ["r1", "r2"])

    def test_known_ids_survive_a_404_without_a_timeline(self):
        fc = FakeClock()

        class Client:
            def create_response(self, agent, question, **kw):
                return {"id": "r1", "status": "queued"}

            def get_response(self, agent, rid, **kw):
                raise FoundryError(404, {"error": "not found"}, "get response")
        res = self.run_v4(Client(), fc, None)
        self.assertTrue(res.failures[0].startswith("responses-api:"), res.failures)
        self.assertEqual((res.response_id, res.response_ids), ("r1", ["r1"]))

    def test_a_continuation_id_survives_a_failed_poll(self):
        from tests.test_smoke import approval_request
        fc = FakeClock()

        class Client:
            def create_response(self, agent, question, **kw):
                return {"id": "r1", "status": "completed", "output": [approval_request("/me/messages")]}

            def respond_to_approvals(self, *a, **kw):
                return {"id": "r2", "status": "queued"}

            def get_response(self, agent, rid, **kw):
                raise FoundryError(404, {"error": "not found"}, "get response")
        res = self.run_v4(Client(), fc, None)
        self.assertEqual(res.response_ids, ["r1", "r2"])

    def test_a_failed_first_response_with_approvals_is_not_hidden_by_its_continuation(self):
        from tests.test_smoke import approval_request
        fc = FakeClock()

        class Client:
            def create_response(self, agent, question, **kw):
                return {"id": "r1", "status": "incomplete", "output": [approval_request("/me/messages")]}

            def respond_to_approvals(self, *a, **kw):
                return {"id": "r2", "status": "completed", "output": [ANSWER]}
        res = self.run_v4(Client(), fc, [])
        self.assertTrue(any("r1" in f and "incomplete" in f for f in res.failures), res.failures)


class BackgroundCliTest(unittest.TestCase):
    def run_main(self, argv, env=None):
        from unittest import mock
        from miq_demo import smoke
        seen = {}

        def fake_run_smoke(client, versions, scenario, report, timeline, oracle, **kw):
            seen.update(kw, versions=versions, transport=client._transport, demo_date=scenario.demo_date)
            report(smoke.SmokeResult(versions[0], "", []))
            return []
        settings = mock.Mock(project_endpoint=EP, azure_config_dir=None)
        with mock.patch.object(smoke, "load_settings", return_value=settings), \
                mock.patch.object(smoke, "load_environment", return_value=env or {}), \
                mock.patch("sys.stdout", new_callable=io.StringIO) as out, \
                mock.patch.object(smoke, "current_account", return_value={"user": {"name": "jana"}}), \
                mock.patch.object(smoke, "verify_target"), mock.patch.object(smoke, "fetch_cnb_eur"), \
                mock.patch.object(smoke, "az_cli_token", return_value=lambda: "t"), \
                mock.patch.object(smoke, "urllib_transport", return_value=(200, {})) as plain, \
                mock.patch.object(smoke, "urllib_sse_transport", return_value=(200, {})) as sse, \
                mock.patch.object(smoke, "run_smoke", side_effect=fake_run_smoke):
            self.assertEqual(smoke.main(argv), 0)
            seen["transport"]("POST", "u", {}, b"{}")
            if seen.get("background"):
                seen["transport"]("GET", "u", {}, None, timeout=7)
            seen["out"] = out.getvalue()
            return seen, plain, sse

    def test_background_is_opt_in_and_uses_plain_requests(self):
        seen, plain, sse = self.run_main(["--versions", "v4", "--background"])
        self.assertIs(seen["background"], True)
        self.assertEqual(seen["versions"], ["v4"])
        self.assertTrue(plain.called)
        self.assertFalse(sse.called)
        self.assertEqual([c.kwargs["timeout"] for c in plain.call_args_list], [120, 7])

    def test_the_scenario_date_comes_from_the_flag_then_the_azd_env_then_the_scenario_default(self):
        seen, _, _ = self.run_main(["--versions", "v4", "--json", "--date", "2027-01-26"], {"DEMO_DATE": "2026-12-01"})
        self.assertEqual(seen["demo_date"], date(2027, 1, 26))
        self.assertEqual(json.loads(seen["out"])["demo_date"], "2027-01-26")
        seen, _, _ = self.run_main(["--versions", "v4"], {"DEMO_DATE": "2026-12-01"})
        self.assertEqual(seen["demo_date"], date(2026, 12, 1))
        self.assertIn("scenario date 2026-12-01", seen["out"])
        seen, _, _ = self.run_main(["--versions", "v4"])
        self.assertEqual(seen["demo_date"], date(2026, 11, 26))

    def test_streaming_stays_the_default(self):
        seen, plain, sse = self.run_main(["--versions", "v4"])
        self.assertFalse(seen.get("background", False))
        self.assertTrue(sse.called)
        self.assertFalse(plain.called)


if __name__ == "__main__":
    unittest.main()


def refused():
    import urllib.error
    return urllib.error.URLError(ConnectionRefusedError(61, "Connection refused"))


class TransientPollRetryTest(unittest.TestCase):
    """Only idempotent poll GETs are retried, only on connection failures, inside the original total deadline."""

    def test_one_refused_poll_is_retried_on_the_same_id_and_recorded(self):
        gets, errors = [], []

        class Client:
            def get_response(self, agent, rid, **kw):
                gets.append((rid, kw.get("include")))
                if len(gets) == 1:
                    raise refused()
                return {"id": rid, "status": "completed", "output": [ANSWER]}
        fc = FakeClock()
        final = wait_for_response(Client(), "karel-v4", {"id": "resp_1", "status": "in_progress"}, deadline_at=900,
                                  interval=5, clock=fc.clock, sleep=fc.sleep, include=["w"], poll_retries=3,
                                  on_poll_error=errors.append)
        self.assertEqual(final["status"], "completed")
        self.assertEqual(gets, [("resp_1", ["w"]), ("resp_1", ["w"])])
        self.assertEqual(len(errors), 1)
        self.assertEqual((errors[0]["response_id"], errors[0]["attempt"]), ("resp_1", 1))
        self.assertIn("Connection refused", errors[0]["error"])
        self.assertIn("URLError", errors[0]["error"])

    def test_retries_are_exhausted_and_the_original_error_is_raised(self):
        gets = []

        class Client:
            def get_response(self, agent, rid, **kw):
                gets.append(rid)
                raise refused()
        fc = FakeClock()
        errors = []
        with self.assertRaises(OSError) as e:
            wait_for_response(Client(), "a", {"id": "r", "status": "queued"}, deadline_at=900, interval=5,
                              clock=fc.clock, sleep=fc.sleep, poll_retries=2, on_poll_error=errors.append)
        self.assertIn("Connection refused", str(e.exception))
        self.assertEqual(len(gets), 3)
        self.assertEqual([x["attempt"] for x in errors], [1, 2, 3])
        self.assertTrue(errors[-1]["exhausted"])

    def test_retries_never_extend_the_original_deadline(self):
        gets = []

        class Client:
            def get_response(self, agent, rid, **kw):
                gets.append(fc.now)
                raise refused()
        fc = FakeClock()
        with self.assertRaises(PollTimeout):
            wait_for_response(Client(), "a", {"id": "r", "status": "queued"}, deadline_at=20, interval=5,
                              clock=fc.clock, sleep=fc.sleep, poll_retries=10)
        self.assertTrue(all(t < 20 for t in gets), gets)
        self.assertLessEqual(fc.now, 20)

    def test_http_errors_and_timeouts_are_not_retried(self):
        for err in (FoundryError(503, {}, "get"), TimeoutError("read timed out"), PollError("bad")):
            gets = []

            class Client:
                def get_response(self, agent, rid, **kw):
                    gets.append(rid)
                    raise err
            fc = FakeClock()
            with self.subTest(err=type(err).__name__), self.assertRaises(type(err)):
                wait_for_response(Client(), "a", {"id": "r", "status": "queued"}, deadline_at=900,
                                  clock=fc.clock, sleep=fc.sleep, poll_retries=3)
            self.assertEqual(len(gets), 1)

    def test_smoke_recovers_a_refused_poll_without_reposting_and_records_it(self):
        from tests.test_smoke import ORACLE
        posts, gets, timeline = [], [], []

        class Client:
            def create_response(self, agent, question, **kw):
                posts.append(agent)
                return {"id": "resp_1", "status": "queued"}

            def get_response(self, agent, rid, **kw):
                gets.append(rid)
                if len(gets) == 1:
                    raise refused()
                return {"id": rid, "status": "completed", "output": [ANSWER]}
        fc = FakeClock()
        [res] = run_smoke(Client(), ["v4"], load_scenario(), timeline=timeline, oracle=ORACLE, background=True,
                          clock=fc.clock, sleep=fc.sleep)
        self.assertEqual(posts, ["karel-v4"])
        self.assertEqual(gets, ["resp_1", "resp_1"])
        self.assertEqual(res.answer, "Hotovo.")
        self.assertFalse(any(f.startswith("responses-api") for f in res.failures), res.failures)
        self.assertEqual(len(res.poll_errors), 1)
        self.assertIn("Connection refused", res.poll_errors[0]["error"])
        self.assertIn("poll-error", [s.get("event") for s in res.timeline])

    def test_smoke_never_retries_a_refused_post(self):
        from tests.test_smoke import ORACLE
        posts = []

        class Client:
            def create_response(self, agent, question, **kw):
                posts.append(agent)
                raise refused()
        fc = FakeClock()
        [res] = run_smoke(Client(), ["v4"], load_scenario(), timeline=[], oracle=ORACLE, background=True,
                          clock=fc.clock, sleep=fc.sleep)
        self.assertEqual(posts, ["karel-v4"])
        self.assertTrue(res.failures[0].startswith("responses-api: no response (URLError"), res.failures)

    def test_smoke_exhausted_poll_retries_still_fail_the_version(self):
        from tests.test_smoke import ORACLE
        posts = []

        class Client:
            def create_response(self, agent, question, **kw):
                posts.append(agent)
                return {"id": "resp_1", "status": "queued"}

            def get_response(self, agent, rid, **kw):
                raise refused()
        fc = FakeClock()
        [res] = run_smoke(Client(), ["v4"], load_scenario(), timeline=[], oracle=ORACLE, background=True,
                          clock=fc.clock, sleep=fc.sleep)
        self.assertEqual(posts, ["karel-v4"])
        self.assertFalse(res.passed)
        self.assertTrue(res.failures[0].startswith("responses-api: no response (URLError"), res.failures)
        self.assertTrue(res.poll_errors and res.poll_errors[-1]["exhausted"])
        self.assertEqual(res.response_ids, ["resp_1"])


class DeadlineAndRetryBoundaryTest(unittest.TestCase):
    """Reviewer controls on 0d782be: the total deadline is exclusive (a response read or returned exactly at
    ``deadline_at`` is not accepted) and the retry budget counts every failed GET of one response id."""

    def test_a_poll_read_exactly_at_the_deadline_is_not_accepted(self):
        fc = FakeClock()

        class Client:
            def get_response(self, agent, rid, **kw):
                fc.now = 900
                return {"id": rid, "status": "completed", "output": [ANSWER]}
        with self.assertRaises(PollTimeout):
            wait_for_response(Client(), "a", {"id": "r", "status": "queued"}, deadline_at=900,
                              clock=fc.clock, sleep=fc.sleep)

    def test_a_create_returned_exactly_at_the_deadline_fails_the_version(self):
        from tests.test_smoke import ORACLE
        fc = FakeClock()

        class Client:
            def create_response(self, agent, question, **kw):
                fc.now = 900
                return {"id": "resp_edge", "status": "completed", "output": [ANSWER]}
        [res] = run_smoke(Client(), ["v4"], load_scenario(), timeline=[], oracle=ORACLE, background=True,
                          clock=fc.clock, sleep=fc.sleep)
        self.assertFalse(res.passed)
        self.assertTrue(res.failures[0].startswith("responses-api: no response (PollTimeout"), res.failures)
        self.assertEqual(res.response_ids, ["resp_edge"])

    def test_the_retry_budget_is_per_response_and_not_reset_by_a_successful_poll(self):
        replies = ["refused", {"id": "r", "status": "in_progress"}, "refused", "refused"]

        class Client:
            def get_response(self, agent, rid, **kw):
                r = replies.pop(0)
                if r == "refused":
                    raise refused()
                return r
        fc, errors = FakeClock(), []
        with self.assertRaises(OSError):
            wait_for_response(Client(), "a", {"id": "r", "status": "queued"}, deadline_at=900, interval=5,
                              clock=fc.clock, sleep=fc.sleep, poll_retries=2, on_poll_error=errors.append)
        self.assertEqual(replies, [])
        self.assertEqual([(x["attempt"], x["exhausted"]) for x in errors], [(1, False), (2, False), (3, True)])
