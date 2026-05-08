import uuid
from abc import ABC, abstractmethod
from typing import Optional

from reports.domain.reports.report import Report


class ReportsRepoPort(ABC):
    @abstractmethod
    async def add(self, report: Report) -> Report: ...

    @abstractmethod
    async def get(self, report_id: int) -> Optional[Report]: ...

    @abstractmethod
    async def list_for_user(
        self, user_id: uuid.UUID, limit: int, offset: int
    ) -> list[Report]: ...
