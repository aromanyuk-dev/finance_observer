import logging
import uuid

from reports.domain.outbox.outbox_event import OutboxEvent
from reports.ports.event_publisher import EventPublisherPort
from reports.usecase.unit_of_work import AbstractUnitOfWork

logger = logging.getLogger(__name__)


class OutboxRelayUsecase:
    def __init__(
        self,
        uow: AbstractUnitOfWork,
        publisher: EventPublisherPort,
        batch_size: int,
    ):
        self.uow = uow
        self.publisher = publisher
        self.batch_size = batch_size

    async def execute(self) -> int:
        async with self.uow as uow:
            events = await uow.outbox_repo.fetch_unprocessed(self.batch_size)
            if not events:
                return 0
            published_ids = await self._publish_batch(uow, events)
            await uow.outbox_repo.mark_processed(published_ids)
            await uow.commit()
            return len(published_ids)

    async def _publish_batch(
        self,
        uow: AbstractUnitOfWork,
        events: list[OutboxEvent],
    ) -> list[uuid.UUID]:
        published_ids: list[uuid.UUID] = []
        for event in events:
            try:
                await self.publisher.publish(event)
            except Exception as exc:
                logger.exception("Failed to publish outbox event %s", event.id)
                await uow.outbox_repo.record_failure(event.id, str(exc))
                continue
            published_ids.append(event.id)
        return published_ids
