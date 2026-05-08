import json
import logging
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from reports.config.config import AppSettings
from reports.ports.summarizer import SummarizerPort

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are a financial analyst. Given multi-year metrics for several public "
    "companies (revenue, cost, net income — annual 10-K filings), write a short "
    "comparative summary (around 150 words). Highlight notable trends, leaders "
    "and laggards, and any anomaly. Use plain English, no markdown."
)


class GeminiSummarizer(SummarizerPort):
    def __init__(self, settings: AppSettings):
        self._settings = settings
        self._llm = ChatGoogleGenerativeAI(
            model=settings.GEMINI_MODEL,
            google_api_key=settings.GEMINI_API_KEY,
            temperature=settings.GEMINI_TEMPERATURE,
        )

    async def summarize(self, companies_metrics: list[dict[str, Any]]) -> str:
        if not self._settings.GEMINI_API_KEY:
            logger.warning("GEMINI_API_KEY is not set; returning placeholder summary")
            return "AI summary is unavailable (Gemini API key is not configured)."

        compact = _to_compact_payload(companies_metrics)
        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=json.dumps(compact, ensure_ascii=False)),
        ]
        try:
            response = await self._llm.ainvoke(messages)
        except Exception:
            logger.exception("Gemini summarization failed")
            return "AI summary could not be generated due to an upstream error."
        content = response.content
        if isinstance(content, list):
            content = " ".join(
                part if isinstance(part, str) else part.get("text", "")
                for part in content
            )
        return str(content).strip()


def _to_compact_payload(
    companies_metrics: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    compact: list[dict[str, Any]] = []
    for company in companies_metrics:
        compact.append(
            {
                "ticker": company.get("ticker"),
                "company_name": company.get("company_name"),
                "revenue": _slim(company.get("revenue")),
                "cost": _slim(company.get("cost")),
                "net_income": _slim(company.get("net_income")),
            }
        )
    return compact


def _slim(series: Any) -> list[dict[str, Any]]:
    if not series:
        return []
    return [
        {"fy": entry.get("fy"), "value": entry.get("value")}
        for entry in series
        if entry.get("fy") is not None and entry.get("value") is not None
    ]
