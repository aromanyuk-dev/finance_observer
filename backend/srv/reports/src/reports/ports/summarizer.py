from abc import ABC, abstractmethod
from typing import Any


class SummarizerPort(ABC):
    @abstractmethod
    async def summarize(self, companies_metrics: list[dict[str, Any]]) -> str: ...
