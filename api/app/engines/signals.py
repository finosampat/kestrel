"""Deterministic signal generator combining detected patterns and technical indicators.

Computes ATR-anchored entry, stop-loss, target price, risk-reward ratio, and
confluence-adjusted confidence. Never presents signals as guaranteed results.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.engines.indicators import IndicatorRow
from app.engines.patterns import PatternHit
from app.providers.base import CandleDTO


@dataclass(frozen=True)
class GeneratedSignal:
    pattern_hit: PatternHit
    signal_timestamp: datetime
    direction: str  # bullish | bearish
    entry_price: Decimal
    stop_loss: Decimal
    target_price: Decimal
    risk_reward: float
    confidence: float
    rationale: dict


def _dec(val: float) -> Decimal:
    return Decimal(f"{max(val, 0.01):.4f}")


def generate_signals(
    bars: list[CandleDTO],
    indicators: list[IndicatorRow],
    hits: list[PatternHit],
    stop_atr_mult: float = 1.5,
    target_atr_mult: float = 3.0,
    min_rr: float = 1.5,
) -> list[GeneratedSignal]:
    signals: list[GeneratedSignal] = []

    for hit in hits:
        if hit.direction not in {"bullish", "bearish"}:
            continue
        idx = hit.candle_index
        bar = bars[idx]
        ind = indicators[idx] if idx < len(indicators) else None

        entry = float(bar.close)
        atr = (ind.atr_14 if ind and ind.atr_14 else max(float(bar.high) - float(bar.low), entry * 0.015))
        stop_dist = max(atr * stop_atr_mult, entry * 0.005)
        if min_rr > 0:
            target_dist = max(atr * target_atr_mult, stop_dist * min_rr)
        else:
            target_dist = max(atr * target_atr_mult, entry * 0.005)

        if hit.direction == "bullish":
            stop_loss = max(0.01, min(float(bar.low) - atr * 0.25, entry - stop_dist))
            risk = max(entry - stop_loss, 0.01)
            eff_target_dist = max(target_dist, risk * min_rr) if min_rr > 0 else target_dist
            target_price = entry + eff_target_dist
            rr = (target_price - entry) / risk
        else:
            stop_loss = max(float(bar.high) + atr * 0.25, entry + stop_dist)
            risk = max(stop_loss - entry, 0.01)
            eff_target_dist = max(target_dist, risk * min_rr) if min_rr > 0 else target_dist
            target_price = max(0.01, entry - eff_target_dist)
            rr = (entry - target_price) / risk

        # Deterministic confluence adjustment from RSI, RVOL, and EMA alignment
        conf = hit.confidence
        factors: list[str] = [f"Pattern: {hit.name} ({hit.category})"]
        if ind:
            if ind.rsi_14 is not None:
                if hit.direction == "bullish" and ind.rsi_14 < 45:
                    conf += 0.05
                    factors.append(f"RSI(14)={ind.rsi_14:.1f} favorable for bullish bounce")
                elif hit.direction == "bearish" and ind.rsi_14 > 55:
                    conf += 0.05
                    factors.append(f"RSI(14)={ind.rsi_14:.1f} favorable for bearish pullback")
            if ind.relative_volume is not None and ind.relative_volume >= 1.25:
                conf += 0.05
                factors.append(f"Elevated RVOL={ind.relative_volume:.2f}x")
            if ind.ema_9 is not None and ind.ema_21 is not None:
                if hit.direction == "bullish" and ind.ema_9 > ind.ema_21:
                    conf += 0.04
                    factors.append("EMA(9) > EMA(21) trend alignment")
                elif hit.direction == "bearish" and ind.ema_9 < ind.ema_21:
                    conf += 0.04
                    factors.append("EMA(9) < EMA(21) trend alignment")

        conf = round(min(0.95, max(0.45, conf)), 3)
        signals.append(
            GeneratedSignal(
                pattern_hit=hit,
                signal_timestamp=hit.candle_timestamp,
                direction=hit.direction,
                entry_price=_dec(entry),
                stop_loss=_dec(stop_loss),
                target_price=_dec(target_price),
                risk_reward=round(rr, 2),
                confidence=conf,
                rationale={
                    "factors": factors,
                    "atr_14": round(atr, 4),
                    "rsi_14": ind.rsi_14 if ind else None,
                    "relative_volume": ind.relative_volume if ind else None,
                    "disclaimer": "Deterministic technical signal for research only; not guaranteed results.",
                },
            )
        )

    return signals
