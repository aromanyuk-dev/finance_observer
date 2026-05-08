from abc import ABC, abstractmethod
from typing import Any


class CompanyMetricsPort(ABC):
    @abstractmethod
    async def fetch_metrics(
        self, ticker: str, history_years: int
    ) -> dict[str, Any]: ...
