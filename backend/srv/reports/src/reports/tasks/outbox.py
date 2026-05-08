import asyncio
import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from reports.adapters.event_publisher import RabbitMQEventPublisher
from reports.adapters.orm import start_mappers
from reports.adapters.unit_of_work import SQLAlchemyUnitOfWork
from reports.celery_app import celery_app
from reports.config.config import AppSettings, get_settings
from reports.dependencies.runtime import build_async_engine, build_session_factory
from reports.usecase.outbox.relay import OutboxRelayUsecase
from reports.ports.event_publisher import EventPublisherPort

logger = logging.getLogger(__name__)

start_mappers()


@celery_app.task(
    name="reports.tasks.outbox.publish_outbox",
    autoretry_for=(ConnectionError, TimeoutError, OSError),
    max_retries=3,
    retry_backoff=True,
    retry_backoff_max=60,
    soft_time_limit=60,
    time_limit=120,
)
def publish_outbox() -> int:
    return asyncio.run(_run())


async def _run() -> int:
    settings = get_settings()
    async with _outbox_relay_resources(settings) as (session_factory, publisher):
        usecase = _assemble_usecase(settings, session_factory, publisher)
        published = await usecase.execute()
        if published:
            logger.info("Published %s outbox events", published)
        return published


@asynccontextmanager
async def _outbox_relay_resources(
    settings: AppSettings,
) -> AsyncIterator[tuple[async_sessionmaker[AsyncSession], EventPublisherPort]]:
    engine = build_async_engine(settings)
    session_factory = build_session_factory(engine)
    publisher: EventPublisherPort = RabbitMQEventPublisher(settings=settings)
    try:
        yield session_factory, publisher
    finally:
        await publisher.close()
        await engine.dispose()


def _assemble_usecase(
    settings: AppSettings,
    session_factory: async_sessionmaker[AsyncSession],
    publisher: EventPublisherPort,
) -> OutboxRelayUsecase:
    return OutboxRelayUsecase(
        uow=SQLAlchemyUnitOfWork(session_factory),
        publisher=publisher,
        batch_size=settings.OUTBOX_BATCH_SIZE,
    )
