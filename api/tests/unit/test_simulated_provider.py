import pytest

from app.providers.base import CORE_SIMULATED_TICKERS, SUPPORTED_TIMEFRAMES
from app.providers.simulated import DeterministicSimulatedProvider


@pytest.mark.asyncio
async def test_simulated_provider_is_deterministic_and_valid():
    provider = DeterministicSimulatedProvider()
    bars_a = await provider.fetch_bars("AAPL", "1d", limit=100)
    bars_b = await provider.fetch_bars("AAPL", "1d", limit=100)

    assert len(bars_a) == 100
    assert bars_a == bars_b

    timestamps = [b.timestamp for b in bars_a]
    assert len(timestamps) == len(set(timestamps)), "No duplicate timestamps"
    assert timestamps == sorted(timestamps), "Strictly chronological UTC timestamps"

    for b in bars_a:
        assert b.is_simulated is True
        assert b.source_code == "simulated_deterministic"
        assert b.low <= min(b.open, b.close)
        assert b.high >= max(b.open, b.close)
        assert b.volume > 0


@pytest.mark.asyncio
async def test_all_core_tickers_and_timeframes():
    provider = DeterministicSimulatedProvider()
    for ticker in CORE_SIMULATED_TICKERS:
        quote = await provider.fetch_quote(ticker)
        assert quote.is_simulated is True
        assert quote.bid <= quote.last_price <= quote.ask

    for tf in SUPPORTED_TIMEFRAMES:
        bars = await provider.fetch_bars("NVDA", tf, limit=40)
        assert len(bars) == 40
        assert all(b.timeframe == tf and b.is_simulated for b in bars)
