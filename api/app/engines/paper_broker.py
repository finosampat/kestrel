"""Deterministic paper-trading order execution and mark-to-market engine.

All fills use realistic slippage and commission modeling.
Paper trading operates strictly on simulated cash and never routes live brokerage orders.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

PAPER_TRADING_DISCLAIMER = (
    "Paper trading executes simulated orders against historical/simulated or delayed market prices "
    "with virtual cash only. Paper performance does not guarantee live brokerage execution or future results."
)

DEFAULT_SLIPPAGE_BPS = Decimal("5")  # 0.05%
DEFAULT_COMMISSION_PER_SHARE = Decimal("0.005")
MIN_COMMISSION = Decimal("1.00")


@dataclass(frozen=True)
class FillSimulation:
    status: str  # filled | pending | rejected
    fill_price: Decimal | None
    commission: Decimal
    notional: Decimal
    reason: str = ""


def simulate_order_fill(
    side: str,
    order_type: str,
    quantity: Decimal,
    market_price: Decimal,
    limit_price: Decimal | None = None,
    slippage_bps: Decimal = DEFAULT_SLIPPAGE_BPS,
) -> FillSimulation:
    """Deterministically evaluate a buy/sell market or limit order against current market price."""
    side_norm = side.strip().lower()
    type_norm = order_type.strip().lower()
    if side_norm not in ("buy", "sell"):
        return FillSimulation("rejected", None, Decimal("0"), Decimal("0"), f"Invalid side '{side}'")
    if type_norm not in ("market", "limit"):
        return FillSimulation(
            "rejected", None, Decimal("0"), Decimal("0"), f"Invalid order_type '{order_type}'"
        )
    if quantity <= Decimal("0"):
        return FillSimulation("rejected", None, Decimal("0"), Decimal("0"), "Quantity must be positive")
    if market_price <= Decimal("0"):
        return FillSimulation(
            "rejected", None, Decimal("0"), Decimal("0"), "Market price unavailable"
        )

    slip_mult = slippage_bps / Decimal("10000")
    if type_norm == "market":
        raw_fill = (
            market_price * (Decimal("1") + slip_mult)
            if side_norm == "buy"
            else market_price * (Decimal("1") - slip_mult)
        )
    else:
        if limit_price is None or limit_price <= Decimal("0"):
            return FillSimulation(
                "rejected", None, Decimal("0"), Decimal("0"), "Limit order requires positive limit_price"
            )
        if side_norm == "buy" and market_price > limit_price:
            return FillSimulation(
                "pending", None, Decimal("0"), Decimal("0"), "Limit buy resting below market"
            )
        if side_norm == "sell" and market_price < limit_price:
            return FillSimulation(
                "pending", None, Decimal("0"), Decimal("0"), "Limit sell resting above market"
            )
        raw_fill = min(market_price, limit_price) if side_norm == "buy" else max(market_price, limit_price)

    fill_price = raw_fill.quantize(Decimal("0.0001"))
    commission = max(MIN_COMMISSION, (quantity * DEFAULT_COMMISSION_PER_SHARE)).quantize(
        Decimal("0.0001")
    )
    notional = (fill_price * quantity).quantize(Decimal("0.0001"))
    return FillSimulation("filled", fill_price, commission, notional)


def compute_updated_position(
    existing_qty: Decimal,
    existing_avg: Decimal,
    side: str,
    fill_qty: Decimal,
    fill_price: Decimal,
) -> tuple[Decimal, Decimal]:
    """Return (new_qty, new_avg_entry_price) for a long-only paper position."""
    side_norm = side.strip().lower()
    if side_norm == "buy":
        new_qty = existing_qty + fill_qty
        if new_qty <= Decimal("0"):
            return Decimal("0"), Decimal("0")
        total_cost = (existing_qty * existing_avg) + (fill_qty * fill_price)
        new_avg = (total_cost / new_qty).quantize(Decimal("0.0001"))
        return new_qty, new_avg

    new_qty = existing_qty - fill_qty
    if new_qty <= Decimal("0"):
        return Decimal("0"), Decimal("0")
    return new_qty, existing_avg


def compute_unrealized_pnl(quantity: Decimal, avg_entry: Decimal, mark_price: Decimal) -> Decimal:
    if quantity <= Decimal("0"):
        return Decimal("0.0000")
    return ((mark_price - avg_entry) * quantity).quantize(Decimal("0.0001"))
