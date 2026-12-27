"""Unit tests for Phase 4 conditional performance and strategy proposal engine."""

from __future__ import annotations

from app.engines.indicators import IndicatorRow
from app.engines.learning import (
    LEARNING_DISCLAIMER,
    REGIME_ORDER,
    classify_regime,
    compute_conditional_heatmap,
    compute_r_multiple,
    generate_strategy_proposals,
)


def _ind(atr_14: float, adx_14: float, ema_21: float, ema_50: float) -> IndicatorRow:
    from datetime import UTC, datetime

    return IndicatorRow(
        timestamp=datetime(2026, 12, 1, tzinfo=UTC),
        rsi_14=50.0,
        macd_line=0.0,
        macd_signal=0.0,
        macd_hist=0.0,
        volume_sma_20=1000.0,
        relative_volume=1.0,
        vwap=100.0,
        ema_9=ema_21,
        ema_21=ema_21,
        ema_50=ema_50,
        ema_200=100.0,
        atr_14=atr_14,
        bb_upper=105.0,
        bb_middle=100.0,
        bb_lower=95.0,
        adx_14=adx_14,
    )


def test_classify_regime_covers_all_five_buckets() -> None:
    assert classify_regime(_ind(1.0, 25.0, 105.0, 100.0), 100.0)[0] == "low_vol_up"
    assert classify_regime(_ind(1.0, 25.0, 95.0, 100.0), 100.0)[0] == "low_vol_down"
    assert classify_regime(_ind(3.0, 28.0, 105.0, 100.0), 100.0)[0] == "high_vol_up"
    assert classify_regime(_ind(3.0, 28.0, 95.0, 100.0), 100.0)[0] == "high_vol_down"
    assert classify_regime(_ind(1.5, 12.0, 101.0, 100.0), 100.0)[0] == "sideways"


def test_compute_r_multiple_bullish_and_bearish() -> None:
    # Long entry 100, stop 95 (risk=5), exit 110 => +2.0R
    assert compute_r_multiple("bullish", 100.0, 110.0, 95.0) == 2.0
    # Short entry 100, stop 105 (risk=5), exit 95 => +1.0R
    assert compute_r_multiple("bearish", 100.0, 95.0, 105.0) == 1.0


def test_conditional_heatmap_and_proposal_generation() -> None:
    trades = [
        {"pattern_slug": "hammer", "pattern_name": "Hammer", "regime_bucket": "low_vol_up", "split_type": "out_of_sample", "pnl": 400.0, "r_multiple": 1.6, "exit_reason": "target"},
        {"pattern_slug": "hammer", "pattern_name": "Hammer", "regime_bucket": "low_vol_up", "split_type": "out_of_sample", "pnl": 300.0, "r_multiple": 1.2, "exit_reason": "target"},
        {"pattern_slug": "shooting_star", "pattern_name": "Shooting Star", "regime_bucket": "high_vol_up", "split_type": "out_of_sample", "pnl": -250.0, "r_multiple": -1.0, "exit_reason": "stop_loss"},
        {"pattern_slug": "shooting_star", "pattern_name": "Shooting Star", "regime_bucket": "high_vol_up", "split_type": "out_of_sample", "pnl": -200.0, "r_multiple": -0.8, "exit_reason": "stop_loss"},
        {"pattern_slug": "doji", "pattern_name": "Doji", "regime_bucket": "sideways", "split_type": "train", "pnl": -100.0, "r_multiple": -0.5, "exit_reason": "stop_loss"},
    ]

    hm = compute_conditional_heatmap(trades, split_filter="out_of_sample")
    assert hm["kpis"]["sample_size"] == 4
    assert hm["kpis"]["win_rate"] == 50.0
    assert hm["kpis"]["expectancy_r"] == 0.25
    assert len(hm["regimes"]) == len(REGIME_ORDER) == 5
    assert hm["disclaimer"] == LEARNING_DISCLAIMER

    proposals = generate_strategy_proposals(trades, {"stop_atr_mult": 1.5, "min_confidence": 0.55})
    assert len(proposals) >= 2
    assert any("Gate Shooting Star" in p.title for p in proposals)
    assert any("Overweight Hammer" in p.title for p in proposals)
