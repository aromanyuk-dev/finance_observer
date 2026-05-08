import json
import logging
from typing import Any, Optional

import httpx
from redis.asyncio import Redis

from reports.config.config import AppSettings
from reports.domain.exceptions import SecEdgarError, TickerNotFound
from reports.ports.company_metrics import CompanyMetricsPort

logger = logging.getLogger(__name__)

REVENUE_CONCEPTS = ("Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax")
COST_CONCEPTS = ("CostOfRevenue", "CostOfGoodsAndServicesSold")
NET_INCOME_CONCEPTS = ("NetIncomeLoss",)

TICKER_CACHE_KEY = "sec:tickers:v1"
TICKER_CACHE_TTL_SECONDS = 60 * 60 * 24


class SecEdgarClient(CompanyMetricsPort):
    def __init__(self, settings: AppSettings, redis: Redis):
        self._settings = settings
        self._redis = redis
        self._headers = {
            "User-Agent": settings.SEC_USER_AGENT,
            "Accept": "application/json",
        }

    async def fetch_metrics(self, ticker: str, history_years: int) -> dict[str, Any]:
        cik = await self._resolve_cik(ticker)
        facts = await self._fetch_company_facts(cik)
        us_gaap = facts.get("facts", {}).get("us-gaap", {})
        return {
            "ticker": ticker.upper(),
            "cik": cik,
            "company_name": facts.get("entityName"),
            "revenue": _extract_yearly(us_gaap, REVENUE_CONCEPTS, history_years),
            "cost": _extract_yearly(us_gaap, COST_CONCEPTS, history_years),
            "net_income": _extract_yearly(us_gaap, NET_INCOME_CONCEPTS, history_years),
        }

    async def _resolve_cik(self, ticker: str) -> int:
        index = await self._load_ticker_index()
        cik = index.get(ticker.upper())
        if cik is None:
            raise TickerNotFound(f"Ticker {ticker} not found in SEC index")
        return cik

    async def _load_ticker_index(self) -> dict[str, int]:
        cached = await self._redis.get(TICKER_CACHE_KEY)
        if cached is not None:
            return json.loads(cached)

        payload = await self._http_get_json(self._settings.SEC_TICKERS_URL)
        index = {
            entry["ticker"].upper(): int(entry["cik_str"])
            for entry in payload.values()
        }
        await self._redis.set(
            TICKER_CACHE_KEY, json.dumps(index), ex=TICKER_CACHE_TTL_SECONDS
        )
        return index

    async def _fetch_company_facts(self, cik: int) -> dict[str, Any]:
        url = self._settings.SEC_COMPANY_FACTS_URL.format(cik=cik)
        async with httpx.AsyncClient(timeout=30.0, headers=self._headers) as client:
            response = await client.get(url)
            if response.status_code == 404:
                raise SecEdgarError(f"Company facts not found for CIK {cik}")
            response.raise_for_status()
            return response.json()

    async def _http_get_json(self, url: str) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=30.0, headers=self._headers) as client:
            response = await client.get(url)
            response.raise_for_status()
            return response.json()


def _extract_yearly(
    us_gaap: dict[str, Any],
    concepts: tuple[str, ...],
    history_years: int,
) -> Optional[list[dict[str, Any]]]:
    # Companies migrate between us-gaap concepts over time (e.g. AAPL/MSFT
    # switched from "Revenues" to "RevenueFromContractWithCustomerExcludingAssessedTax"
    # with ASC 606 adoption). Merge entries from all concepts and dedupe by
    # fiscal year, preferring the latest publication (max `end`) — that
    # naturally picks the newer concept after a transition.
    by_fy: dict[int, dict[str, Any]] = {}
    for concept in concepts:
        block = us_gaap.get(concept)
        if not block:
            continue
        for entry in block.get("units", {}).get("USD", []):
            if entry.get("fp") != "FY" or entry.get("form") != "10-K":
                continue
            fy = entry.get("fy")
            end = entry.get("end")
            value = entry.get("val")
            if fy is None or end is None or value is None:
                continue
            item = {
                "fy": fy,
                "end": end,
                "value": value,
                "form": entry.get("form"),
                "concept": concept,
            }
            current = by_fy.get(fy)
            if current is None or item["end"] > current["end"]:
                by_fy[fy] = item

    if not by_fy:
        return None
    annual = sorted(by_fy.values(), key=lambda item: item["fy"])
    return annual[-history_years:]
