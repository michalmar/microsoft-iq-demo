"""Real pinned SDK connector against a loopback HTTP service, never Teams."""

import unittest
from contextlib import asynccontextmanager

try:
    from aiohttp import ClientSession, web
    from microsoft_agents.hosting.core import HttpAdapterBase, TurnContext
    from microsoft_agents.hosting.core.connector import ConnectorClientBase
    from microsoft_agents.hosting.core.connector.teams import TeamsConnectorClient
except ModuleNotFoundError as error:
    raise unittest.SkipTest("Install extensions/hlidac/requirements.txt in an isolated venv") from error

from extensions.hlidac.hosted import ActivityHandler
from extensions.hlidac.state import IncidentKey
from extensions.hlidac.table_state import TableIncidentStore
from extensions.hlidac.transport import SingleAttemptClientFactory
from extensions.hlidac.transport import single_attempt_connector
from tests import test_hlidac_hosted as h
from tests.test_hlidac_hosted import TableService, sdk_activity
from tests.test_hlidac import CHAT


class AcceptThenTimeoutHTTP:
    """Fake HTTP service accepts the POST, then loses acknowledgement; retry-capable."""

    def __init__(self):
        self.headers = {}
        self.attempts = 0

    @asynccontextmanager
    async def post(self, url, **kwargs):
        for _ in range(1 if kwargs.get("middlewares") == () else 2):
            self.attempts += 1
        raise TimeoutError("fake-token; untrusted message dump")
        yield  # pragma: no cover


class ConnectorBoundaryTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.posts = 0
        self.mode = "unavailable"

        async def service(request):
            self.posts += 1
            if self.mode == "redirect":
                return web.Response(status=307, headers={"Location": "/redirected"})
            return web.Response(status=503, text="synthetic untrusted error")

        app = web.Application()
        app.router.add_post("/{path:.*}", service)
        self.runner = web.AppRunner(app, access_log=None)
        await self.runner.setup()
        site = web.TCPSite(self.runner, "127.0.0.1", 0)
        await site.start()
        self.endpoint = f"http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}/"
        self.addAsyncCleanup(self.runner.cleanup)

    def connector(self):
        async def retry(request, handler):
            for attempt in range(2):
                try:
                    response = await handler(request)
                    if response.status != 503 or attempt == 1:
                        return response
                    response.release()
                except TimeoutError:
                    if attempt == 1:
                        raise

        session = ClientSession(base_url=self.endpoint, middlewares=(retry,))
        self.addAsyncCleanup(session.close)
        return TeamsConnectorClient(endpoint=self.endpoint, token="", session=session)

    async def test_sdk_connector_disables_retry_middlewares_and_post_redirect_resends(self):
        # Control: this actual SDK connector/HTTP session would otherwise retry a POST.
        with self.assertRaises(Exception):
            await self.connector().conversations.send_to_conversation("synthetic", sdk_activity())
        self.assertEqual(self.posts, 2)

        for mode in ("unavailable", "redirect"):
            self.mode, self.posts = mode, 0
            with self.subTest(mode=mode), self.assertRaises(Exception):
                await single_attempt_connector(self.connector()).conversations.send_to_conversation(
                    "synthetic", sdk_activity(),
                )
            self.assertEqual(self.posts, 1)

    async def test_accept_then_timeout_retains_unknown_across_restarted_handlers_without_resend(self):
        service, http = TableService(), AcceptThenTimeoutHTTP()
        connector = TeamsConnectorClient(endpoint="https://synthetic.invalid", token="", session=http)
        # Control proves that the fake transport would blindly resend by default.
        with self.assertRaises(TimeoutError):
            await connector.conversations.send_to_conversation("synthetic", sdk_activity())
        self.assertEqual(http.attempts, 2)
        http.attempts = 0
        single_attempt_connector(connector)
        settings = h.ActivityBoundaryTest().settings()

        def context():
            adapter = HttpAdapterBase(channel_service_client_factory=SingleAttemptClientFactory(object()))
            context = TurnContext(adapter, sdk_activity())
            context.services.set(ConnectorClientBase, connector)
            return context

        with self.assertRaisesRegex(RuntimeError, "^hlidac send outcome unknown; automatic retry disabled$"):
            await ActivityHandler(settings, TableIncidentStore(service.client())).on_message(context())
        # New SDK turn, handler and client/store instance, same remote claim.
        await ActivityHandler(settings, TableIncidentStore(service.client())).on_message(context())
        self.assertEqual(http.attempts, 1)
        self.assertEqual(
            TableIncidentStore(service.client()).get(IncidentKey(CHAT, "UD-001", "hosted-pilot-a")).status,
            "unknown",
        )


if __name__ == "__main__":
    unittest.main()
