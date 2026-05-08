from typing import Callable

from reports.domain.report_type import ReportType
from reports.domain.reports.report import Report
from reports.schemas.reports import ReportCreate, ReportResponse
from reports.usecase.unit_of_work import AbstractUnitOfWork


class CreateReportUsecase:
    def __init__(
        self,
        uow: AbstractUnitOfWork,
        enqueue_processing: Callable[[int], None],
    ):
        self.uow = uow
        self.enqueue_processing = enqueue_processing

    async def execute(self, data: ReportCreate) -> ReportResponse:
        async with self.uow as uow:
            report = Report.create(
                user_id=data.user_id,
                companies=[t.upper() for t in data.companies],
                report_type=ReportType.COMPARISON,
            )
            report = await uow.reports_repo.add(report)
            await uow.commit()
            self.enqueue_processing(report.id)
            return ReportResponse.from_domain(report)
