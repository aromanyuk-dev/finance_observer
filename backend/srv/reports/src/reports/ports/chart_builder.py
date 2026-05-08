from abc import ABC, abstractmethod
from typing import Any, Optional


class ChartBuilderPort(ABC):
    @abstractmethod
    def build_pdf(
        self,
        companies_metrics: list[dict[str, Any]],
        summary_text: Optional[str] = None,
    ) -> bytes: ...
