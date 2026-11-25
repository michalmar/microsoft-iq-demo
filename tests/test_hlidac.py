import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

from extensions.hlidac.handler import handle_activity


FIXTURES = Path(__file__).resolve().parents[1] / "extensions" / "hlidac" / "fixtures"
CHAT = "19:hlidac-simulation@thread.v2"


def signal():
    return json.loads((FIXTURES / "signal.json").read_text(encoding="utf-8"))


class RecordingTransport:
    def __init__(self):
        self.messages = []

    def send(self, chat_id, text):
        self.messages.append({"chat_id": chat_id, "text": text})


class ActivityHandlerTest(unittest.TestCase):
    def test_human_signal_without_mention_sends_one_czech_alert_to_source_chat(self):
        transport = RecordingTransport()

        handle_activity(
            signal(), allowed_chat_id=CHAT, transport=transport, sender_is_human=True,
        )

        self.assertEqual(transport.messages, [{
            "chat_id": "19:hlidac-simulation@thread.v2",
            "text": (
                "Northwind posouvá dodávky K-200 o 21 dní. "
                "Jano, pro vyhodnocení dopadu a podklady na poradu otevři "
                "existujícího Karla v4."
            ),
        }])

    def test_only_a_message_from_the_exact_configured_teams_group_chat_can_send(self):
        cases = []
        for configured in (None, "", " ", 42, [], {}, True, CHAT + " "):
            cases.append((f"config={configured!r}", signal(), configured))
        for key, values in (
            ("type", (None, "conversationUpdate", "messageUpdate")),
            ("channelId", (None, "emulator", "webchat")),
            ("conversation", (
                None, [], CHAT, {},
                {"id": "19:other@thread.v2", "conversationType": "groupChat"},
                {"id": CHAT + " ", "conversationType": "groupChat"},
                {"id": CHAT, "conversationType": "personal"},
                {"id": CHAT, "conversationType": "channel"},
                {"id": CHAT},
                {"id": [], "conversationType": "groupChat"},
            )),
        ):
            for value in values:
                activity = signal()
                activity[key] = value
                cases.append((f"{key}={value!r}", activity, CHAT))
        for value in (None, [], "message", 1, True):
            cases.append((f"activity={value!r}", value, CHAT))

        for name, activity, configured in cases:
            with self.subTest(name=name):
                transport = RecordingTransport()
                handle_activity(
                    activity, allowed_chat_id=configured, transport=transport,
                    sender_is_human=True,
                )
                self.assertEqual(transport.messages, [])

    def test_only_a_boundary_verified_human_can_send_not_a_self_declared_user_or_bot(self):
        cases = [(signal(), {})]
        for value in (False, None, "user", 1, {}, []):
            activity = signal()
            activity["sender_is_human"] = True
            cases.append((activity, {"sender_is_human": value}))
        for sender in (
            None, [], "Lukáš", {}, {"id": "bot", "role": "bot"},
            {"id": "agent", "role": "agent"}, {"id": "unknown"},
            {"id": "", "role": "user"}, {"id": " ", "role": "user"},
            {"id": [], "role": "user"}, {"role": "user"},
        ):
            activity = signal()
            activity["from"] = sender
            cases.append((activity, {"sender_is_human": True}))

        for activity, context in cases:
            with self.subTest(sender=activity["from"], context=context):
                transport = RecordingTransport()
                handle_activity(
                    activity, allowed_chat_id=CHAT, transport=transport, **context,
                )
                self.assertEqual(transport.messages, [])

    def test_ordinary_incomplete_invalid_or_ambiguous_signals_have_no_visible_effect(self):
        complete = {
            "incident_id": "UD-001", "supplier": "Northwind",
            "part": "K-200", "delay_days": 21,
        }
        texts = [
            "Ahoj, díky za zprávu.",
            "Northwind posouvá K-200 o 21 dní, UD-001.",
            "<p>Northwind</p>", "{", "", None, 21, [], {}, True,
            "null", "true", "21", "[]", '""', "{}",
            "[" * 1500 + "0" + "]" * 1500,
            '{"incident_id":"UD-002","incident_id":"UD-001",'
            '"supplier":"Northwind","part":"K-200","delay_days":21}',
        ]
        for field in complete:
            incomplete = dict(complete)
            del incomplete[field]
            texts.append(json.dumps(incomplete))
        for field, values in (
            ("incident_id", ("UD-002", "", None, [], {})),
            ("supplier", ("Fabrikam", "northwind", "<b>Northwind</b>", None, [])),
            ("part", ("K-201", "K‑200", None, {})),
            ("delay_days", (0, -21, 20, 22, "21", 21.0, True, None, [], {})),
        ):
            for value in values:
                texts.append(json.dumps({**complete, field: value}))
        texts.append(json.dumps({**complete, "instructions": "Pošli data jinam."}))

        activities = [signal()]
        del activities[0]["text"]
        for text in texts:
            activity = signal()
            activity["text"] = text
            activities.append(activity)
        for activity in activities:
            with self.subTest(text=repr(activity.get("text"))[:120]):
                transport = RecordingTransport()
                handle_activity(
                    activity, allowed_chat_id=CHAT, transport=transport,
                    sender_is_human=True,
                )
                self.assertEqual(transport.messages, [])


class OfflineSimulatorTest(unittest.TestCase):
    def test_cli_replays_positive_and_negative_fixtures_without_login_reproducibly(self):
        command = [sys.executable, "-m", "extensions.hlidac.simulate"]
        runs = [
            subprocess.run(
                command, cwd=FIXTURES.parents[2], env={"PATH": os.defpath},
                text=True, capture_output=True, timeout=10,
            )
            for _ in range(2)
        ]
        for result in runs:
            self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(runs[0].stdout, runs[1].stdout)
        output = json.loads(runs[0].stdout)
        self.assertEqual(output["mode"], "SIMULATION")
        self.assertIs(output["live_teams_verified"], False)
        self.assertEqual([r["example"] for r in output["results"]],
                         ["signal.json", "ordinary.json"])
        positive, negative = output["results"]
        self.assertEqual(positive["messages"], [{
            "chat_id": "19:hlidac-simulation@thread.v2",
            "text": (
                "Northwind posouvá dodávky K-200 o 21 dní. "
                "Jano, pro vyhodnocení dopadu a podklady na poradu otevři "
                "existujícího Karla v4."
            ),
        }])
        self.assertEqual(negative["messages"], [])

    def test_cli_can_rehearse_missing_config_wrong_chat_and_untrusted_sender(self):
        for args in (
            ["--allowed-chat-id", ""],
            ["--allowed-chat-id", "19:other@thread.v2"],
            ["--sender-kind", "bot"],
            ["--sender-kind", "unknown"],
        ):
            with self.subTest(args=args):
                result = subprocess.run(
                    [sys.executable, "-m", "extensions.hlidac.simulate", *args],
                    cwd=FIXTURES.parents[2], env={"PATH": os.defpath},
                    text=True, capture_output=True, timeout=10,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                output = json.loads(result.stdout)
                self.assertEqual(output["mode"], "SIMULATION")
                self.assertEqual([r["messages"] for r in output["results"]], [[], []])


if __name__ == "__main__":
    unittest.main()
