import uuid
from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from reports.domain.outbox.outbox_event import OutboxEvent
from reports.ports.outbox_repo import OutboxRepoPort


class SQLAlchemyOutboxRepo(OutboxRepoPort):
    def __init__(self, session: AsyncSession):
        self.session = session

    async def add(self, event: OutboxEvent) -> OutboxEvent:
        self.session.add(event)
        await self.session.flush()
        return event

    async def fetch_unprocessed(self, limit: int) -> list[OutboxEvent]:
        stmt = (
            select(OutboxEvent)
            .where(OutboxEvent.processed_at.is_(None))
            .order_by(OutboxEvent.created_at.asc())
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def mark_processed(self, event_ids: list[uuid.UUID]) -> None:
        if not event_ids:
            return
        await self.session.execute(
            update(OutboxEvent)
            .where(OutboxEvent.id.in_(event_ids))
            .values(processed_at=datetime.now(timezone.utc), last_error=None)
        )

    async def record_failure(self, event_id: uuid.UUID, error: str) -> None:
        await self.session.execute(
            update(OutboxEvent)
            .where(OutboxEvent.id == event_id)
            .values(
                retry_count=OutboxEvent.retry_count + 1,
                last_error=error[:2000],
            )
        )
