from sqlalchemy import (
    BigInteger,
    Column,
    DateTime,
    Enum,
    Integer,
    String,
    Table,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import registry

from reports.domain.outbox.outbox_event import OutboxEvent
from reports.domain.report_status import ReportStatus
from reports.domain.report_type import ReportType
from reports.domain.reports.report import Report

mapper_registry = registry()
metadata = mapper_registry.metadata

reports = Table(
    "reports",
    metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    Column("user_id", UUID(as_uuid=True), nullable=False, index=True),
    Column(
        "report_type",
        Enum(
            ReportType,
            name="report_type",
            native_enum=False,
            length=32,
            values_callable=lambda enum: [member.value for member in enum],
        ),
        nullable=False,
    ),
    Column("companies", JSONB, nullable=False),
    Column(
        "status",
        Enum(
            ReportStatus,
            name="report_status",
            native_enum=False,
            length=32,
            values_callable=lambda enum: [member.value for member in enum],
        ),
        nullable=False,
    ),
    Column("data", JSONB, nullable=True),
    Column(
        "created_at",
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    ),
    Column(
        "updated_at",
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    ),
)


outbox_events = Table(
    "outbox_events",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("aggregate_type", String(64), nullable=False),
    Column("aggregate_id", String(128), nullable=False),
    Column("event_type", String(128), nullable=False),
    Column("payload", JSONB, nullable=False),
    Column(
        "created_at",
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    ),
    Column("processed_at", DateTime(timezone=True), nullable=True),
    Column("retry_count", Integer, nullable=False, server_default="0"),
    Column("last_error", Text, nullable=True),
)


_mappers_started = False


def start_mappers() -> None:
    global _mappers_started
    if _mappers_started:
        return
    mapper_registry.map_imperatively(Report, reports, eager_defaults=True)
    mapper_registry.map_imperatively(OutboxEvent, outbox_events, eager_defaults=True)
    _mappers_started = True
