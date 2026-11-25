"""Teams Activity boundary for the independent delivery watcher."""

import json
from typing import Protocol

from .state import IncidentKey, IncidentStore


class ChatTransport(Protocol):
    """One send attempt only; adapters must disable SDK/connector automatic retries."""

    def send(self, chat_id: str, text: str) -> None: ...


class AlertDeliveryUnknown(RuntimeError):
    """The durable claim forbids a resend even when transport acknowledgement is lost."""


def _unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate signal field")
        result[key] = value
    return result


def handle_activity(
    activity: object, *, allowed_chat_id: str | None,
    transport: ChatTransport, store: IncidentStore, incident_instance: str,
    sender_is_human: bool = False,
) -> None:
    """Handle a decoded Activity; human status must come from a trusted adapter, not its body."""
    if not isinstance(allowed_chat_id, str) or not allowed_chat_id.strip():
        return
    if not isinstance(activity, dict):
        return
    if activity.get("type") != "message" or activity.get("channelId") != "msteams":
        return
    conversation = activity.get("conversation")
    if not isinstance(conversation, dict):
        return
    if (
        conversation.get("id") != allowed_chat_id
        or conversation.get("conversationType") != "groupChat"
    ):
        return
    sender = activity.get("from")
    if sender_is_human is not True or not isinstance(sender, dict):
        return
    sender_id = sender.get("id")
    if (
        sender.get("role") != "user"
        or not isinstance(sender_id, str)
        or not sender_id.strip()
    ):
        return
    raw_text = activity.get("text")
    if not isinstance(raw_text, str) or len(raw_text) > 1024:
        return
    try:
        signal = json.loads(raw_text, object_pairs_hook=_unique_fields)
    except (ValueError, RecursionError):
        return
    if not isinstance(signal, dict) or type(signal.get("delay_days")) is not int:
        return
    if signal != {
        "incident_id": "UD-001",
        "supplier": "Northwind",
        "part": "K-200",
        "delay_days": 21,
    }:
        return
    if not isinstance(incident_instance, str) or not incident_instance.strip():
        return
    key = IncidentKey(conversation["id"], signal["incident_id"], incident_instance)
    if not store.claim(key):
        return
    text = (
        f"{signal['supplier']} posouvá dodávky {signal['part']} o {signal['delay_days']} dní. "
        "Jano, pro vyhodnocení dopadu a podklady na poradu otevři "
        "existujícího Karla v4."
    )
    try:
        transport.send(conversation["id"], text)
    except Exception:
        try:
            store.record_outcome(key, "unknown")
        except Exception:
            raise AlertDeliveryUnknown(
                "hlidac send outcome unknown; state update failed; "
                "automatic retry disabled"
            ) from None
        raise AlertDeliveryUnknown(
            "hlidac send outcome unknown; automatic retry disabled"
        ) from None
    try:
        store.record_outcome(key, "sent")
    except Exception:
        raise RuntimeError(
            "hlidac send returned; state update failed; automatic retry disabled"
        ) from None
