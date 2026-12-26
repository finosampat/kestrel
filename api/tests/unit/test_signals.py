import pytest

from app.engines.indicators import compute_indicators
from app.engines.patterns import detect_patterns
from app.engines.signals import generate_signals
from app.providers.simulated import DeterministicSimulatedProvider


@pytest.mark.asyncio
async def test_signal_generation_levels_and_rr():
    provider = DeterministicSimulatedProvider()
    bars = await provider.fetch_bars("AAPL", "1d", limit=180)
    indicators = compute_indicators(bars)
    hits = detect_patterns(bars)
    signals = generate_signals(bars, indicators, hits)

    assert len(hits) > 0
    assert len(signals) > 0

    for sig in signals:
        assert sig.risk_reward >= 1.5
        assert 0.45 <= sig.confidence <= 0.95
        if sig.direction == "bullish":
            assert sig.stop_loss < sig.entry_price < sig.target_price
        else:
            assert sig.target_price < sig.entry_price < sig.stop_loss
