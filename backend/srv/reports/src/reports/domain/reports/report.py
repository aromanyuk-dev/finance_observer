import datetime
import uuid
from typing import Any, Optional

from reports.domain.report_status import ReportStatus
from reports.domain.report_type import ReportType


class Report:
    def __init__(
        self,
        user_id: uuid.UUID,
        report_type: ReportType,
        companies: list[str],
        status: ReportStatus,
        id: Optional[int] = None,
        data: Optional[dict[str, Any]] = None,
        created_at: Optional[datetime.datetime] = None,
        updated_at: Optional[datetime.datetime] = None,
    ):
        self.id = id
        self.user_id = user_id
        self.report_type = report_type
        self.companies = companies
        self.status = status
        self.data = data
        self.created_at = created_at
        self.updated_at = updated_at

    @classmethod
    def create(
        cls,
        user_id: uuid.UUID,
        companies: list[str],
        report_type: ReportType = ReportType.COMPARISON,
    ) -> "Report":
        return cls(
            user_id=user_id,
            report_type=report_type,
            companies=companies,
            status=ReportStatus.PENDING,
        )

    def mark_processing(self) -> None:
        self.status = ReportStatus.PROCESSING

    def mark_completed(self, data: Optional[dict[str, Any]] = None) -> None:
        self.status = ReportStatus.COMPLETED
        if data is not None:
            self.data = data

    def mark_failed(self, error: Optional[str] = None) -> None:
        self.status = ReportStatus.FAILED
        if error is not None:
            self.data = {"error": error}
