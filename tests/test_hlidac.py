import json
import multiprocessing
import os
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from extensions.hlidac.handler import handle_activity
from extensions.hlidac.state import IncidentKey, SQLiteIncidentStore


FIXTURES = Path(__file__).resolve().parents[1] / "extensions" / "hlidac" / "fixtures"
CHAT = "19:hlidac-simulation@thread.v2"


def signal():
    return json.loads((FIXTURES / "signal.json").read_text(encoding="utf-8"))


class RecordingTransport:
    def __init__(self):
        self.messages = []

    def send(self, chat_id, text):
        self.messages.append({"chat_id": chat_id, "text": text})


class UncertainTransport(RecordingTransport):
    def send(self, chat_id, text):
        super().send(chat_id, text)
        raise TimeoutError("Untrusted transport detail: message text / fake-token-DO-NOT-STORE")


class FileTransport:
    def __init__(self, path, *, crash=None, sending=None, release=None):
        self.path = Path(path)
        self.crash = crash
        self.sending = sending
        self.release = release

    def send(self, chat_id, text):
        if self.crash == "before":
            os._exit(73)
        with self.path.open("a", encoding="utf-8") as output:
            output.write(json.dumps({"chat_id": chat_id, "text": text}) + "\n")
            output.flush()
            os.fsync(output.fileno())
        if self.crash == "after":
            os._exit(73)
        if self.sending is not None:
            self.sending.set()
            if not self.release.wait(20):
                raise TimeoutError("Simulated transport was not released")


class OutcomeUnavailableStore:
    def __init__(self, path):
        self.store = SQLiteIncidentStore(path)

    def claim(self, key):
        return self.store.claim(key)

    def record_outcome(self, key, status):
        raise OSError("Untrusted storage detail / fake-token-DO-NOT-STORE")


def process_delivery(path, output_path, instance, barrier=None, **transport_options):
    activity = signal()
    activity["id"] = f"independent-process-repost-{os.getpid()}"
    if barrier is not None:
        barrier.wait(timeout=20)
    handle_activity(
        activity, allowed_chat_id=CHAT, sender_is_human=True,
        store=SQLiteIncidentStore(path), incident_instance=instance,
        transport=FileTransport(output_path, **transport_options),
    )


def stop_process(process):
    if process.is_alive():
        process.terminate()
    process.join(timeout=10)


class ActivityHandlerTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix=".hlidac-test-", dir=FIXTURES.parents[2])
        self.addCleanup(directory.cleanup)
        self.state_path = Path(directory.name) / "incidents.sqlite3"
        self.store = SQLiteIncidentStore(self.state_path)
        self.incident_instance = "isolated-test-rehearsal"

    def test_duplicate_activity_and_repost_for_one_incident_send_only_once(self):
        transport = RecordingTransport()
        for activity_id in ("simulation-lukas-001", "simulation-lukas-001", "repost-002"):
            activity = signal()
            activity["id"] = activity_id
            handle_activity(
                activity, allowed_chat_id=CHAT, transport=transport, sender_is_human=True,
                store=SQLiteIncidentStore(self.state_path),
                incident_instance=self.incident_instance,
            )

        self.assertEqual(len(transport.messages), 1)

    def test_unknown_delivery_is_diagnosable_and_never_automatically_retried_after_restart(self):
        transport = UncertainTransport()
        with self.assertRaisesRegex(
            RuntimeError, "^hlidac send outcome unknown; automatic retry disabled$",
        ):
            handle_activity(
                signal(), allowed_chat_id=CHAT, transport=transport,
                store=self.store, incident_instance=self.incident_instance,
                sender_is_human=True,
            )

        restarted_store = SQLiteIncidentStore(self.state_path)
        repost = signal()
        repost["id"] = "reposted-after-timeout-and-restart"
        for activity in (signal(), repost):
            handle_activity(
                activity, allowed_chat_id=CHAT, transport=transport,
                store=restarted_store, incident_instance=self.incident_instance,
                sender_is_human=True,
            )
        self.assertEqual(len(transport.messages), 1)
        state = restarted_store.get(IncidentKey(CHAT, "UD-001", self.incident_instance))
        self.assertEqual(state.status, "unknown")
        self.assertEqual(set(vars(state)), {"status", "claimed_at", "updated_at"})
        self.assertTrue(state.claimed_at)
        self.assertGreaterEqual(state.updated_at, state.claimed_at)

    def test_human_signal_without_mention_sends_one_czech_alert_to_source_chat(self):
        transport = RecordingTransport()

        handle_activity(
            signal(), allowed_chat_id=CHAT, transport=transport, sender_is_human=True,
            store=self.store, incident_instance=self.incident_instance,
        )

        self.assertEqual(transport.messages, [{
            "chat_id": "19:hlidac-simulation@thread.v2",
            "text": (
                "Northwind posouvá dodávky K-200 o 21 dní. "
                "Jano, pro vyhodnocení dopadu a podklady na poradu otevři "
                "existujícího Karla v4."
            ),
        }])
        state = self.store.get(IncidentKey(CHAT, "UD-001", self.incident_instance))
        self.assertEqual(state.status, "sent")

    def test_isolated_incident_instance_and_separately_allowed_chat_are_fresh_without_reset(self):
        transport = RecordingTransport()
        other_chat = "19:separate-simulation@thread.v2"
        for chat, instance in (
            (CHAT, self.incident_instance),
            (CHAT, "new-isolated-rehearsal"),
            (other_chat, self.incident_instance),
            (CHAT, self.incident_instance),
        ):
            activity = signal()
            activity["conversation"]["id"] = chat
            activity["incident_instance"] = "untrusted-event-must-not-select-state-scope"
            handle_activity(
                activity, allowed_chat_id=chat, transport=transport,
                store=SQLiteIncidentStore(self.state_path), incident_instance=instance,
                sender_is_human=True,
            )
        self.assertEqual([message["chat_id"] for message in transport.messages],
                         [CHAT, CHAT, other_chat])

    def test_concurrent_independent_handlers_share_one_atomic_claim(self):
        transport = RecordingTransport()
        barrier = threading.Barrier(8)

        def deliver(index):
            activity = signal()
            activity["id"] = f"thread-repost-{index}"
            barrier.wait(timeout=20)
            handle_activity(
                activity, allowed_chat_id=CHAT, transport=transport,
                store=SQLiteIncidentStore(self.state_path),
                incident_instance=self.incident_instance, sender_is_human=True,
            )

        with ThreadPoolExecutor(max_workers=8) as executor:
            list(executor.map(deliver, range(8)))
        self.assertEqual(len(transport.messages), 1)

    def test_simultaneous_os_processes_and_restarted_handler_cannot_send_again(self):
        context = multiprocessing.get_context("spawn")
        barrier = context.Barrier(5)
        sending, release = context.Event(), context.Event()
        output_path = self.state_path.with_suffix(".transport.jsonl")
        processes = [
            context.Process(
                target=process_delivery,
                args=(self.state_path, output_path, self.incident_instance, barrier),
                kwargs={"sending": sending, "release": release},
            )
            for _ in range(4)
        ]
        for process in processes:
            process.start()
            self.addCleanup(stop_process, process)
        try:
            barrier.wait(timeout=20)
            self.assertTrue(sending.wait(timeout=20))
            state = self.store.get(IncidentKey(CHAT, "UD-001", self.incident_instance))
            self.assertEqual(state.status, "in_flight")
        finally:
            release.set()
        for process in processes:
            process.join(timeout=20)
            self.assertEqual(process.exitcode, 0)

        restarted = context.Process(
            target=process_delivery,
            args=(self.state_path, output_path, self.incident_instance),
        )
        restarted.start()
        self.addCleanup(stop_process, restarted)
        restarted.join(timeout=20)
        self.assertEqual(restarted.exitcode, 0)
        self.assertEqual(
            [json.loads(line) for line in output_path.read_text().splitlines()],
            [{
                "chat_id": CHAT,
                "text": (
                    "Northwind posouvá dodávky K-200 o 21 dní. "
                    "Jano, pro vyhodnocení dopadu a podklady na poradu otevři "
                    "existujícího Karla v4."
                ),
            }],
        )

    def test_process_crash_before_or_after_send_leaves_inflight_claim_without_retry(self):
        context = multiprocessing.get_context("spawn")
        for crash in ("before", "after"):
            with self.subTest(crash=crash):
                instance = f"isolated-crash-{crash}"
                output_path = self.state_path.with_suffix(f".{crash}.transport.jsonl")
                process = context.Process(
                    target=process_delivery,
                    args=(self.state_path, output_path, instance),
                    kwargs={"crash": crash},
                )
                process.start()
                self.addCleanup(stop_process, process)
                process.join(timeout=20)
                self.assertEqual(process.exitcode, 73)

                restarted = context.Process(
                    target=process_delivery,
                    args=(self.state_path, output_path, instance),
                )
                restarted.start()
                self.addCleanup(stop_process, restarted)
                restarted.join(timeout=20)
                self.assertEqual(restarted.exitcode, 0)
                messages = output_path.read_text().splitlines() if output_path.exists() else []
                self.assertEqual(len(messages), 0 if crash == "before" else 1)
                state = self.store.get(IncidentKey(CHAT, "UD-001", instance))
                self.assertEqual(state.status, "in_flight")

    def test_unavailable_state_fails_closed_before_transport(self):
        store = SQLiteIncidentStore(self.state_path / "missing-parent" / "incidents.sqlite3")
        transport = RecordingTransport()
        with self.assertRaises(sqlite3.OperationalError):
            handle_activity(
                signal(), allowed_chat_id=CHAT, transport=transport,
                store=store, incident_instance=self.incident_instance, sender_is_human=True,
            )
        self.assertEqual(transport.messages, [])

    def test_outcome_storage_failure_is_reported_and_retains_claim_without_retry(self):
        for transport_type, diagnostic in (
            (RecordingTransport, "hlidac send returned; state update failed; automatic retry disabled"),
            (UncertainTransport, "hlidac send outcome unknown; state update failed; automatic retry disabled"),
        ):
            with self.subTest(transport=transport_type.__name__):
                instance = f"isolated-storage-failure-{transport_type.__name__}"
                transport = transport_type()
                with self.assertRaisesRegex(RuntimeError, f"^{diagnostic}$"):
                    handle_activity(
                        signal(), allowed_chat_id=CHAT, transport=transport,
                        store=OutcomeUnavailableStore(self.state_path),
                        incident_instance=instance, sender_is_human=True,
                    )

                handle_activity(
                    signal(), allowed_chat_id=CHAT, transport=transport,
                    store=SQLiteIncidentStore(self.state_path),
                    incident_instance=instance, sender_is_human=True,
                )
                self.assertEqual(len(transport.messages), 1)
                self.assertEqual(
                    self.store.get(IncidentKey(CHAT, "UD-001", instance)).status,
                    "in_flight",
                )

    def test_invalid_incident_instance_never_creates_state(self):
        for instance in ("", " ", None, 1, True, [], {}):
            with self.subTest(instance=instance):
                transport = RecordingTransport()
                handle_activity(
                    signal(), allowed_chat_id=CHAT, transport=transport,
                    store=self.store, incident_instance=instance, sender_is_human=True,
                )
                self.assertEqual(transport.messages, [])
                self.assertFalse(self.state_path.exists())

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
                    store=self.store, incident_instance=self.incident_instance,
                )
                self.assertEqual(transport.messages, [])
                self.assertFalse(self.state_path.exists())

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
                    store=self.store, incident_instance=self.incident_instance,
                )
                self.assertEqual(transport.messages, [])
                self.assertFalse(self.state_path.exists())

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
                    store=self.store, incident_instance=self.incident_instance,
                )
                self.assertEqual(transport.messages, [])
                self.assertFalse(self.state_path.exists())


class OfflineSimulatorTest(unittest.TestCase):
    def test_persistent_cli_requires_explicit_nonblank_incident_instance_before_writing(self):
        with tempfile.TemporaryDirectory(
            prefix=".hlidac-cli-test-", dir=FIXTURES.parents[2],
        ) as directory:
            path = Path(directory) / "incidents.sqlite3"
            for arguments in ([], ["--incident-instance", ""], ["--incident-instance", " "]):
                with self.subTest(arguments=arguments):
                    result = subprocess.run(
                        [
                            sys.executable, "-m", "extensions.hlidac.simulate",
                            "--state-file", str(path), *arguments,
                        ],
                        cwd=FIXTURES.parents[2], env={"PATH": os.defpath},
                        text=True, capture_output=True, timeout=10,
                    )
                    self.assertEqual(result.returncode, 2)
                    self.assertIn("--incident-instance", result.stderr)
                    self.assertFalse(path.exists())

    def test_cli_surfaces_unknown_delivery_and_does_not_resend_on_next_run(self):
        with tempfile.TemporaryDirectory(
            prefix=".hlidac-cli-test-", dir=FIXTURES.parents[2],
        ) as directory:
            path = Path(directory) / "incidents.sqlite3"
            command = [
                sys.executable, "-m", "extensions.hlidac.simulate",
                "--state-file", str(path), "--incident-instance", "isolated-unknown",
            ]
            uncertain = subprocess.run(
                [*command, "--simulate-unknown-delivery"],
                cwd=FIXTURES.parents[2], env={"PATH": os.defpath},
                text=True, capture_output=True, timeout=10,
            )
            self.assertEqual(uncertain.returncode, 1, uncertain.stderr)
            self.assertEqual(
                uncertain.stderr.strip(),
                "hlidac simulation failed: hlidac send outcome unknown; automatic retry disabled",
            )
            output = json.loads(uncertain.stdout)
            self.assertEqual(output["state"]["status"], "unknown")
            self.assertEqual(len(output["results"][0]["messages"]), 1)

            restarted = subprocess.run(
                command, cwd=FIXTURES.parents[2], env={"PATH": os.defpath},
                text=True, capture_output=True, timeout=10,
            )
            self.assertEqual(restarted.returncode, 0, restarted.stderr)
            output = json.loads(restarted.stdout)
            self.assertEqual(output["state"]["status"], "unknown")
            self.assertEqual([row["messages"] for row in output["results"]], [[], []])

    def test_persistent_rehearsal_can_be_repeated_only_with_a_new_isolated_incident_instance(self):
        with tempfile.TemporaryDirectory(
            prefix=".hlidac-cli-test-", dir=FIXTURES.parents[2],
        ) as directory:
            path = Path(directory) / "incidents.sqlite3"
            outputs = []
            for instance in ("rehearsal-a", "rehearsal-a", "rehearsal-b", "rehearsal-a"):
                result = subprocess.run(
                    [
                        sys.executable, "-m", "extensions.hlidac.simulate",
                        "--state-file", str(path), "--incident-instance", instance,
                    ],
                    cwd=FIXTURES.parents[2], env={"PATH": os.defpath},
                    text=True, capture_output=True, timeout=10,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                output = json.loads(result.stdout)
                self.assertEqual(output["state"], {
                    "lifetime": "persistent-shared-file",
                    "incident_instance": instance,
                    "status": "sent",
                })
                outputs.append([len(row["messages"]) for row in output["results"]])
            self.assertEqual(outputs, [[1, 0], [0, 0], [1, 0], [0, 0]])
            for instance in ("rehearsal-a", "rehearsal-b"):
                self.assertEqual(
                    SQLiteIncidentStore(path).get(IncidentKey(CHAT, "UD-001", instance)).status,
                    "sent",
                )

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
        self.assertEqual(output["state"], {
            "lifetime": "ephemeral-isolated-rehearsal",
            "incident_instance": "isolated-offline-rehearsal",
            "status": "sent",
        })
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
