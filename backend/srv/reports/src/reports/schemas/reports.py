import datetime
import uuid
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from reports.domain.report_status import ReportStatus
from reports.domain.report_type import ReportType
from reports.domain.reports.report import Report


class ReportCreate(BaseModel):
    user_id: uuid.UUID
    companies: list[str] = Field(min_length=2, max_length=2)

    @field_validator("companies")
    @classmethod
    def _validate_companies(cls, value: list[str]) -> list[str]:
        cleaned = [t.strip().upper() for t in value if t and t.strip()]
        if len(cleaned) != 2:
            raise ValueError("companies must contain exactly two non-empty tickers")
        if cleaned[0] == cleaned[1]:
            raise ValueError("companies must be two distinct tickers")
        return cleaned


class ReportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: uuid.UUID
    report_type: ReportType
    companies: list[str]
    status: ReportStatus
    data: Optional[dict[str, Any]] = None
    created_at: datetime.datetime
    updated_at: datetime.datetime

    @classmethod
    def from_domain(cls, report: Report) -> "ReportResponse":
        return cls(
            id=report.id,
            user_id=report.user_id,
            report_type=report.report_type,
            companies=report.companies,
            status=report.status,
            data=report.data,
            created_at=report.created_at,
            updated_at=report.updated_at,
        )
