import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from reports.config.config import AppSettings
from reports.domain.exceptions import ReportNotFound
from reports.domain.outbox.outbox_event import OutboxEvent
from reports.domain.reports.report import Report
from reports.ports.chart_builder import ChartBuilderPort
from reports.ports.company_metrics import CompanyMetricsPort
from reports.ports.object_storage import ObjectStoragePort
from reports.ports.summarizer import SummarizerPort
from reports.usecase.unit_of_work import AbstractUnitOfWork

logger = logging.getLogger(__name__)

AGGREGATE_TYPE = "report"
EVENT_TYPE_COMPLETED = "report.completed"

# Channels that receive a "report.completed" notification. To enable telegram
# delivery later, just add "telegram" here — RabbitMQ already has the
# notifier.telegram queue bound to routing key "report.*.telegram".
NOTIFICATION_CHANNELS: tuple[str, ...] = ("email",)


@dataclass(frozen=True, slots=True)
class _ReportContext:
    companies: list[str]
    user_id: str


@dataclass(frozen=True, slots=True)
class _ArtifactBundle:
    metrics: list[dict[str, Any]]
    summary: str
    pdf_bytes: bytes


@dataclass(frozen=True, slots=True)
class _ArtifactDescriptor:
    bucket: str
    object_key: str
    presigned_url: str
    ttl_seconds: int


class ProcessReportUsecase:
    def __init__(
        self,
        uow: AbstractUnitOfWork,
        company_metrics: CompanyMetricsPort,
        object_storage: ObjectStoragePort,
        chart_builder: ChartBuilderPort,
        summarizer: SummarizerPort,
        settings: AppSettings,
    ):
        self.uow = uow
        self.company_metrics = company_metrics
        self.object_storage = object_storage
        self.chart_builder = chart_builder
        self.summarizer = summarizer
        self.settings = settings

    async def execute(self, report_id: int) -> None:
        ctx = await self._start_processing(report_id)
        try:
            bundle = await self._generate_artifact(ctx)
            descriptor = await self._persist_artifact(report_id, bundle.pdf_bytes)
        except Exception as exc:
            await self._mark_failed(report_id, exc)
            raise
        await self._finalize_success(report_id, ctx, bundle, descriptor)

    async def _start_processing(self, report_id: int) -> _ReportContext:
        async with self.uow as uow:
            report = await self._require_report(uow, report_id)
            report.mark_processing()
            await uow.commit()
            return _ReportContext(
                companies=list(report.companies),
                user_id=str(report.user_id),
            )

    async def _generate_artifact(self, ctx: _ReportContext) -> _ArtifactBundle:
        metrics = await self._fetch_metrics(ctx.companies)
        summary = await self.summarizer.summarize(metrics)
        pdf_bytes = self.chart_builder.build_pdf(metrics, summary_text=summary)
        return _ArtifactBundle(metrics=metrics, summary=summary, pdf_bytes=pdf_bytes)

    async def _fetch_metrics(self, companies: list[str]) -> list[dict[str, Any]]:
        return await asyncio.gather(
            *(
                self.company_metrics.fetch_metrics(
                    ticker, self.settings.REPORT_HISTORY_YEARS
                )
                for ticker in companies
            )
        )

    async def _persist_artifact(
        self, report_id: int, pdf_bytes: bytes
    ) -> _ArtifactDescriptor:
        object_key = f"reports/{report_id}/report.pdf"
        await self.object_storage.upload_bytes(
            object_key=object_key,
            data=pdf_bytes,
            content_type="application/pdf",
        )
        url = await self.object_storage.presigned_get(
            object_key=object_key,
            ttl_seconds=self.settings.MINIO_PRESIGNED_TTL_SECONDS,
        )
        return _ArtifactDescriptor(
            bucket=self.settings.MINIO_BUCKET,
            object_key=object_key,
            presigned_url=url,
            ttl_seconds=self.settings.MINIO_PRESIGNED_TTL_SECONDS,
        )

    async def _finalize_success(
        self,
        report_id: int,
        ctx: _ReportContext,
        bundle: _ArtifactBundle,
        descriptor: _ArtifactDescriptor,
    ) -> None:
        artifact = _serialize_artifact(descriptor)
        payload = {
            "companies": bundle.metrics,
            "summary": bundle.summary,
            "artifact": artifact,
        }
        async with self.uow as uow:
            report = await self._require_report(uow, report_id)
            report.mark_completed(data=payload)
            await self._emit_notification_events(uow, report_id, ctx, bundle, artifact)
            await uow.commit()

    async def _mark_failed(self, report_id: int, exc: Exception) -> None:
        logger.exception("Failed to process report %s", report_id)
        async with self.uow as uow:
            report = await uow.reports_repo.get(report_id)
            if report is None:
                return
            report.mark_failed(error=str(exc))
            await uow.commit()

    async def _emit_notification_events(
        self,
        uow: AbstractUnitOfWork,
        report_id: int,
        ctx: _ReportContext,
        bundle: _ArtifactBundle,
        artifact: dict[str, Any],
    ) -> None:
        occurred_at = datetime.now(timezone.utc).isoformat()
        for channel in NOTIFICATION_CHANNELS:
            event = _build_notification_event(
                report_id=report_id,
                channel=channel,
                ctx=ctx,
                summary=bundle.summary,
                artifact=artifact,
                occurred_at=occurred_at,
            )
            await uow.outbox_repo.add(event)

    @staticmethod
    async def _require_report(
        uow: AbstractUnitOfWork, report_id: int
    ) -> Report:
        report = await uow.reports_repo.get(report_id)
        if report is None:
            raise ReportNotFound(f"Report {report_id} not found")
        return report


def _serialize_artifact(descriptor: _ArtifactDescriptor) -> dict[str, Any]:
    return {
        "minio_bucket": descriptor.bucket,
        "minio_key": descriptor.object_key,
        "presigned_url": descriptor.presigned_url,
        "ttl_seconds": descriptor.ttl_seconds,
    }


def _build_notification_event(
    report_id: int,
    channel: str,
    ctx: _ReportContext,
    summary: str,
    artifact: dict[str, Any],
    occurred_at: str,
) -> OutboxEvent:
    # event_type doubles as routing key (publisher uses it directly).
    # Suffix ".<channel>" steers the message to the channel's queue
    # via topic-exchange bindings (report.*.<channel>).
    return OutboxEvent.create(
        aggregate_type=AGGREGATE_TYPE,
        aggregate_id=str(report_id),
        event_type=f"{EVENT_TYPE_COMPLETED}.{channel}",
        payload={
            "event_type": EVENT_TYPE_COMPLETED,
            "channel": channel,
            "occurred_at": occurred_at,
            "report_id": report_id,
            "user_id": ctx.user_id,
            "companies": ctx.companies,
            "summary": summary,
            "artifact": artifact,
        },
    )
