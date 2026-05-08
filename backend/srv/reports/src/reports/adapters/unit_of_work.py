from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from reports.adapters.outbox_repo import SQLAlchemyOutboxRepo
from reports.adapters.report_repo import SQLAlchemyReportsRepo
from reports.usecase.unit_of_work import AbstractUnitOfWork


class SQLAlchemyUnitOfWork(AbstractUnitOfWork):
    def __init__(self, async_session_factory: async_sessionmaker[AsyncSession]):
        self.async_session_factory = async_session_factory

    async def __aenter__(self):
        self.session = self.async_session_factory()
        self.reports_repo = SQLAlchemyReportsRepo(self.session)
        self.outbox_repo = SQLAlchemyOutboxRepo(self.session)
        return await super().__aenter__()

    async def __aexit__(self, *args):
        await super().__aexit__(*args)
        await self.session.close()

    async def commit(self):
        await self.session.commit()

    async def rollback(self):
        await self.session.rollback()
