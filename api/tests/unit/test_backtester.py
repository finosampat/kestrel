"""Unit tests for the deterministic chronological walk-forward backtester."""

from __future__ import annotations

from dataclasses import replace

import pytest

from app.engines.backtester import (
    BACKTEST_DISCLAIMER,
    BacktestConfig,
    compute_chronological_splits,
    run_walk_forward_backtest,
)
from app.providers.simulated import DeterministicSimulatedProvider


def test_chronological_splits_are_disjoint_and_strictly_ordered() -> None:
    provider = DeterministicSimulatedProvider()
    bars = provider.generate_bars_sync("AAPL", "1d", limit=180)
    windows = compute_chronological_splits(bars, 0.60, 0.20, 0.20)

    assert [w.split_type for w in windows] == ["train", "validation", "out_of_sample"]
    train, val, oos = windows
    assert train.start_idx == 0
    assert train.end_idx == val.start_idx
    assert val.end_idx == oos.start_idx
    assert oos.end_idx == len(bars)
    assert train.end_at < val.start_at
    assert val.end_at < oos.start_at


def test_walk_forward_backtest_is_deterministic_and_no_lookahead() -> None:
    provider = DeterministicSimulatedProvider()
    bars_map = {
        "AAPL": provider.generate_bars_sync("AAPL", "1d", limit=180),
        "NVDA": provider.generate_bars_sync("NVDA", "1d", limit=180),
    }
    cfg = BacktestConfig(initial_capital=100_000.0, slippage_bps=5.0, commission_bps=2.0)

    run1 = run_walk_forward_backtest(bars_map, timeframe="1d", config=cfg)
    run2 = run_walk_forward_backtest(bars_map, timeframe="1d", config=cfg)

    assert run1.is_simulated is True
    assert run1.disclaimer == BACKTEST_DISCLAIMER
    assert set(run1.splits.keys()) == {"train", "validation", "out_of_sample"}
    assert run1.splits["out_of_sample"].to_dict() == run2.splits["out_of_sample"].to_dict()
    assert len(run1.trades) == len(run2.trades)
    assert len(run1.trades) > 0

    # Verify every trade's entry_at and exit_at stay within its split boundaries
    for t in run1.trades:
        sp = run1.splits[t.split_type]
        assert sp.start_at <= t.entry_at <= t.exit_at <= sp.end_at
        assert t.is_simulated is True


def test_backtester_rejects_mixed_simulated_and_live_bars() -> None:
    provider = DeterministicSimulatedProvider()
    aapl = provider.generate_bars_sync("AAPL", "1d", limit=60)
    msft = [replace(b, is_simulated=False, source_code="alpaca_live") for b in provider.generate_bars_sync("MSFT", "1d", limit=60)]

    with pytest.raises(ValueError, match="Cannot mix simulated and live"):
        run_walk_forward_backtest({"AAPL": aapl, "MSFT": msft}, timeframe="1d")


def test_backtester_rejects_invalid_split_ratios() -> None:
    provider = DeterministicSimulatedProvider()
    bars = provider.generate_bars_sync("AAPL", "1d", limit=60)
    bad_cfg = BacktestConfig(train_ratio=0.5, validation_ratio=0.3, oos_ratio=0.3)

    with pytest.raises(ValueError, match="sum to 1.0"):
        run_walk_forward_backtest({"AAPL": bars}, timeframe="1d", config=bad_cfg)
