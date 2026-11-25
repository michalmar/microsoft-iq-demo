"""Pinned SDK connector session boundary: a POST gets one network attempt."""

from aiohttp import ClientTimeout
from microsoft_agents.hosting.core import RestChannelServiceClientFactory
from microsoft_agents.hosting.core.connector.teams import TeamsConnectorClient


class _SingleAttemptSession:
    def __init__(self, session):
        self._session = session

    def __getattr__(self, name):
        return getattr(self._session, name)

    def post(self, *args, **kwargs):
        # aiohttp 3.14.5 retries persistent connections only for idempotent methods,
        # not POST. Disable retry middleware and 307/308 POST replay explicitly.
        return self._session.post(
            *args, **{
                **kwargs, "middlewares": (), "allow_redirects": False,
                "timeout": ClientTimeout(total=15, connect=5),
            },
        )


def single_attempt_connector(connector: TeamsConnectorClient) -> TeamsConnectorClient:
    session = _SingleAttemptSession(connector.client)
    # These are public SDK injection/setter surfaces, not patched SDK internals.
    connector.client = session
    connector.conversations.client = session
    connector.attachments.client = session
    return connector


class SingleAttemptClientFactory(RestChannelServiceClientFactory):
    async def create_connector_client(self, *args, **kwargs):
        connector = await super().create_connector_client(*args, **kwargs)
        if not isinstance(connector, TeamsConnectorClient):
            await connector.close()
            raise RuntimeError("hlidac unsupported connector; send blocked")
        return single_attempt_connector(connector)
