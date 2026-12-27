"""Deterministic conditional performance analytics and strategy proposal engine.

Classifies market regimes (volatility x trend), computes Pattern x Regime conditional
performance matrices, and generates evidence-backed human-in-the-loop strategy proposals.
Zero LLM usage; never presents historical metrics as guaranteed future results.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from app.engines.indicators import IndicatorRow

LEARNING_DISCLAIMER = (
    "Conditional performance and strategy proposals are computed from historical/simulated "
    "backtest data for research only and do not guarantee future results."
)

REGIME_ORDER: tuple[tuple[str, str], ...] = (
    ("low_vol_up", "Low Vol / Up"),
    ("low_vol_down", "Low Vol / Down"),
    ("high_vol_up", "High Vol / Up"),
    ("high_vol_down", "High Vol / Down"),
    ("sideways", "Sideways"),
)
REGIME_LABELS: dict[str, str] = dict(REGIME_ORDER)


@dataclass(frozen=True)
class ConditionalCell:
    pattern_slug: str
    pattern_name: str
    regime_bucket: str
    regime_label: str
    sample_size: int
    win_rate: float
    expectancy_r: float
    profit_factor: float

    def to_dict(self) -> dict:
        return {
            "pattern_slug": self.pattern_slug,
            "pattern_name": self.pattern_name,
            "regime_bucket": self.regime_bucket,
            "regime_label": self.regime_label,
            "sample_size": self.sample_size,
            "win_rate": self.win_rate,
            "expectancy": self.expectancy_r,
            "profit_factor": self.profit_factor,
        }


@dataclass(frozen=True)
class ProposalDraft:
    title: str
    proposed_diff: dict
    evidence_summary: dict


def classify_regime(ind: IndicatorRow | None, close_price: float) -> tuple[str, str]:
    """Deterministically classify a bar into one of 5 volatility x trend regimes."""
    if ind is None or close_price <= 0:
        return "sideways", REGIME_LABELS["sideways"]

    atr_pct = (ind.atr_14 / close_price) if ind.atr_14 is not None else 0.015
    is_high_vol = atr_pct >= 0.022

    adx = ind.adx_14 if ind.adx_14 is not None else 20.0
    ema_fast = ind.ema_21 if ind.ema_21 is not None else ind.ema_9
    ema_slow = ind.ema_50 if ind.ema_50 is not None else ind.ema_21

    if adx < 18.0 or ema_fast is None or ema_slow is None:
        return "sideways", REGIME_LABELS["sideways"]

    is_uptrend = ema_fast >= ema_slow
    if is_high_vol and is_uptrend:
        bucket = "high_vol_up"
    elif is_high_vol and not is_uptrend:
        bucket = "high_vol_down"
    elif not is_high_vol and is_uptrend:
        bucket = "low_vol_up"
    else:
        bucket = "low_vol_down"
    return bucket, REGIME_LABELS[bucket]


def compute_r_multiple(
    direction: str,
    entry_price: float,
    exit_price: float,
    stop_loss: float | None,
) -> float:
    """Compute trade outcome in R-multiples relative to initial stop distance."""
    risk = abs(entry_price - stop_loss) if stop_loss is not None else entry_price * 0.02
    risk = max(risk, entry_price * 0.0025, 0.01)
    move = (exit_price - entry_price) if direction == "bullish" else (entry_price - exit_price)
    return round(max(-5.0, min(10.0, move / risk)), 3)


def compute_conditional_heatmap(
    trades: list[dict],
    split_filter: str = "all",
) -> dict:
    """Aggregate trades into Pattern x Regime conditional performance cells + KPI strip."""
    filtered = [
        t
        for t in trades
        if split_filter in ("", "all") or t.get("split_type") == split_filter
    ]

    total = len(filtered)
    wins = [t for t in filtered if float(t.get("pnl", 0.0)) > 0]
    losses = [t for t in filtered if float(t.get("pnl", 0.0)) <= 0]
    win_rate = round((len(wins) / total) * 100.0, 2) if total > 0 else 0.0
    r_vals = [float(t.get("r_multiple", 0.0)) for t in filtered]
    expectancy_r = round(sum(r_vals) / total, 3) if total > 0 else 0.0

    gross_profit = sum(float(t.get("pnl", 0.0)) for t in wins)
    gross_loss = abs(sum(float(t.get("pnl", 0.0)) for t in losses))
    if gross_loss > 0:
        profit_factor = round(gross_profit / gross_loss, 2)
    elif gross_profit > 0:
        profit_factor = 99.0
    else:
        profit_factor = 0.0

    grouped: dict[tuple[str, str], list[dict]] = defaultdict(list)
    names_by_slug: dict[str, str] = {}
    for t in filtered:
        slug = str(t.get("pattern_slug") or "unknown")
        name = str(t.get("pattern_name") or slug.replace("_", " ").title())
        regime = str(t.get("regime_bucket") or "sideways")
        if regime not in REGIME_LABELS:
            regime = "sideways"
        names_by_slug[slug] = name
        grouped[(slug, regime)].append(t)

    cells: list[ConditionalCell] = []
    for (slug, regime), items in sorted(grouped.items()):
        n = len(items)
        w = [x for x in items if float(x.get("pnl", 0.0)) > 0]
        lo = [x for x in items if float(x.get("pnl", 0.0)) <= 0]
        gp = sum(float(x.get("pnl", 0.0)) for x in w)
        gl = abs(sum(float(x.get("pnl", 0.0)) for x in lo))
        pf = round(gp / gl, 2) if gl > 0 else (99.0 if gp > 0 else 0.0)
        exp_r = round(sum(float(x.get("r_multiple", 0.0)) for x in items) / n, 3)
        wr = round((len(w) / n) * 100.0, 2)
        cells.append(
            ConditionalCell(
                pattern_slug=slug,
                pattern_name=names_by_slug[slug],
                regime_bucket=regime,
                regime_label=REGIME_LABELS[regime],
                sample_size=n,
                win_rate=wr,
                expectancy_r=exp_r,
                profit_factor=pf,
            )
        )

    patterns = [
        {"slug": slug, "name": names_by_slug[slug]}
        for slug in sorted(names_by_slug.keys())
    ]

    return {
        "split_type": split_filter or "all",
        "kpis": {
            "sample_size": total,
            "win_rate": win_rate,
            "expectancy_r": expectancy_r,
            "profit_factor": profit_factor,
        },
        "regimes": [{"bucket": k, "label": v} for k, v in REGIME_ORDER],
        "patterns": patterns,
        "cells": [c.to_dict() for c in cells],
        "disclaimer": LEARNING_DISCLAIMER,
    }


def generate_strategy_proposals(
    trades: list[dict],
    base_config: dict | None = None,
) -> list[ProposalDraft]:
    """Deterministically synthesize human-reviewable strategy proposals from conditional results."""
    cfg = dict(base_config or {})
    heatmap_all = compute_conditional_heatmap(trades, split_filter="all")
    cells = heatmap_all["cells"]
    proposals: list[ProposalDraft] = []

    # 1. Identify weakest negative-expectancy pattern/regime bucket to filter out
    weak_cells = sorted(
        [c for c in cells if c["sample_size"] >= 2 and c["expectancy"] < 0],
        key=lambda c: (c["expectancy"], -c["sample_size"]),
    )
    if weak_cells:
        w = weak_cells[0]
        proposals.append(
            ProposalDraft(
                title=f"Gate {w['pattern_name']} in {w['regime_label']} regime",
                proposed_diff={
                    "action": "exclude_pattern_regime",
                    "pattern_slug": w["pattern_slug"],
                    "excluded_regime": w["regime_bucket"],
                    "min_confidence": round(min(0.85, float(cfg.get("min_confidence", 0.55)) + 0.05), 2),
                },
                evidence_summary={
                    "pattern_slug": w["pattern_slug"],
                    "regime_bucket": w["regime_bucket"],
                    "sample_size": w["sample_size"],
                    "expectancy_r": w["expectancy"],
                    "win_rate": w["win_rate"],
                    "rationale": (
                        f"Observed negative expectancy ({w['expectancy']:+.2f}R across n={w['sample_size']}) "
                        f"for {w['pattern_name']} during {w['regime_label']}."
                    ),
                    "disclaimer": LEARNING_DISCLAIMER,
                },
            )
        )

    # 2. Identify strongest positive-expectancy pattern/regime bucket to prioritize
    strong_cells = sorted(
        [c for c in cells if c["sample_size"] >= 2 and c["expectancy"] > 0],
        key=lambda c: (-c["expectancy"], -c["sample_size"]),
    )
    if strong_cells:
        s = strong_cells[0]
        proposals.append(
            ProposalDraft(
                title=f"Overweight {s['pattern_name']} in {s['regime_label']} regime",
                proposed_diff={
                    "action": "adjust_pattern_weight",
                    "pattern_slug": s["pattern_slug"],
                    "preferred_regime": s["regime_bucket"],
                    "weight": 1.25,
                    "target_atr_mult": round(float(cfg.get("target_atr_mult", 3.0)) + 0.25, 2),
                },
                evidence_summary={
                    "pattern_slug": s["pattern_slug"],
                    "regime_bucket": s["regime_bucket"],
                    "sample_size": s["sample_size"],
                    "expectancy_r": s["expectancy"],
                    "win_rate": s["win_rate"],
                    "rationale": (
                        f"Observed positive expectancy ({s['expectancy']:+.2f}R across n={s['sample_size']}, "
                        f"win rate {s['win_rate']:.1f}%) for {s['pattern_name']} in {s['regime_label']}."
                    ),
                    "disclaimer": LEARNING_DISCLAIMER,
                },
            )
        )

    # 3. Always include a conservative risk-tuning proposal if stop-outs dominate
    stop_outs = [t for t in trades if t.get("exit_reason") == "stop_loss"]
    if len(trades) >= 5 and len(stop_outs) / len(trades) >= 0.40:
        cur_stop = float(cfg.get("stop_atr_mult", 1.5))
        proposals.append(
            ProposalDraft(
                title=f"Widen ATR stop multiplier from {cur_stop:.2f}x to {cur_stop + 0.25:.2f}x",
                proposed_diff={
                    "action": "update_risk_parameters",
                    "stop_atr_mult": round(cur_stop + 0.25, 2),
                    "max_hold_bars": int(cfg.get("max_hold_bars", 10)) + 2,
                },
                evidence_summary={
                    "sample_size": len(trades),
                    "stop_out_rate_pct": round((len(stop_outs) / len(trades)) * 100.0, 1),
                    "rationale": (
                        f"Stop-loss exits accounted for {len(stop_outs)}/{len(trades)} trades "
                        f"({(len(stop_outs) / len(trades)) * 100.0:.1f}%); widening ATR stop may reduce whipsaws."
                    ),
                    "disclaimer": LEARNING_DISCLAIMER,
                },
            )
        )

    return proposals
