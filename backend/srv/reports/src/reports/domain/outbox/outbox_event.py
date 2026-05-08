import datetime
import uuid
from typing import Any, Optional


class OutboxEvent:
    def __init__(
        self,
        aggregate_type: str,
        aggregate_id: str,
        event_type: str,
        payload: dict[str, Any],
        id: Optional[uuid.UUID] = None,
        created_at: Optional[datetime.datetime] = None,
        processed_at: Optional[datetime.datetime] = None,
        retry_count: int = 0,
        last_error: Optional[str] = None,
    ):
        self.id = id or uuid.uuid4()
        self.aggregate_type = aggregate_type
        self.aggregate_id = aggregate_id
        self.event_type = event_type
        self.payload = payload
        self.created_at = created_at
        self.processed_at = processed_at
        self.retry_count = retry_count
        self.last_error = last_error

    @classmethod
    def create(
        cls,
        aggregate_type: str,
        aggregate_id: str,
        event_type: str,
        payload: dict[str, Any],
    ) -> "OutboxEvent":
        return cls(
            aggregate_type=aggregate_type,
            aggregate_id=aggregate_id,
            event_type=event_type,
            payload=payload,
        )
