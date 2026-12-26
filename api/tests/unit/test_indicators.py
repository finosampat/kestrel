import pytest

from app.engines.indicators import compute_indicators
from app.providers.simulated import DeterministicSimulatedProvider


@pytest.mark.asyncio
async def test_all_phase2_indicators_computed():
    provider = DeterministicSimulatedProvider()
    bars = await provider.fetch_bars("AAPL", "1d", limit=220)
    rows = compute_indicators(bars)

    assert len(rows) == len(bars)
    latest = rows[-1]

    # Every required Phase 2 indicator must be populated by bar 220
    assert latest.rsi_14 is not None and 0.0 <= latest.rsi_14 <= 100.0
    assert latest.macd_line is not None
    assert latest.macd_signal is not None
    assert latest.macd_hist is not None
    assert abs(latest.macd_hist - (latest.macd_line - latest.macd_signal)) < 1e-3
    assert latest.volume_sma_20 is not None and latest.volume_sma_20 > 0
    assert latest.relative_volume is not None and latest.relative_volume > 0
    assert latest.vwap is not None and latest.vwap > 0
    assert latest.ema_9 is not None
    assert latest.ema_21 is not None
    assert latest.ema_50 is not None
    assert latest.ema_200 is not None
    assert latest.atr_14 is not None and latest.atr_14 > 0
    assert latest.bb_upper is not None and latest.bb_middle is not None and latest.bb_lower is not None
    assert latest.bb_lower < latest.bb_middle < latest.bb_upper
    assert latest.adx_14 is not None and 0.0 <= latest.adx_14 <= 100.0
