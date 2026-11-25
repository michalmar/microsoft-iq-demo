"""Offline rehearsal only; no Teams connection or authenticated identity."""

import argparse
import json
from pathlib import Path

from .handler import handle_activity


class SimulatedTransport:
    def __init__(self) -> None:
        self.messages: list[dict[str, str]] = []

    def send(self, chat_id: str, text: str) -> None:
        self.messages.append({"chat_id": chat_id, "text": text})


def main() -> None:
    parser = argparse.ArgumentParser(description="SIMULATION only; no live Teams delivery.")
    parser.add_argument("--allowed-chat-id", default="19:hlidac-simulation@thread.v2")
    parser.add_argument("--sender-kind", choices=("human", "bot", "unknown"), default="human")
    args = parser.parse_args()
    fixtures = Path(__file__).with_name("fixtures")
    results = []
    for name in ("signal.json", "ordinary.json"):
        activity = json.loads((fixtures / name).read_text(encoding="utf-8"))
        transport = SimulatedTransport()
        handle_activity(
            activity, allowed_chat_id=args.allowed_chat_id,
            transport=transport, sender_is_human=args.sender_kind == "human",
        )
        results.append({"example": name, "messages": transport.messages})
    print(json.dumps({
        "mode": "SIMULATION",
        "live_teams_verified": False,
        "results": results,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
