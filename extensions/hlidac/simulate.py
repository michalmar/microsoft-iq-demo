"""Offline rehearsal only; no Teams connection or authenticated identity."""

import argparse
import json
import sys
import tempfile
from contextlib import ExitStack
from pathlib import Path

from .handler import AlertDeliveryUnknown, handle_activity
from .state import IncidentKey, SQLiteIncidentStore


class SimulatedTransport:
    def __init__(self, *, unknown_delivery: bool = False) -> None:
        self.messages: list[dict[str, str]] = []
        self.unknown_delivery = unknown_delivery

    def send(self, chat_id: str, text: str) -> None:
        self.messages.append({"chat_id": chat_id, "text": text})
        if self.unknown_delivery:
            raise TimeoutError("Simulated acknowledgement lost")


def main() -> int:
    parser = argparse.ArgumentParser(description="SIMULATION only; no live Teams delivery.")
    parser.add_argument("--allowed-chat-id", default="19:hlidac-simulation@thread.v2")
    parser.add_argument("--sender-kind", choices=("human", "bot", "unknown"), default="human")
    parser.add_argument("--state-file", type=Path, help="Shared offline SQLite file; never reset.")
    parser.add_argument("--incident-instance", help="Explicit isolated rehearsal identifier.")
    parser.add_argument(
        "--simulate-unknown-delivery", action="store_true",
        help="Simulate an accepted send with a lost acknowledgement; exits nonzero.",
    )
    args = parser.parse_args()
    if args.state_file is not None and args.incident_instance is None:
        parser.error("--state-file requires an explicit --incident-instance")
    if args.incident_instance is not None and not args.incident_instance.strip():
        parser.error("--incident-instance must not be blank")
    instance = args.incident_instance or "isolated-offline-rehearsal"
    fixtures = Path(__file__).with_name("fixtures")
    results = []
    failure = None
    with ExitStack() as stack:
        path = args.state_file
        if path is None:
            directory = stack.enter_context(tempfile.TemporaryDirectory(
                prefix=".hlidac-rehearsal-", dir=Path.cwd(),
            ))
            path = Path(directory) / "incidents.sqlite3"
        store = SQLiteIncidentStore(path)
        for name in ("signal.json", "ordinary.json"):
            activity = json.loads((fixtures / name).read_text(encoding="utf-8"))
            transport = SimulatedTransport(unknown_delivery=args.simulate_unknown_delivery)
            try:
                handle_activity(
                    activity, allowed_chat_id=args.allowed_chat_id,
                    transport=transport, sender_is_human=args.sender_kind == "human",
                    store=store, incident_instance=instance,
                )
            except AlertDeliveryUnknown as error:
                failure = error
            results.append({"example": name, "messages": transport.messages})
            if failure is not None:
                break
        state = store.get(IncidentKey(args.allowed_chat_id, "UD-001", instance))
        print(json.dumps({
            "mode": "SIMULATION",
            "live_teams_verified": False,
            "state": {
                "lifetime": (
                    "persistent-shared-file" if args.state_file is not None
                    else "ephemeral-isolated-rehearsal"
                ),
                "incident_instance": instance,
                "status": state.status if state else None,
            },
            "results": results,
        }, ensure_ascii=False, indent=2))
    if failure is not None:
        print(f"hlidac simulation failed: {failure}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
