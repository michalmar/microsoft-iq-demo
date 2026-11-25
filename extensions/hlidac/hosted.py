"""Message-only native Activity adapter, called exclusively by the Foundry SDK."""

import asyncio
import re
from dataclasses import dataclass
from urllib.parse import urlparse
from uuid import UUID

from microsoft_agents.activity import Activity

from .handler import handle_activity


@dataclass(frozen=True)
class Settings:
    allowed_chat_id: str
    tenant_id: str
    incident_instance: str
    table_endpoint: str
    table_name: str
    enabled: bool = False

    @classmethod
    def from_env(cls, env):
        names = ("ALLOWED_CHAT_ID", "TENANT_ID", "INCIDENT_INSTANCE", "TABLE_ENDPOINT", "TABLE_NAME")
        try:
            values = [env["HLIDAC_" + name] for name in names]
            if any(not isinstance(value, str) or not value.strip() or value != value.strip() for value in values):
                raise ValueError()
            chat, tenant, instance, endpoint, table = values
            parsed = urlparse(endpoint)
            if (
                not chat.startswith("19:") or not chat.endswith("@thread.v2")
                or any(ord(char) < 33 for char in chat)
                or str(UUID(tenant)) != tenant or UUID(tenant).int == 0
                or len(instance) > 128
                or parsed.scheme != "https" or not parsed.hostname
                or not re.fullmatch(r"[a-z0-9]{3,24}\.table\.core\.windows\.net", parsed.netloc)
                or parsed.path not in ("", "/") or parsed.query or parsed.fragment
                or not re.fullmatch(r"[A-Za-z][A-Za-z0-9]{2,62}", table)
                or env.get("HLIDAC_ENABLED", "false") not in ("true", "false")
            ):
                raise ValueError()
            return cls(*values, enabled=env.get("HLIDAC_ENABLED") == "true")
        except (KeyError, ValueError, TypeError):
            raise RuntimeError("hlidac invalid configuration") from None


class _ContextTransport:
    def __init__(self, context, loop, chat_id):
        self._context = context
        self._loop = loop
        self._chat_id = chat_id

    def send(self, chat_id, text):
        if chat_id != self._chat_id:
            raise RuntimeError("hlidac transport scope mismatch")
        # The synchronous #22/#23 handler runs in a worker; SDK IO stays on its loop.
        asyncio.run_coroutine_threadsafe(
            self._context.send_activity(text), self._loop,
        ).result()


class ActivityHandler:
    def __init__(self, settings: Settings, store):
        self._settings = settings
        self._store = store

    async def on_message(self, context):
        if not self._settings.enabled:
            return
        activity = context.activity
        if not isinstance(activity, Activity):
            return
        actor = activity.from_property
        conversation = activity.conversation
        data = activity.channel_data
        if (
            activity.type != "message" or not isinstance(activity.channel_id, str)
            or activity.channel_id != "msteams"
            or activity.delivery_mode not in (None, "normal")
            or actor is None or conversation is None
            or not isinstance(data, dict) or not isinstance(data.get("tenant"), dict)
            or data["tenant"].get("id") != self._settings.tenant_id
            or conversation.tenant_id not in (None, self._settings.tenant_id)
        ):
            return
        # These are Teams-authenticated channel fields, not a role asserted in text.
        # Fail closed for absent/ambiguous actors; never fetch a user or chat history.
        if (
            not isinstance(actor.id, str) or not actor.id.startswith("29:")
            or not actor.id[3:].strip() or actor.id != actor.id.strip()
            or any(char.isspace() or ord(char) < 33 for char in actor.id)
            or actor.role not in (None, "user")
            or actor.agentic_user_id or actor.agentic_app_id
        ):
            return
        try:
            if not isinstance(actor.aad_object_id, str) or UUID(actor.aad_object_id).int == 0:
                return
        except ValueError:
            return
        normalized = {
            "type": activity.type, "channelId": activity.channel_id,
            "conversation": {
                "id": conversation.id,
                "conversationType": conversation.conversation_type,
            },
            "from": {"id": actor.id, "role": "user"},
            "text": activity.text,
        }
        await asyncio.to_thread(
            handle_activity, normalized, allowed_chat_id=self._settings.allowed_chat_id,
            transport=_ContextTransport(
                context, asyncio.get_running_loop(), self._settings.allowed_chat_id,
            ),
            store=self._store, incident_instance=self._settings.incident_instance,
            sender_is_human=True,
        )
