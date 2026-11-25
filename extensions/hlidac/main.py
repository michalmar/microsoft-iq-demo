"""Foundry-only entry point; no custom HTTP/authentication implementation."""

import logging
import os
import sys
from uuid import UUID

from azure.ai.agentserver.activity import ActivityAgentServerHost, get_hosted_agent_env
from azure.data.tables import TableClient
from azure.identity import ManagedIdentityCredential
from microsoft_agents.activity import load_configuration_from_env
from microsoft_agents.authentication.msal import MsalConnectionManager
from microsoft_agents.hosting.core import HttpAdapterBase, Storage

from .handler import AlertDeliveryUnknown
from .hosted import ActivityHandler, Settings
from .table_state import TableIncidentStore
from .transport import SingleAttemptClientFactory


class NoConversationStorage(Storage):
    """Drop all SDK conversation/auth state; only the separate claim table persists."""

    async def read(self, keys, *, target_cls, **kwargs):
        return {}

    async def write(self, changes):
        return None

    async def delete(self, keys):
        return None


def build_host(settings: Settings, *, table_client=None) -> ActivityAgentServerHost:
    # SDK validation/connector error logs can contain full Activities or response bodies.
    # This dedicated process emits only the fixed operational codes below, never SDK logs.
    logging.disable(logging.CRITICAL)
    if (
        not os.environ.get("FOUNDRY_HOSTING_ENVIRONMENT")
        or os.environ.get("FOUNDRY_AGENT_TENANT_ID") != settings.tenant_id
        or not os.environ.get("IDENTITY_ENDPOINT") or not os.environ.get("IDENTITY_HEADER")
    ):
        raise RuntimeError("hlidac Foundry authenticated hosting required")
    try:
        if UUID(os.environ["FOUNDRY_AGENT_BLUEPRINT_CLIENT_ID"]).int == 0:
            raise ValueError()
    except (KeyError, ValueError):
        raise RuntimeError("hlidac Foundry authenticated hosting required") from None

    config = get_hosted_agent_env(digital_worker=True)
    manager = MsalConnectionManager(**load_configuration_from_env(config))
    adapter = HttpAdapterBase(channel_service_client_factory=SingleAttemptClientFactory(manager))

    async def on_turn_error(context, error):
        code = "delivery_unknown" if isinstance(error, AlertDeliveryUnknown) else "operation_failed"
        message = f"hlidac {code}; automatic retry disabled"
        print(message, file=sys.stderr)
        raise RuntimeError(message) from None

    # The SDK default prints a traceback and sends an error message plus trace.
    adapter.on_turn_error = on_turn_error
    host = ActivityAgentServerHost(
        digital_worker=True, storage=NoConversationStorage(),
        connection_config=config, connection_manager=manager, adapter=adapter,
        configure_observability=None, access_log=None, log_level="CRITICAL",
    )
    # SDK defaults include automatic typing and mention removal. Neither belongs here.
    host.agent_app.options.start_typing_timer = False
    host.agent_app.options.remove_recipient_mention = False
    host.agent_app.options.long_running_messages = False
    if table_client is None:
        table_client = TableClient(
            settings.table_endpoint, settings.table_name,
            credential=ManagedIdentityCredential(),
            retry_total=0, retry_connect=0, retry_read=0, retry_status=0,
            connection_timeout=5, read_timeout=10,
            logging_enable=False,
        )
    handler = ActivityHandler(settings, TableIncidentStore(table_client))

    @host.agent_app.activity("message")
    async def on_message(context, state):
        await handler.on_message(context)

    return host


def main():
    try:
        build_host(Settings.from_env(os.environ)).run(port=8088)
    except Exception:
        print("hlidac startup_or_host_failed; check approved configuration", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
