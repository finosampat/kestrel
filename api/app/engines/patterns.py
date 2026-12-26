"""All 27 deterministic candlestick pattern detectors with configurable thresholds.

Hard rule: strictly mathematical / rule-based detection over OHLCV bars.
Zero LLM usage for pattern detection.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.providers.base import CandleDTO


@dataclass(frozen=True)
class PatternSpec:
    slug: str
    name: str
    category: str  # reversal | continuation | indecision
    direction: str  # bullish | bearish | neutral
    candle_count: int
    description: str
    default_params: dict[str, float]


@dataclass(frozen=True)
class PatternHit:
    slug: str
    name: str
    category: str
    direction: str
    candle_index: int
    candle_timestamp: datetime
    confidence: float
    metrics: dict[str, Any]


def params_checksum(parameters: dict[str, Any]) -> str:
    canonical = json.dumps(parameters, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


# Complete 27-pattern registry
PATTERN_CATALOG: tuple[PatternSpec, ...] = (
    # Single-candle (9)
    PatternSpec(
        "hammer", "Hammer", "reversal", "bullish", 1,
        "Small real body near top with long lower shadow (>=2x body) after a decline.",
        {"min_lower_wick_body_ratio": 2.0, "max_upper_wick_body_ratio": 0.5, "max_body_range_ratio": 0.35},
    ),
    PatternSpec(
        "inverted_hammer", "Inverted Hammer", "reversal", "bullish", 1,
        "Small real body near bottom with long upper shadow (>=2x body) after a decline.",
        {"min_upper_wick_body_ratio": 2.0, "max_lower_wick_body_ratio": 0.5, "max_body_range_ratio": 0.35},
    ),
    PatternSpec(
        "hanging_man", "Hanging Man", "reversal", "bearish", 1,
        "Hammer geometry occurring after an uptrend, signaling potential exhaustion.",
        {"min_lower_wick_body_ratio": 2.0, "max_upper_wick_body_ratio": 0.5, "max_body_range_ratio": 0.35},
    ),
    PatternSpec(
        "shooting_star", "Shooting Star", "reversal", "bearish", 1,
        "Small real body near bottom with long upper shadow (>=2x body) after an uptrend.",
        {"min_upper_wick_body_ratio": 2.0, "max_lower_wick_body_ratio": 0.5, "max_body_range_ratio": 0.35},
    ),
    PatternSpec(
        "doji", "Doji", "indecision", "neutral", 1,
        "Open and close nearly equal (body <= 10% of range) with balanced upper and lower shadows.",
        {"max_body_range_ratio": 0.10, "min_shadow_ratio": 0.20},
    ),
    PatternSpec(
        "dragonfly_doji", "Dragonfly Doji", "reversal", "bullish", 1,
        "Doji with open/close near high and long lower shadow.",
        {"max_body_range_ratio": 0.10, "min_lower_wick_range_ratio": 0.65, "max_upper_wick_range_ratio": 0.12},
    ),
    PatternSpec(
        "gravestone_doji", "Gravestone Doji", "reversal", "bearish", 1,
        "Doji with open/close near low and long upper shadow.",
        {"max_body_range_ratio": 0.10, "min_upper_wick_range_ratio": 0.65, "max_lower_wick_range_ratio": 0.12},
    ),
    PatternSpec(
        "marubozu", "Marubozu", "continuation", "neutral", 1,
        "Full-bodied momentum candle with minimal upper and lower shadows.",
        {"min_body_range_ratio": 0.88, "max_wick_range_ratio": 0.06},
    ),
    PatternSpec(
        "spinning_top", "Spinning Top", "indecision", "neutral", 1,
        "Small real body centered between notable upper and lower shadows.",
        {"min_body_range_ratio": 0.10, "max_body_range_ratio": 0.30, "min_each_wick_range_ratio": 0.25},
    ),
    # Two-candle (8)
    PatternSpec(
        "bullish_engulfing", "Bullish Engulfing", "reversal", "bullish", 2,
        "Bearish candle followed by a larger bullish candle whose real body engulfs the prior body.",
        {"min_engulf_ratio": 1.05},
    ),
    PatternSpec(
        "bearish_engulfing", "Bearish Engulfing", "reversal", "bearish", 2,
        "Bullish candle followed by a larger bearish candle whose real body engulfs the prior body.",
        {"min_engulf_ratio": 1.05},
    ),
    PatternSpec(
        "bullish_harami", "Bullish Harami", "reversal", "bullish", 2,
        "Large bearish candle followed by a smaller bullish candle contained inside the prior real body.",
        {"max_child_parent_ratio": 0.60},
    ),
    PatternSpec(
        "bearish_harami", "Bearish Harami", "reversal", "bearish", 2,
        "Large bullish candle followed by a smaller bearish candle contained inside the prior real body.",
        {"max_child_parent_ratio": 0.60},
    ),
    PatternSpec(
        "piercing_line", "Piercing Line", "reversal", "bullish", 2,
        "Bearish candle followed by bullish candle opening below prior low/close and closing above prior midpoint.",
        {"min_penetration_ratio": 0.50},
    ),
    PatternSpec(
        "dark_cloud_cover", "Dark Cloud Cover", "reversal", "bearish", 2,
        "Bullish candle followed by bearish candle opening above prior high/close and closing below prior midpoint.",
        {"min_penetration_ratio": 0.50},
    ),
    PatternSpec(
        "tweezer_top", "Tweezer Top", "reversal", "bearish", 2,
        "Two consecutive candles with matching highs after an advance, second candle bearish.",
        {"max_high_diff_pct": 0.003},
    ),
    PatternSpec(
        "tweezer_bottom", "Tweezer Bottom", "reversal", "bullish", 2,
        "Two consecutive candles with matching lows after a decline, second candle bullish.",
        {"max_low_diff_pct": 0.003},
    ),
    # Three-candle (6)
    PatternSpec(
        "morning_star", "Morning Star", "reversal", "bullish", 3,
        "Bearish candle, small indecision star, and strong bullish third candle closing above first midpoint.",
        {"max_star_body_ratio": 0.35, "min_third_penetration": 0.50},
    ),
    PatternSpec(
        "evening_star", "Evening Star", "reversal", "bearish", 3,
        "Bullish candle, small indecision star, and strong bearish third candle closing below first midpoint.",
        {"max_star_body_ratio": 0.35, "min_third_penetration": 0.50},
    ),
    PatternSpec(
        "three_white_soldiers", "Three White Soldiers", "reversal", "bullish", 3,
        "Three consecutive strong bullish candles with progressively higher closes and small upper wicks.",
        {"min_body_range_ratio": 0.55, "max_upper_wick_ratio": 0.25},
    ),
    PatternSpec(
        "three_black_crows", "Three Black Crows", "reversal", "bearish", 3,
        "Three consecutive strong bearish candles with progressively lower closes and small lower wicks.",
        {"min_body_range_ratio": 0.55, "max_lower_wick_ratio": 0.25},
    ),
    PatternSpec(
        "three_inside_up", "Three Inside Up", "reversal", "bullish", 3,
        "Bullish Harami confirmed by a third bullish candle closing above the first candle's open.",
        {"max_child_parent_ratio": 0.65},
    ),
    PatternSpec(
        "three_inside_down", "Three Inside Down", "reversal", "bearish", 3,
        "Bearish Harami confirmed by a third bearish candle closing below the first candle's open.",
        {"max_child_parent_ratio": 0.65},
    ),
    # Five-candle (4)
    PatternSpec(
        "rising_three_methods", "Rising Three Methods", "continuation", "bullish", 5,
        "Strong bullish candle, three small pullback candles within its range, and a fifth bullish breakout close.",
        {"min_outer_body_range_ratio": 0.55},
    ),
    PatternSpec(
        "falling_three_methods", "Falling Three Methods", "continuation", "bearish", 5,
        "Strong bearish candle, three small bounce candles within its range, and a fifth bearish breakdown close.",
        {"min_outer_body_range_ratio": 0.55},
    ),
    PatternSpec(
        "bullish_mat_hold", "Bullish Mat Hold", "continuation", "bullish", 5,
        "Strong bullish candle followed by three shallow downward drift candles staying above c1 low, then breakout close.",
        {"min_outer_body_range_ratio": 0.55},
    ),
    PatternSpec(
        "bearish_mat_hold", "Bearish Mat Hold", "continuation", "bearish", 5,
        "Strong bearish candle followed by three shallow upward drift candles staying below c1 high, then breakdown close.",
        {"min_outer_body_range_ratio": 0.55},
    ),
)

CATALOG_BY_SLUG: dict[str, PatternSpec] = {p.slug: p for p in PATTERN_CATALOG}


def _metrics(c: CandleDTO) -> tuple[float, float, float, float, float, float, float, float]:
    o, h, lo, cl = float(c.open), float(c.high), float(c.low), float(c.close)
    rng = max(h - lo, 1e-9)
    body = abs(cl - o)
    upper = max(0.0, h - max(o, cl))
    lower = max(0.0, min(o, cl) - lo)
    return o, h, lo, cl, rng, body, upper, lower


def _is_bull(c: CandleDTO) -> bool:
    return float(c.close) > float(c.open)


def _is_bear(c: CandleDTO) -> bool:
    return float(c.close) < float(c.open)


def _prior_trend(bars: list[CandleDTO], idx: int, lookback: int = 4) -> str:
    if idx < 2:
        return "flat"
    start = max(0, idx - lookback)
    first_c = float(bars[start].close)
    prev_c = float(bars[idx - 1].close)
    if prev_c > first_c * 1.003:
        return "up"
    if prev_c < first_c * 0.997:
        return "down"
    return "flat"


def detect_patterns(
    bars: list[CandleDTO],
    rule_params: dict[str, dict[str, float]] | None = None,
    enabled_slugs: set[str] | None = None,
) -> list[PatternHit]:
    """Run all 27 deterministic candlestick pattern detectors across a bar series."""
    if not bars:
        return []

    overrides = rule_params or {}
    hits: list[PatternHit] = []

    def p(slug: str, key: str) -> float:
        spec = CATALOG_BY_SLUG[slug]
        return float(overrides.get(slug, {}).get(key, spec.default_params[key]))

    def allowed(slug: str) -> bool:
        return enabled_slugs is None or slug in enabled_slugs

    def add_hit(slug: str, idx: int, conf: float, metrics: dict[str, Any], direction_override: str | None = None) -> None:
        spec = CATALOG_BY_SLUG[slug]
        hits.append(
            PatternHit(
                slug=spec.slug,
                name=spec.name,
                category=spec.category,
                direction=direction_override or spec.direction,
                candle_index=idx,
                candle_timestamp=bars[idx].timestamp,
                confidence=round(min(0.95, max(0.45, conf)), 3),
                metrics=metrics,
            )
        )

    n = len(bars)
    for i in range(n):
        c = bars[i]
        o, h, lo, cl, rng, body, upper, lower = _metrics(c)
        body_ratio = body / rng
        upper_ratio = upper / rng
        lower_ratio = lower / rng
        trend = _prior_trend(bars, i)

        # ---- Single-candle patterns (9) ----
        if body > 0:
            lower_to_body = lower / body
            upper_to_body = upper / body

            if (
                allowed("hammer")
                and trend != "up"
                and body_ratio <= p("hammer", "max_body_range_ratio")
                and lower_to_body >= p("hammer", "min_lower_wick_body_ratio")
                and upper_to_body <= p("hammer", "max_upper_wick_body_ratio")
            ):
                add_hit("hammer", i, 0.68 + min(0.2, (lower_to_body - 2.0) * 0.08), {"lower_to_body": round(lower_to_body, 2)})

            if (
                allowed("hanging_man")
                and trend == "up"
                and body_ratio <= p("hanging_man", "max_body_range_ratio")
                and lower_to_body >= p("hanging_man", "min_lower_wick_body_ratio")
                and upper_to_body <= p("hanging_man", "max_upper_wick_body_ratio")
            ):
                add_hit("hanging_man", i, 0.66 + min(0.2, (lower_to_body - 2.0) * 0.08), {"lower_to_body": round(lower_to_body, 2)})

            if (
                allowed("inverted_hammer")
                and trend != "up"
                and body_ratio <= p("inverted_hammer", "max_body_range_ratio")
                and upper_to_body >= p("inverted_hammer", "min_upper_wick_body_ratio")
                and lower_to_body <= p("inverted_hammer", "max_lower_wick_body_ratio")
            ):
                add_hit("inverted_hammer", i, 0.65 + min(0.2, (upper_to_body - 2.0) * 0.08), {"upper_to_body": round(upper_to_body, 2)})

            if (
                allowed("shooting_star")
                and trend == "up"
                and body_ratio <= p("shooting_star", "max_body_range_ratio")
                and upper_to_body >= p("shooting_star", "min_upper_wick_body_ratio")
                and lower_to_body <= p("shooting_star", "max_lower_wick_body_ratio")
            ):
                add_hit("shooting_star", i, 0.69 + min(0.2, (upper_to_body - 2.0) * 0.08), {"upper_to_body": round(upper_to_body, 2)})

        # Doji family
        if (
            allowed("dragonfly_doji")
            and body_ratio <= p("dragonfly_doji", "max_body_range_ratio")
            and lower_ratio >= p("dragonfly_doji", "min_lower_wick_range_ratio")
            and upper_ratio <= p("dragonfly_doji", "max_upper_wick_range_ratio")
        ):
            add_hit("dragonfly_doji", i, 0.72, {"body_ratio": round(body_ratio, 3), "lower_ratio": round(lower_ratio, 3)})
        elif (
            allowed("gravestone_doji")
            and body_ratio <= p("gravestone_doji", "max_body_range_ratio")
            and upper_ratio >= p("gravestone_doji", "min_upper_wick_range_ratio")
            and lower_ratio <= p("gravestone_doji", "max_lower_wick_range_ratio")
        ):
            add_hit("gravestone_doji", i, 0.72, {"body_ratio": round(body_ratio, 3), "upper_ratio": round(upper_ratio, 3)})
        elif (
            allowed("doji")
            and body_ratio <= p("doji", "max_body_range_ratio")
            and upper_ratio >= p("doji", "min_shadow_ratio")
            and lower_ratio >= p("doji", "min_shadow_ratio")
        ):
            add_hit("doji", i, 0.62, {"body_ratio": round(body_ratio, 3)})

        if (
            allowed("marubozu")
            and body_ratio >= p("marubozu", "min_body_range_ratio")
            and upper_ratio <= p("marubozu", "max_wick_range_ratio")
            and lower_ratio <= p("marubozu", "max_wick_range_ratio")
        ):
            direction = "bullish" if cl > o else "bearish"
            add_hit("marubozu", i, 0.74, {"body_ratio": round(body_ratio, 3)}, direction_override=direction)

        if (
            allowed("spinning_top")
            and p("spinning_top", "min_body_range_ratio") <= body_ratio <= p("spinning_top", "max_body_range_ratio")
            and upper_ratio >= p("spinning_top", "min_each_wick_range_ratio")
            and lower_ratio >= p("spinning_top", "min_each_wick_range_ratio")
        ):
            add_hit("spinning_top", i, 0.58, {"body_ratio": round(body_ratio, 3)})

        # ---- Two-candle patterns (8) ----
        if i >= 1:
            c1 = bars[i - 1]
            o1, h1, l1, cl1, rng1, body1, _, _ = _metrics(c1)

            if (
                allowed("bullish_engulfing")
                and _is_bear(c1)
                and _is_bull(c)
                and o <= cl1
                and cl >= o1
                and body >= body1 * p("bullish_engulfing", "min_engulf_ratio")
            ):
                add_hit("bullish_engulfing", i, 0.78, {"engulf_ratio": round(body / max(body1, 1e-9), 2)})

            if (
                allowed("bearish_engulfing")
                and _is_bull(c1)
                and _is_bear(c)
                and o >= cl1
                and cl <= o1
                and body >= body1 * p("bearish_engulfing", "min_engulf_ratio")
            ):
                add_hit("bearish_engulfing", i, 0.78, {"engulf_ratio": round(body / max(body1, 1e-9), 2)})

            if (
                allowed("bullish_harami")
                and _is_bear(c1)
                and _is_bull(c)
                and body1 > 0
                and o > cl1
                and cl < o1
                and (body / body1) <= p("bullish_harami", "max_child_parent_ratio")
            ):
                add_hit("bullish_harami", i, 0.68, {"child_parent_ratio": round(body / body1, 2)})

            if (
                allowed("bearish_harami")
                and _is_bull(c1)
                and _is_bear(c)
                and body1 > 0
                and o < cl1
                and cl > o1
                and (body / body1) <= p("bearish_harami", "max_child_parent_ratio")
            ):
                add_hit("bearish_harami", i, 0.68, {"child_parent_ratio": round(body / body1, 2)})

            mid1 = (o1 + cl1) / 2.0
            if (
                allowed("piercing_line")
                and _is_bear(c1)
                and _is_bull(c)
                and o < cl1
                and cl > mid1
                and cl < o1
                and (cl - cl1) / max(body1, 1e-9) >= p("piercing_line", "min_penetration_ratio")
            ):
                add_hit("piercing_line", i, 0.74, {"penetration": round((cl - cl1) / max(body1, 1e-9), 2)})

            if (
                allowed("dark_cloud_cover")
                and _is_bull(c1)
                and _is_bear(c)
                and o > cl1
                and cl < mid1
                and cl > o1
                and (cl1 - cl) / max(body1, 1e-9) >= p("dark_cloud_cover", "min_penetration_ratio")
            ):
                add_hit("dark_cloud_cover", i, 0.74, {"penetration": round((cl1 - cl) / max(body1, 1e-9), 2)})

            if (
                allowed("tweezer_top")
                and _is_bull(c1)
                and _is_bear(c)
                and abs(h - h1) / max(h1, 1e-9) <= p("tweezer_top", "max_high_diff_pct")
            ):
                add_hit("tweezer_top", i, 0.70, {"high_diff_pct": round(abs(h - h1) / max(h1, 1e-9), 5)})

            if (
                allowed("tweezer_bottom")
                and _is_bear(c1)
                and _is_bull(c)
                and abs(lo - l1) / max(l1, 1e-9) <= p("tweezer_bottom", "max_low_diff_pct")
            ):
                add_hit("tweezer_bottom", i, 0.70, {"low_diff_pct": round(abs(lo - l1) / max(l1, 1e-9), 5)})

        # ---- Three-candle patterns (6) ----
        if i >= 2:
            c1, c2 = bars[i - 2], bars[i - 1]
            o1, h1, l1, cl1, rng1, body1, u1, lw1 = _metrics(c1)
            o2, h2, l2, cl2, rng2, body2, u2, lw2 = _metrics(c2)

            mid1 = (o1 + cl1) / 2.0
            if (
                allowed("morning_star")
                and _is_bear(c1)
                and (body2 / rng2) <= p("morning_star", "max_star_body_ratio")
                and _is_bull(c)
                and cl >= mid1
                and max(o2, cl2) <= o1
                and (cl - cl1) / max(body1, 1e-9) >= p("morning_star", "min_third_penetration")
            ):
                add_hit("morning_star", i, 0.82, {"star_body_ratio": round(body2 / rng2, 2)})

            if (
                allowed("evening_star")
                and _is_bull(c1)
                and (body2 / rng2) <= p("evening_star", "max_star_body_ratio")
                and _is_bear(c)
                and cl <= mid1
                and min(o2, cl2) >= o1
                and (cl1 - cl) / max(body1, 1e-9) >= p("evening_star", "min_third_penetration")
            ):
                add_hit("evening_star", i, 0.82, {"star_body_ratio": round(body2 / rng2, 2)})

            if (
                allowed("three_white_soldiers")
                and _is_bull(c1)
                and _is_bull(c2)
                and _is_bull(c)
                and cl1 < cl2 < cl
                and o1 < o2 < o
                and (body1 / rng1) >= p("three_white_soldiers", "min_body_range_ratio")
                and (body2 / rng2) >= p("three_white_soldiers", "min_body_range_ratio")
                and body_ratio >= p("three_white_soldiers", "min_body_range_ratio")
                and (u1 / rng1) <= p("three_white_soldiers", "max_upper_wick_ratio")
                and (u2 / rng2) <= p("three_white_soldiers", "max_upper_wick_ratio")
                and upper_ratio <= p("three_white_soldiers", "max_upper_wick_ratio")
            ):
                add_hit("three_white_soldiers", i, 0.84, {"avg_body_ratio": round((body1 / rng1 + body2 / rng2 + body_ratio) / 3, 2)})

            if (
                allowed("three_black_crows")
                and _is_bear(c1)
                and _is_bear(c2)
                and _is_bear(c)
                and cl1 > cl2 > cl
                and o1 > o2 > o
                and (body1 / rng1) >= p("three_black_crows", "min_body_range_ratio")
                and (body2 / rng2) >= p("three_black_crows", "min_body_range_ratio")
                and body_ratio >= p("three_black_crows", "min_body_range_ratio")
                and (lw1 / rng1) <= p("three_black_crows", "max_lower_wick_ratio")
                and (lw2 / rng2) <= p("three_black_crows", "max_lower_wick_ratio")
                and lower_ratio <= p("three_black_crows", "max_lower_wick_ratio")
            ):
                add_hit("three_black_crows", i, 0.84, {"avg_body_ratio": round((body1 / rng1 + body2 / rng2 + body_ratio) / 3, 2)})

            if (
                allowed("three_inside_up")
                and _is_bear(c1)
                and _is_bull(c2)
                and _is_bull(c)
                and body1 > 0
                and o2 > cl1
                and cl2 < o1
                and (body2 / body1) <= p("three_inside_up", "max_child_parent_ratio")
                and cl > o1
            ):
                add_hit("three_inside_up", i, 0.80, {"confirm_close_above_c1_open": round(cl - o1, 4)})

            if (
                allowed("three_inside_down")
                and _is_bull(c1)
                and _is_bear(c2)
                and _is_bear(c)
                and body1 > 0
                and o2 < cl1
                and cl2 > o1
                and (body2 / body1) <= p("three_inside_down", "max_child_parent_ratio")
                and cl < o1
            ):
                add_hit("three_inside_down", i, 0.80, {"confirm_close_below_c1_open": round(o1 - cl, 4)})

        # ---- Five-candle patterns (4) ----
        if i >= 4:
            c1, c2, c3, c4 = bars[i - 4], bars[i - 3], bars[i - 2], bars[i - 1]
            o1, h1, l1, cl1, rng1, body1, _, _ = _metrics(c1)
            mids = [c2, c3, c4]
            mid_highs = [float(x.high) for x in mids]
            mid_lows = [float(x.low) for x in mids]
            mid_closes = [float(x.close) for x in mids]

            if (
                allowed("rising_three_methods")
                and _is_bull(c1)
                and _is_bull(c)
                and (body1 / rng1) >= p("rising_three_methods", "min_outer_body_range_ratio")
                and body_ratio >= p("rising_three_methods", "min_outer_body_range_ratio")
                and max(mid_highs) <= h1
                and min(mid_lows) >= l1
                and cl > cl1
            ):
                add_hit("rising_three_methods", i, 0.83, {"breakout_over_c1": round(cl - cl1, 4)})

            if (
                allowed("falling_three_methods")
                and _is_bear(c1)
                and _is_bear(c)
                and (body1 / rng1) >= p("falling_three_methods", "min_outer_body_range_ratio")
                and body_ratio >= p("falling_three_methods", "min_outer_body_range_ratio")
                and max(mid_highs) <= h1
                and min(mid_lows) >= l1
                and cl < cl1
            ):
                add_hit("falling_three_methods", i, 0.83, {"breakdown_under_c1": round(cl1 - cl, 4)})

            if (
                allowed("bullish_mat_hold")
                and _is_bull(c1)
                and _is_bull(c)
                and (body1 / rng1) >= p("bullish_mat_hold", "min_outer_body_range_ratio")
                and body_ratio >= p("bullish_mat_hold", "min_outer_body_range_ratio")
                and float(c2.open) >= cl1 * 0.995
                and min(mid_lows) > l1
                and mid_closes[2] < mid_closes[0]
                and cl > max(mid_highs)
            ):
                add_hit("bullish_mat_hold", i, 0.85, {"breakout_above_pullback": round(cl - max(mid_highs), 4)})

            if (
                allowed("bearish_mat_hold")
                and _is_bear(c1)
                and _is_bear(c)
                and (body1 / rng1) >= p("bearish_mat_hold", "min_outer_body_range_ratio")
                and body_ratio >= p("bearish_mat_hold", "min_outer_body_range_ratio")
                and float(c2.open) <= cl1 * 1.005
                and max(mid_highs) < h1
                and mid_closes[2] > mid_closes[0]
                and cl < min(mid_lows)
            ):
                add_hit("bearish_mat_hold", i, 0.85, {"breakdown_below_bounce": round(min(mid_lows) - cl, 4)})

    return hits
