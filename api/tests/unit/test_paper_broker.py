"""Unit tests for Phase 6 deterministic paper-trading broker engine."""

from __future__ import annotations

from decimal import Decimal

from app.engines.paper_broker import (
    compute_unrealized_pnl,
    compute_updated_position,
    simulate_order_fill,
)


def test_market_order_fill_applies_slippage_and_commission() -> None:
    buy_sim = simulate_order_fill("buy", "market", Decimal("10"), Decimal("200.00"))
    assert buy_sim.status == "filled"
    assert buy_sim.fill_price == Decimal("200.1000")
    assert buy_sim.commission == Decimal("1.0000")

    sell_sim = simulate_order_fill("sell", "market", Decimal("10"), Decimal("200.00"))
    assert sell_sim.status == "filled"
    assert sell_sim.fill_price == Decimal("199.9000")


def test_limit_order_rests_pending_when_not_marketable() -> None:
    resting_buy = simulate_order_fill(
        "buy", "limit", Decimal("5"), Decimal("150.00"), limit_price=Decimal("140.00")
    )
    assert resting_buy.status == "pending"
    assert resting_buy.fill_price is None

    marketable_buy = simulate_order_fill(
        "buy", "limit", Decimal("5"), Decimal("150.00"), limit_price=Decimal("152.00")
    )
    assert marketable_buy.status == "filled"
    assert marketable_buy.fill_price == Decimal("150.0000")


def test_position_averaging_and_unrealized_pnl() -> None:
    qty, avg = compute_updated_position(
        Decimal("10"), Decimal("100.00"), "buy", Decimal("10"), Decimal("120.00")
    )
    assert qty == Decimal("20")
    assert avg == Decimal("110.0000")
    assert compute_unrealized_pnl(qty, avg, Decimal("115.00")) == Decimal("100.0000")

    rem_qty, rem_avg = compute_updated_position(qty, avg, "sell", Decimal("20"), Decimal("115.00"))
    assert rem_qty == Decimal("0")
    assert rem_avg == Decimal("0")
