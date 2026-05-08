import uuid
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from reports.domain.reports.report import Report
from reports.ports.reports_repo import ReportsRepoPort


class SQLAlchemyReportsRepo(ReportsRepoPort):
    def __init__(self, session: AsyncSession):
        self.session = session

    async def add(self, report: Report) -> Report:
        self.session.add(report)
        await self.session.flush()
        return report

    async def get(self, report_id: int) -> Optional[Report]:
        return await self.session.get(Report, report_id)

    async def list_for_user(
        self, user_id: uuid.UUID, limit: int, offset: int
    ) -> list[Report]:
        result = await self.session.execute(
            select(Report)
            .where(Report.user_id == user_id)
            .order_by(Report.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all())
