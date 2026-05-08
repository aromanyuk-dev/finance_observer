import uuid

from reports.schemas.reports import ReportResponse
from reports.usecase.unit_of_work import AbstractUnitOfWork


class ListReportsUsecase:
    def __init__(self, uow: AbstractUnitOfWork):
        self.uow = uow

    async def execute(
        self, user_id: uuid.UUID, limit: int, offset: int
    ) -> list[ReportResponse]:
        async with self.uow as uow:
            reports = await uow.reports_repo.list_for_user(
                user_id=user_id, limit=limit, offset=offset
            )
            return [ReportResponse.from_domain(r) for r in reports]
