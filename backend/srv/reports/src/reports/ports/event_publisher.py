from abc import ABC, abstractmethod

from reports.domain.outbox.outbox_event import OutboxEvent


class EventPublisherPort(ABC):
    @abstractmethod
    async def publish(self, event: OutboxEvent) -> None: ...

    @abstractmethod
    async def close(self) -> None: ...
