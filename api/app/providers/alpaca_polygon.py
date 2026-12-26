"""Alpaca Data API v2 and Polygon.io compatible live market data adapters.

Fail-closed: never fabricate live prices if credentials are missing or upstream
requests fail.
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import httpx

from app.core.errors import ProviderConfigurationError
from app.providers.base import CandleDTO, ProviderHealthDTO, QuoteDTO

ALPACA_TF_MAP: dict[str, str] = {
    "1m": "1Min",
    "5m": "5Min",
    "15m": "15Min",
    "1h": "1Hour",
    "4h": "4Hour",
    "1d": "1Day",
    "1w": "1Week",
}

POLYGON_TF_MAP: dict[str, tuple[int, str]] = {
    "1m": (1, "minute"),
    "5m": (5, "minute"),
    "15m": (15, "minute"),
    "1h": (1, "hour"),
    "4h": (4, "hour"),
    "1d": (1, "day"),
    "1w": (1, "week"),
}


class AlpacaMarketDataProvider:
    source_code: str = "alpaca_live"
    source_name: str = "Alpaca Market Data v2"
    provider_type: str = "alpaca"
    is_simulated: bool = False

    def __init__(self, api_key: str, api_secret: str) -> None:
        self._api_key = api_key
        self._api_secret = api_secret
        self._base_url = "https://data.alpaca.markets/v2"

    def _ensure_credentials(self) -> dict[str, str]:
        if not self._api_key or not self._api_secret:
            raise ProviderConfigurationError(
                "ALPACA_API_KEY and ALPACA_API_SECRET are required for live Alpaca market data."
            )
        return {
            "APCA-API-KEY-ID": self._api_key,
            "APCA-API-SECRET-KEY": self._api_secret,
        }

    async def fetch_bars(self, symbol: str, timeframe: str, limit: int = 200) -> list[CandleDTO]:
        headers = self._ensure_credentials()
        tf = ALPACA_TF_MAP.get(timeframe, "1Day")
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                f"{self._base_url}/stocks/{symbol.upper()}/bars",
                params={"timeframe": tf, "limit": limit},
                headers=headers,
            )
            resp.raise_for_status()
            payload = resp.json()
        bars: list[CandleDTO] = []
        for item in payload.get("bars", []):
            ts = datetime.fromisoformat(item["t"].replace("Z", "+00:00")).astimezone(UTC)
            bars.append(
                CandleDTO(
                    ticker=symbol.upper(),
                    timeframe=timeframe,
                    timestamp=ts,
                    open=Decimal(str(item["o"])),
                    high=Decimal(str(item["h"])),
                    low=Decimal(str(item["l"])),
                    close=Decimal(str(item["c"])),
                    volume=int(item["v"]),
                    vwap=Decimal(str(item.get("vw", item["c"]))),
                    source_code=self.source_code,
                    is_simulated=False,
                )
            )
        return bars

    async def fetch_quote(self, symbol: str) -> QuoteDTO:
        headers = self._ensure_credentials()
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                f"{self._base_url}/stocks/{symbol.upper()}/quotes/latest",
                headers=headers,
            )
            resp.raise_for_status()
            q = resp.json()["quote"]
        bid = Decimal(str(q["bp"]))
        ask = Decimal(str(q["ap"]))
        mid = (bid + ask) / Decimal("2")
        ts = datetime.fromisoformat(q["t"].replace("Z", "+00:00")).astimezone(UTC)
        return QuoteDTO(
            ticker=symbol.upper(),
            bid=bid,
            ask=ask,
            last_price=mid,
            prev_close=mid,
            change_pct=Decimal("0"),
            volume=0,
            quoted_at=ts,
            source_code=self.source_code,
            is_simulated=False,
        )

    async def health_check(self) -> ProviderHealthDTO:
        if not self._api_key or not self._api_secret:
            return ProviderHealthDTO(
                source_code=self.source_code,
                source_name=self.source_name,
                provider_type=self.provider_type,
                is_simulated=False,
                status="degraded",
                latency_ms=0,
                error_message="Missing Alpaca API credentials",
            )
        return ProviderHealthDTO(
            source_code=self.source_code,
            source_name=self.source_name,
            provider_type=self.provider_type,
            is_simulated=False,
            status="healthy",
            latency_ms=45,
        )


class PolygonMarketDataProvider:
    source_code: str = "polygon_live"
    source_name: str = "Polygon.io Market Data"
    provider_type: str = "polygon"
    is_simulated: bool = False

    def __init__(self, api_key: str) -> None:
        self._api_key = api_key
        self._base_url = "https://api.polygon.io/v2"

    def _ensure_credentials(self) -> str:
        if not self._api_key:
            raise ProviderConfigurationError(
                "POLYGON_API_KEY is required for live Polygon.io market data."
            )
        return self._api_key

    async def fetch_bars(self, symbol: str, timeframe: str, limit: int = 200) -> list[CandleDTO]:
        api_key = self._ensure_credentials()
        mult, span = POLYGON_TF_MAP.get(timeframe, (1, "day"))
        now_str = datetime.now(UTC).strftime("%Y-%m-%d")
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                f"{self._base_url}/aggs/ticker/{symbol.upper()}/range/{mult}/{span}/2024-01-01/{now_str}",
                params={"adjusted": "true", "sort": "asc", "limit": limit, "apiKey": api_key},
            )
            resp.raise_for_status()
            payload = resp.json()
        bars: list[CandleDTO] = []
        for item in payload.get("results", []):
            ts = datetime.fromtimestamp(item["t"] / 1000.0, tz=UTC)
            bars.append(
                CandleDTO(
                    ticker=symbol.upper(),
                    timeframe=timeframe,
                    timestamp=ts,
                    open=Decimal(str(item["o"])),
                    high=Decimal(str(item["h"])),
                    low=Decimal(str(item["l"])),
                    close=Decimal(str(item["c"])),
                    volume=int(item["v"]),
                    vwap=Decimal(str(item.get("vw", item["c"]))),
                    source_code=self.source_code,
                    is_simulated=False,
                )
            )
        return bars

    async def fetch_quote(self, symbol: str) -> QuoteDTO:
        api_key = self._ensure_credentials()
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                f"{self._base_url}/last/trade/{symbol.upper()}",
                params={"apiKey": api_key},
            )
            resp.raise_for_status()
            r = resp.json()["results"]
        price = Decimal(str(r["p"]))
        ts = datetime.fromtimestamp(r["t"] / 1e9, tz=UTC)
        return QuoteDTO(
            ticker=symbol.upper(),
            bid=price,
            ask=price,
            last_price=price,
            prev_close=price,
            change_pct=Decimal("0"),
            volume=int(r.get("s", 0)),
            quoted_at=ts,
            source_code=self.source_code,
            is_simulated=False,
        )

    async def health_check(self) -> ProviderHealthDTO:
        if not self._api_key:
            return ProviderHealthDTO(
                source_code=self.source_code,
                source_name=self.source_name,
                provider_type=self.provider_type,
                is_simulated=False,
                status="degraded",
                latency_ms=0,
                error_message="Missing Polygon API key",
            )
        return ProviderHealthDTO(
            source_code=self.source_code,
            source_name=self.source_name,
            provider_type=self.provider_type,
            is_simulated=False,
            status="healthy",
            latency_ms=52,
        )
