from abc import ABC, abstractmethod

from reports.ports.outbox_repo import OutboxRepoPort
from reports.ports.reports_repo import ReportsRepoPort


class AbstractUnitOfWork(ABC):
    reports_repo: ReportsRepoPort
    outbox_repo: OutboxRepoPort

    async def __aenter__(self) -> "AbstractUnitOfWork":
        return self

    async def __aexit__(self, *args):
        await self.rollback()

    @abstractmethod
    async def commit(self): ...

    @abstractmethod
    async def rollback(self): ...
