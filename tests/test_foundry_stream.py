import json
import unittest

from miq_demo.foundry import FoundryClient, FoundryError, StreamError, read_sse_response
from miq_demo.smoke import timeline_hook

FINAL = {"id": "resp_1", "status": "completed", "output": [{"type": "message"}]}


def sse(*events):
    lines = []
    for kind, data in events:
        lines += [f"event: {kind}\n", f"data: {json.dumps(data)}\n", "\n"]
    return [line.encode() for line in lines]


def clock(*times):
    it = iter(times)
    return lambda: next(it)


class ReadSseResponseTest(unittest.TestCase):
    def test_returns_the_completed_response_and_reports_each_event(self):
        seen = []
        stream = sse(("response.created", {"response": {"id": "resp_1"}}),
                     ("response.output_item.added", {"item": {"type": "mcp_call", "server_label": "fabric"}}),
                     ("response.output_item.done", {"item": {"type": "mcp_call", "server_label": "fabric"}}),
                     ("response.completed", {"response": FINAL}))
        self.assertEqual(read_sse_response(stream, lambda t, e, d: seen.append(e)), FINAL)
        self.assertEqual(seen[0], "response.created")
        self.assertEqual(seen[-1], "response.completed")

    def test_a_stream_that_ends_early_is_a_failure_not_an_answer(self):
        with self.assertRaises(StreamError):
            read_sse_response(sse(("response.created", {"response": {"id": "r"}})))

    def test_the_total_deadline_is_enforced(self):
        stream = sse(("response.created", {"response": {"id": "r"}}), ("response.completed", {"response": FINAL}))
        with self.assertRaises(StreamError):
            read_sse_response(stream, clock=clock(0, 1, 2, 3, 950, 951, 952, 953), deadline=900)

    def test_an_error_event_raises(self):
        with self.assertRaises(FoundryError):
            read_sse_response(sse(("error", {"message": "boom"})))

    def test_create_response_requests_streaming(self):
        sent = {}

        def transport(method, url, headers, body):
            sent.update(json.loads(body))
            return 200, FINAL
        FoundryClient("https://x/api/projects/p", lambda: "t", transport).create_response("karel-v2", "q", stream=True)
        self.assertTrue(sent["stream"])
        self.assertNotIn("include", sent)

    def test_create_response_can_request_returned_tool_fields(self):
        sent = {}

        def transport(method, url, headers, body):
            sent.update(json.loads(body))
            return 200, FINAL
        FoundryClient("https://x/api/projects/p", lambda: "t", transport).create_response(
            "karel-v3", "q", stream=True, include=["web_search_call.action.sources"])
        self.assertEqual(sent["include"], ["web_search_call.action.sources"])

    def test_approval_responses_continue_the_previous_response_on_the_agent_endpoint(self):
        sent = []

        def transport(method, url, headers, body):
            sent.append((method, url, json.loads(body)))
            return 200, FINAL
        FoundryClient("https://x/api/projects/p", lambda: "t", transport).respond_to_approvals(
            "karel-v4", "resp_0", {"mcpr_1": False}, stream=True, include=["web_search_call.action.sources"])
        method, url, body = sent[0]
        self.assertEqual(method, "POST")
        self.assertIn("/agents/karel-v4/endpoint/protocols/openai/responses", url)
        self.assertEqual(body, {"previous_response_id": "resp_0", "stream": True,
                                "include": ["web_search_call.action.sources"],
                                "input": [{"type": "mcp_approval_response", "approval_request_id": "mcpr_1",
                                           "approve": False}]})


class TimelineHookTest(unittest.TestCase):
    def test_records_tool_start_end_error_and_the_response_id(self):
        steps = []
        hook = timeline_hook(steps)
        hook(0.4, "response.created", {"response": {"id": "resp_9"}})
        hook(3.0, "response.output_item.added", {"item": {"type": "mcp_call", "server_label": "fabric"}})
        hook(146.0, "response.output_item.done", {"item": {"type": "mcp_call", "server_label": "fabric",
                                                            "error": "boom"}})
        hook(265.0, "response.completed", {"response": FINAL})
        self.assertEqual(steps[0]["response_id"], "resp_9")
        self.assertEqual(steps[1], {"item": "fabric", "type": "mcp_call", "start": 3.0, "end": 146.0, "error": "boom"})
        self.assertEqual(steps[2], {"event": "completed", "at": 265.0})


if __name__ == "__main__":
    unittest.main()
