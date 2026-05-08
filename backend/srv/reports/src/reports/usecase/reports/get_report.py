from reports.domain.exceptions import ReportNotFound
from reports.schemas.reports import ReportResponse
from reports.usecase.unit_of_work import AbstractUnitOfWork


class GetReportUsecase:
    def __init__(self, uow: AbstractUnitOfWork):
        self.uow = uow

    async def execute(self, report_id: int) -> ReportResponse:
        async with self.uow as uow:
            report = await uow.reports_repo.get(report_id)
            if report is None:
                raise ReportNotFound(f"Report {report_id} not found")
            return ReportResponse.from_domain(report)
