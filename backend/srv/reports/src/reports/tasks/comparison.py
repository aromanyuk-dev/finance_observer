import asyncio
import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from celery.exceptions import SoftTimeLimitExceeded
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from reports.adapters.ai_summarizer import GeminiSummarizer
from reports.adapters.chart_builder import ComparisonChartBuilder
from reports.adapters.object_storage import MinioObjectStorage
from reports.adapters.orm import start_mappers
from reports.adapters.sec_edgar import SecEdgarClient
from reports.adapters.unit_of_work import SQLAlchemyUnitOfWork
from reports.celery_app import celery_app
from reports.config.config import AppSettings, get_settings
from reports.dependencies.runtime import build_async_engine, build_session_factory
from reports.usecase.reports.process_report import ProcessReportUsecase

logger = logging.getLogger(__name__)

start_mappers()


def enqueue_comparison(report_id: int) -> None:
    process_comparison.delay(report_id)


@celery_app.task(
    name="reports.tasks.comparison.process_comparison",
    bind=True,
    autoretry_for=(ConnectionError, TimeoutError, OSError),
    max_retries=5,
    retry_backoff=True,
    retry_backoff_max=600,
    retry_jitter=True,
    soft_time_limit=120,
    time_limit=180,
)
def process_comparison(self, report_id: int) -> None:
    try:
        logger.info(
            "Processing report %s, attempt %s/%s",
            report_id,
            self.request.retries + 1,
            self.max_retries + 1,
        )
        asyncio.run(_run(report_id))
    except SoftTimeLimitExceeded:
        # Graceful shutdown hook (e.g. mark report as failed) can plug in here.
        raise


async def _run(report_id: int) -> None:
    settings = get_settings()
    async with _process_report_resources(settings) as (session_factory, redis_client):
        usecase = _assemble_usecase(settings, session_factory, redis_client)
        await usecase.execute(report_id)


@asynccontextmanager
async def _process_report_resources(
    settings: AppSettings,
) -> AsyncIterator[tuple[async_sessionmaker[AsyncSession], Redis]]:
    engine = build_async_engine(settings)
    session_factory = build_session_factory(engine)
    redis_client = Redis.from_url(settings.redis_url, decode_responses=True)
    try:
        yield session_factory, redis_client
    finally:
        await redis_client.aclose()
        await engine.dispose()


def _assemble_usecase(
    settings: AppSettings,
    session_factory: async_sessionmaker[AsyncSession],
    redis_client: Redis,
) -> ProcessReportUsecase:
    return ProcessReportUsecase(
        uow=SQLAlchemyUnitOfWork(session_factory),
        company_metrics=SecEdgarClient(settings=settings, redis=redis_client),
        object_storage=MinioObjectStorage(settings=settings),
        chart_builder=ComparisonChartBuilder(),
        summarizer=GeminiSummarizer(settings=settings),
        settings=settings,
    )
