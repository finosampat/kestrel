"""Provider-independent market data protocols and DTOs (Alpaca / Polygon compatible)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Protocol

SUPPORTED_TIMEFRAMES = ("1m", "5m", "15m", "1h", "4h", "1d", "1w")

CORE_SIMULATED_TICKERS = ("AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA")


@dataclass(frozen=True)
class CandleDTO:
    ticker: str
    timeframe: str
    timestamp: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: int
    vwap: Decimal
    source_code: str
    is_simulated: bool


@dataclass(frozen=True)
class QuoteDTO:
    ticker: str
    bid: Decimal
    ask: Decimal
    last_price: Decimal
    prev_close: Decimal
    change_pct: Decimal
    volume: int
    quoted_at: datetime
    source_code: str
    is_simulated: bool


@dataclass(frozen=True)
class ProviderHealthDTO:
    source_code: str
    source_name: str
    provider_type: str
    is_simulated: bool
    status: str  # healthy | degraded | unavailable
    latency_ms: int
    error_message: str | None = None


class MarketDataProvider(Protocol):
    source_code: str
    source_name: str
    provider_type: str
    is_simulated: bool

    async def fetch_bars(
        self,
        symbol: str,
        timeframe: str,
        limit: int = 200,
    ) -> list[CandleDTO]: ...

    async def fetch_quote(self, symbol: str) -> QuoteDTO: ...

    async def health_check(self) -> ProviderHealthDTO: ...
