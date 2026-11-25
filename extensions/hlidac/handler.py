"""Teams Activity boundary for the independent delivery watcher."""

import json
from typing import Protocol


class ChatTransport(Protocol):
    def send(self, chat_id: str, text: str) -> None: ...


def _unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate signal field")
        result[key] = value
    return result


def handle_activity(
    activity: object, *, allowed_chat_id: str | None,
    transport: ChatTransport, sender_is_human: bool = False,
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
    text = (
        f"{signal['supplier']} posouvá dodávky {signal['part']} o {signal['delay_days']} dní. "
        "Jano, pro vyhodnocení dopadu a podklady na poradu otevři "
        "existujícího Karla v4."
    )
    transport.send(conversation["id"], text)
