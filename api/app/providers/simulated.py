"""Deterministic simulated market data provider.

Generates reproducible OHLCV bars and quotes using SHA-256 seeded PRNGs per
(ticker, timeframe). All outputs are explicitly flagged with `is_simulated=True`
and `source_code="simulated_deterministic"`. Never mixed with live data.
"""

from __future__ import annotations

import hashlib
import math
import random
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.providers.base import (
    SUPPORTED_TIMEFRAMES,
    CandleDTO,
    ProviderHealthDTO,
    QuoteDTO,
)

# Realistic anchor prices for the 7 seeded core tickers
BASE_PRICES: dict[str, float] = {
    "AAPL": 228.50,
    "MSFT": 424.00,
    "NVDA": 136.50,
    "AMZN": 208.00,
    "GOOGL": 178.50,
    "META": 585.00,
    "TSLA": 342.00,
}

BASE_VOLUMES: dict[str, int] = {
    "AAPL": 48_000_000,
    "MSFT": 22_000_000,
    "NVDA": 64_000_000,
    "AMZN": 36_000_000,
    "GOOGL": 25_000_000,
    "META": 15_000_000,
    "TSLA": 78_000_000,
}

TIMEFRAME_DELTA: dict[str, timedelta] = {
    "1m": timedelta(minutes=1),
    "5m": timedelta(minutes=5),
    "15m": timedelta(minutes=15),
    "1h": timedelta(hours=1),
    "4h": timedelta(hours=4),
    "1d": timedelta(days=1),
    "1w": timedelta(weeks=1),
}

TIMEFRAME_VOL_SCALE: dict[str, float] = {
    "1m": 0.0018,
    "5m": 0.0035,
    "15m": 0.0055,
    "1h": 0.0095,
    "4h": 0.0155,
    "1d": 0.0210,
    "1w": 0.0420,
}

# Fixed deterministic anchor date in UTC so generated series are 100% reproducible
ANCHOR_UTC = datetime(2026, 12, 24, 21, 0, 0, tzinfo=UTC)


def _seed_for(ticker: str, timeframe: str) -> int:
    digest = hashlib.sha256(f"kestrel:sim:v1:{ticker.upper()}:{timeframe}".encode()).hexdigest()
    return int(digest[:16], 16)


def _base_price_for(ticker: str) -> float:
    t = ticker.upper()
    if t in BASE_PRICES:
        return BASE_PRICES[t]
    h = int(hashlib.sha256(f"price:{t}".encode()).hexdigest()[:8], 16)
    return round(45.0 + (h % 450) + ((h % 97) / 100.0), 2)


def _base_volume_for(ticker: str) -> int:
    t = ticker.upper()
    if t in BASE_VOLUMES:
        return BASE_VOLUMES[t]
    h = int(hashlib.sha256(f"vol:{t}".encode()).hexdigest()[:8], 16)
    return 2_000_000 + (h % 18_000_000)


def _round4(val: float) -> Decimal:
    return Decimal(f"{max(val, 0.01):.4f}")


class DeterministicSimulatedProvider:
    source_code: str = "simulated_deterministic"
    source_name: str = "KESTREL Deterministic Simulator"
    provider_type: str = "simulated"
    is_simulated: bool = True

    def generate_bars_sync(self, symbol: str, timeframe: str, limit: int = 200) -> list[CandleDTO]:
        tf = timeframe if timeframe in SUPPORTED_TIMEFRAMES else "1d"
        ticker = symbol.upper()
        count = max(30, min(limit, 500))
        rng = random.Random(_seed_for(ticker, tf))

        delta = TIMEFRAME_DELTA[tf]
        vol_scale = TIMEFRAME_VOL_SCALE[tf]
        base_price = _base_price_for(ticker)
        base_vol = _base_volume_for(ticker)

        # Build UTC timestamps ending at ANCHOR_UTC (skipping weekends for 1d)
        timestamps: list[datetime] = []
        cursor = ANCHOR_UTC
        while len(timestamps) < count:
            if tf == "1d" and cursor.weekday() >= 5:
                cursor -= delta
                continue
            timestamps.append(cursor)
            cursor -= delta
        timestamps.reverse()

        # Simulate regime-switching OHLCV with natural pattern occurrences
        price = base_price * (0.86 + rng.random() * 0.14)
        bars: list[CandleDTO] = []
        regime_phase = rng.uniform(0, 2 * math.pi)

        for idx, ts in enumerate(timestamps):
            # Slow cyclical trend + volatility clustering
            trend = 0.0008 * math.sin(regime_phase + idx / 18.0)
            vol_mult = 1.0 + 0.45 * abs(math.sin(idx / 11.0 + regime_phase))
            sigma = vol_scale * vol_mult

            gap = rng.gauss(0.0, sigma * 0.25)
            open_p = max(1.0, price * (1.0 + gap))
            body_ret = rng.gauss(trend, sigma)
            close_p = max(1.0, open_p * (1.0 + body_ret))

            upper_wick = abs(rng.gauss(0.0, sigma * 0.55)) * max(open_p, close_p)
            lower_wick = abs(rng.gauss(0.0, sigma * 0.55)) * min(open_p, close_p)

            # Periodically create crisp deterministic reversal/indecision candle shapes
            mod = idx % 29
            if mod == 7:  # Hammer-like lower wick
                close_p = open_p * (1.0 + sigma * 0.25)
                lower_wick = abs(close_p - open_p) * 2.8 + open_p * sigma * 0.7
                upper_wick = abs(close_p - open_p) * 0.15
            elif mod == 15:  # Doji-like indecision
                close_p = open_p * (1.0 + rng.uniform(-0.0003, 0.0003))
                upper_wick = open_p * sigma * 0.9
                lower_wick = open_p * sigma * 0.9
            elif mod == 22:  # Shooting Star-like upper wick
                close_p = open_p * (1.0 - sigma * 0.22)
                upper_wick = abs(open_p - close_p) * 2.8 + open_p * sigma * 0.7
                lower_wick = abs(open_p - close_p) * 0.15

            high_p = max(open_p, close_p) + upper_wick
            low_p = max(0.01, min(open_p, close_p) - lower_wick)
            vwap_p = (high_p + low_p + close_p) / 3.0

            tf_vol_divisor = {
                "1m": 390,
                "5m": 78,
                "15m": 26,
                "1h": 6.5,
                "4h": 2.0,
                "1d": 1.0,
                "1w": 0.2,
            }[tf]
            vol_shock = 1.0 + min(2.2, abs(body_ret) / max(vol_scale, 1e-6) * 0.65)
            volume = max(1_000, int((base_vol / tf_vol_divisor) * vol_shock * rng.uniform(0.7, 1.35)))

            bars.append(
                CandleDTO(
                    ticker=ticker,
                    timeframe=tf,
                    timestamp=ts,
                    open=_round4(open_p),
                    high=_round4(high_p),
                    low=_round4(low_p),
                    close=_round4(close_p),
                    volume=volume,
                    vwap=_round4(vwap_p),
                    source_code=self.source_code,
                    is_simulated=True,
                )
            )
            price = close_p

        return bars

    async def fetch_bars(
        self,
        symbol: str,
        timeframe: str,
        limit: int = 200,
    ) -> list[CandleDTO]:
        return self.generate_bars_sync(symbol=symbol, timeframe=timeframe, limit=limit)

    async def fetch_quote(self, symbol: str) -> QuoteDTO:
        bars = self.generate_bars_sync(symbol=symbol, timeframe="1d", limit=30)
        latest = bars[-1]
        prev = bars[-2] if len(bars) >= 2 else latest
        last_f = float(latest.close)
        prev_f = float(prev.close)
        spread = max(0.01, round(last_f * 0.0002, 4))
        change_pct = ((last_f - prev_f) / prev_f * 100.0) if prev_f else 0.0
        return QuoteDTO(
            ticker=symbol.upper(),
            bid=_round4(last_f - spread),
            ask=_round4(last_f + spread),
            last_price=latest.close,
            prev_close=prev.close,
            change_pct=Decimal(f"{change_pct:.4f}"),
            volume=latest.volume,
            quoted_at=latest.timestamp,
            source_code=self.source_code,
            is_simulated=True,
        )

    async def health_check(self) -> ProviderHealthDTO:
        return ProviderHealthDTO(
            source_code=self.source_code,
            source_name=self.source_name,
            provider_type=self.provider_type,
            is_simulated=True,
            status="healthy",
            latency_ms=4,
            error_message=None,
        )
