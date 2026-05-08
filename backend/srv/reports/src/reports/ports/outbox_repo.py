import uuid
from abc import ABC, abstractmethod

from reports.domain.outbox.outbox_event import OutboxEvent


class OutboxRepoPort(ABC):
    @abstractmethod
    async def add(self, event: OutboxEvent) -> OutboxEvent: ...

    @abstractmethod
    async def fetch_unprocessed(self, limit: int) -> list[OutboxEvent]: ...

    @abstractmethod
    async def mark_processed(self, event_ids: list[uuid.UUID]) -> None: ...

    @abstractmethod
    async def record_failure(self, event_id: uuid.UUID, error: str) -> None: ...
