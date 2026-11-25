"""Offline service-boundary tests; never Azure/Teams live acceptance."""

import json
import threading
import unittest
from dataclasses import replace
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from types import SimpleNamespace

try:
    from azure.core import MatchConditions
    from azure.core.exceptions import ResourceExistsError, ResourceModifiedError
    from azure.data.tables import TableEntity, UpdateMode
    from microsoft_agents.activity import Activity
except ModuleNotFoundError as error:
    raise unittest.SkipTest("Install extensions/hlidac/requirements.txt in an isolated venv") from error

from extensions.hlidac.handler import handle_activity
from extensions.hlidac.hosted import ActivityHandler, Settings
from extensions.hlidac.state import IncidentKey
from extensions.hlidac.table_state import TableIncidentStore
from tests.test_hlidac import CHAT, RecordingTransport, UncertainTransport, signal


class TableService:
    """Atomic service fake shared by separate Table client/store instances."""

    def __init__(self):
        self.entities = {}
        self.lock = threading.Lock()
        self.fail_claim = None
        self.fail_outcome = False

    def client(self):
        service = self

        class Client:
            def create_entity(self, entity):
                if service.fail_claim == "before":
                    raise OSError("fake-secret-token")
                with service.lock:
                    key = (entity["PartitionKey"], entity["RowKey"])
                    if key in service.entities:
                        raise ResourceExistsError("EntityAlreadyExists")
                    service.entities[key] = deepcopy(entity)
                if service.fail_claim == "after":
                    raise TimeoutError("fake-secret-token")
                return {"etag": '"claim-1"'}

            def get_entity(self, partition_key, row_key):
                with service.lock:
                    entity = TableEntity(deepcopy(service.entities[(partition_key, row_key)]))
                    entity._metadata = {"etag": '"claim-1"'}
                    return entity

            def update_entity(self, entity, *, mode, etag, match_condition):
                with service.lock:
                    if (
                        service.fail_outcome or mode != UpdateMode.REPLACE
                        or etag != '"claim-1"' or match_condition != MatchConditions.IfNotModified
                    ):
                        raise ResourceModifiedError("fake-secret-token")
                    service.entities[(entity["PartitionKey"], entity["RowKey"])] = deepcopy(entity)

        return Client()


class SharedTableTest(unittest.TestCase):
    def test_uncertain_send_and_crash_claims_survive_client_restart_without_another_attempt(self):
        for scenario in ("unknown", "crash", "etag-conflict"):
            with self.subTest(scenario=scenario):
                service = TableService()
                transport = UncertainTransport() if scenario == "unknown" else RecordingTransport()
                key = IncidentKey(CHAT, "UD-001", "hosted-pilot-a")
                if scenario == "crash":
                    self.assertTrue(TableIncidentStore(service.client()).claim(key))
                if scenario == "etag-conflict":
                    service.fail_outcome = True
                arguments = dict(
                    allowed_chat_id=CHAT, sender_is_human=True, transport=transport,
                    incident_instance="hosted-pilot-a",
                )
                if scenario != "crash":
                    with self.assertRaises(RuntimeError) as failure:
                        handle_activity(signal(), store=TableIncidentStore(service.client()), **arguments)
                    self.assertNotIn("fake-secret", str(failure.exception))
                handle_activity(signal(), store=TableIncidentStore(service.client()), **arguments)
                self.assertEqual(len(transport.messages), 0 if scenario == "crash" else 1)
                self.assertEqual(
                    TableIncidentStore(service.client()).get(key).status,
                    "unknown" if scenario == "unknown" else "in_flight",
                )

    def test_store_failure_before_or_after_insert_is_operational_failure_not_local_fallback(self):
        for failure in ("before", "after"):
            with self.subTest(failure=failure):
                service, transport = TableService(), RecordingTransport()
                service.fail_claim = failure
                with self.assertRaisesRegex(RuntimeError, "^hlidac shared claim unavailable; send blocked$"):
                    handle_activity(
                        signal(), allowed_chat_id=CHAT, sender_is_human=True,
                        transport=transport, store=TableIncidentStore(service.client()),
                        incident_instance="hosted-pilot-a",
                    )
                service.fail_claim = None
                if failure == "after":
                    handle_activity(
                        signal(), allowed_chat_id=CHAT, sender_is_human=True,
                        transport=transport, store=TableIncidentStore(service.client()),
                        incident_instance="hosted-pilot-a",
                    )
                self.assertEqual(transport.messages, [])

    def test_independent_handlers_and_restart_claim_one_incident_across_sessions(self):
        service = TableService()
        transport = RecordingTransport()
        barrier = threading.Barrier(8)

        def deliver(index):
            activity = signal()
            activity["id"] = f"sandbox-{index}-repost"
            barrier.wait(timeout=10)
            handle_activity(
                activity, allowed_chat_id=CHAT, sender_is_human=True,
                transport=transport, store=TableIncidentStore(service.client()),
                incident_instance="hosted-pilot-a",
            )

        with ThreadPoolExecutor(max_workers=8) as executor:
            list(executor.map(deliver, range(8)))
        handle_activity(
            signal(), allowed_chat_id=CHAT, sender_is_human=True, transport=transport,
            store=TableIncidentStore(service.client()), incident_instance="hosted-pilot-a",
        )
        self.assertEqual(len(transport.messages), 1)
        self.assertEqual(len(service.entities), 1)
        entity = next(iter(service.entities.values()))
        self.assertEqual(entity["status"], "sent")
        self.assertEqual(set(entity), {
            "PartitionKey", "RowKey", "status", "claimed_at", "updated_at",
        })
        encoded = json.dumps(entity)
        for private in (CHAT, "UD-001", "hosted-pilot-a", "Northwind"):
            self.assertNotIn(private, encoded)


TENANT = "11111111-1111-4111-8111-111111111111"
ACTOR = "22222222-2222-4222-8222-222222222222"


def sdk_activity():
    payload = signal()
    payload["from"] = {"id": "29:synthetic-human", "aadObjectId": ACTOR}
    payload["recipient"] = {"id": "28:synthetic-autopilot", "role": "agenticUser"}
    payload["serviceUrl"] = "https://synthetic.invalid/"
    payload["channelData"] = {"tenant": {"id": TENANT}}
    payload["conversation"]["tenantId"] = TENANT
    return Activity.model_validate(payload)


class Context:
    def __init__(self, activity=None):
        self.activity = activity or sdk_activity()
        self.messages = []

    async def send_activity(self, text):
        self.messages.append((self.activity.conversation.id, text))


class ActivityBoundaryTest(unittest.IsolatedAsyncioTestCase):
    def settings(self):
        return Settings(
            allowed_chat_id=CHAT, tenant_id=TENANT, incident_instance="hosted-pilot-a",
            table_endpoint="https://synthetic.table.core.windows.net", table_name="claims",
            enabled=True,
        )

    async def test_sdk_human_message_reuses_handler_and_persistent_claim_with_context_send(self):
        service = TableService()
        settings = Settings(
            allowed_chat_id=CHAT, tenant_id=TENANT, incident_instance="hosted-pilot-a",
            table_endpoint="https://synthetic.table.core.windows.net", table_name="claims",
            enabled=True,
        )
        first, restarted = Context(), Context()
        for context in (first, restarted):
            await ActivityHandler(settings, TableIncidentStore(service.client())).on_message(context)
        self.assertEqual(len(first.messages), 1)
        self.assertEqual(first.messages[0][0], CHAT)
        self.assertIn("Northwind posouvá dodávky K-200 o 21 dní.", first.messages[0][1])
        self.assertIn("existujícího Karla v4", first.messages[0][1])
        self.assertEqual(restarted.messages, [])

    async def test_untrusted_or_malformed_actors_and_tenant_scope_never_send_or_claim(self):
        mutations = [
            {"from": {"id": "29:claimed-human", "role": "user"}},
            {"from": {"id": "28:bot", "aadObjectId": ACTOR, "role": "user"}},
            {"from": {"id": "29:   ", "aadObjectId": ACTOR}},
            {"from": {"id": "29: human", "aadObjectId": ACTOR}},
            {"from": {"id": "29:human\nsuffix", "aadObjectId": ACTOR}},
            {"from": {"id": "29:x", "aadObjectId": "not-a-guid"}},
            {"from": {"id": "29:x", "aadObjectId": ACTOR, "role": "bot"}},
            {"from": {"id": "29:x", "aadObjectId": ACTOR, "role": "agenticUser"}},
            {"from": {"id": "29:x", "aadObjectId": ACTOR, "agenticUserId": ACTOR}},
            {"from": {"id": "29:x", "aadObjectId": ACTOR, "agenticAppId": ACTOR}},
            {"channelData": {}},
            {"channelData": {"tenant": {"id": ACTOR}}},
            {"channelData": {"tenant": "malformed"}},
            {"channelData": {"tenant": {"id": [TENANT]}}},
            {"conversation": {"id": CHAT, "conversationType": "personal"}},
            {"conversation": {"id": CHAT, "conversationType": "groupChat", "tenantId": ACTOR}},
            {"conversation": {"id": "19:other@thread.v2", "conversationType": "groupChat"}},
            {"channelId": "msteams:unexpected"},
            {"type": "conversationUpdate"},
            {"deliveryMode": "expectReplies"},
        ]
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                payload = sdk_activity().model_dump(by_alias=True, exclude_none=True)
                payload.update(mutation)
                context = Context(Activity.model_validate(payload))
                service = TableService()
                await ActivityHandler(self.settings(), TableIncidentStore(service.client())).on_message(context)
                self.assertEqual(context.messages, [])
                self.assertEqual(service.entities, {})
        activity = sdk_activity()
        for activity in (
            object(), SimpleNamespace(type="message"), None,
            activity.model_copy(update={"from_property": None}),
            activity.model_copy(update={"conversation": None}),
            activity.model_copy(update={"from_property": activity.from_property.model_copy(update={"id": ""})}),
        ):
            context = Context()
            context.activity = activity
            await ActivityHandler(self.settings(), TableIncidentStore(TableService().client())).on_message(context)
            self.assertEqual(context.messages, [])

    async def test_disabled_pilot_does_not_consume_a_claim_and_missing_config_is_an_error(self):
        context, service = Context(), TableService()
        await ActivityHandler(
            replace(self.settings(), enabled=False), TableIncidentStore(service.client()),
        ).on_message(context)
        self.assertEqual(context.messages, [])
        self.assertEqual(service.entities, {})
        values = {
            "HLIDAC_ALLOWED_CHAT_ID": CHAT, "HLIDAC_TENANT_ID": TENANT,
            "HLIDAC_INCIDENT_INSTANCE": "hosted-pilot-a",
            "HLIDAC_TABLE_ENDPOINT": "https://synthetic.table.core.windows.net",
            "HLIDAC_TABLE_NAME": "claims",
        }
        for field in values:
            missing = dict(values)
            missing.pop(field)
            with self.subTest(field=field), self.assertRaisesRegex(RuntimeError, "^hlidac invalid configuration$"):
                Settings.from_env(missing)
        self.assertFalse(Settings.from_env(values).enabled)
        self.assertTrue(Settings.from_env({**values, "HLIDAC_ENABLED": "true"}).enabled)
        for field, value in (
            ("HLIDAC_TENANT_ID", "not-a-tenant"),
            ("HLIDAC_TABLE_ENDPOINT", "http://synthetic.table.core.windows.net"),
            ("HLIDAC_TABLE_ENDPOINT", "https://key@synthetic.table.core.windows.net?sig=fake"),
            ("HLIDAC_TABLE_NAME", "bad/table"),
            ("HLIDAC_ENABLED", "yes"),
        ):
            with self.subTest(field=field, value=value), self.assertRaisesRegex(RuntimeError, "^hlidac invalid configuration$"):
                Settings.from_env({**values, field: value})


if __name__ == "__main__":
    unittest.main()
