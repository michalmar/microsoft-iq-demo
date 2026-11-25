"""Durable cross-sandbox claims; the table must already exist and use Entra auth."""

import hashlib
import json
from datetime import datetime, timezone
from typing import Literal

from azure.core import MatchConditions
from azure.core.exceptions import ResourceExistsError, ResourceNotFoundError
from azure.data.tables import UpdateMode

from .state import AttemptState, IncidentKey


def _keys(key: IncidentKey) -> dict[str, str]:
    scope = json.dumps(
        [key.chat_id, key.incident_id, key.incident_instance],
        ensure_ascii=True, separators=(",", ":"),
    )
    return {
        "PartitionKey": hashlib.sha256(key.chat_id.encode()).hexdigest(),
        "RowKey": hashlib.sha256(scope.encode()).hexdigest(),
    }


class TableIncidentStore:
    def __init__(self, table_client):
        self._table = table_client

    def claim(self, key: IncidentKey) -> bool:
        now = datetime.now(timezone.utc).isoformat()
        try:
            # INSERT only: never upsert, expire, delete or release a claim.
            self._table.create_entity({
                **_keys(key), "status": "in_flight", "claimed_at": now, "updated_at": now,
            })
        except ResourceExistsError:
            return False
        except Exception:
            raise RuntimeError("hlidac shared claim unavailable; send blocked") from None
        return True

    def record_outcome(self, key: IncidentKey, status: Literal["sent", "unknown"]) -> None:
        if status not in ("sent", "unknown"):
            raise ValueError("hlidac invalid outcome")
        try:
            keys = _keys(key)
            entity = self._table.get_entity(keys["PartitionKey"], keys["RowKey"])
            etag = entity.metadata["etag"]
            if entity["status"] != "in_flight" or not etag or etag == "*":
                raise ValueError("invalid transition")
            self._table.update_entity(
                {**keys, "status": status, "claimed_at": entity["claimed_at"],
                 "updated_at": datetime.now(timezone.utc).isoformat()},
                mode=UpdateMode.REPLACE, etag=etag,
                match_condition=MatchConditions.IfNotModified,
            )
        except Exception:
            raise RuntimeError(
                "hlidac shared outcome unavailable; automatic retry disabled"
            ) from None

    def get(self, key: IncidentKey) -> AttemptState | None:
        try:
            keys = _keys(key)
            entity = self._table.get_entity(keys["PartitionKey"], keys["RowKey"])
            return AttemptState(entity["status"], entity["claimed_at"], entity["updated_at"])
        except ResourceNotFoundError:
            return None
        except Exception:
            raise RuntimeError("hlidac shared diagnostics unavailable") from None
