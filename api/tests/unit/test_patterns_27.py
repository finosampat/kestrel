"""Unit tests covering all 27 deterministic candlestick pattern detectors."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.engines.patterns import PATTERN_CATALOG, detect_patterns
from app.providers.base import CandleDTO


def _bars(ohlc_list: list[tuple[float, float, float, float]]) -> list[CandleDTO]:
    base = datetime(2026, 1, 1, 16, 0, tzinfo=UTC)
    out: list[CandleDTO] = []
    for i, (o, h, lo, c) in enumerate(ohlc_list):
        out.append(
            CandleDTO(
                ticker="TEST",
                timeframe="1d",
                timestamp=base + timedelta(days=i),
                open=Decimal(f"{o:.4f}"),
                high=Decimal(f"{h:.4f}"),
                low=Decimal(f"{lo:.4f}"),
                close=Decimal(f"{c:.4f}"),
                volume=1_000_000,
                vwap=Decimal(f"{(h + lo + c) / 3:.4f}"),
                source_code="simulated_deterministic",
                is_simulated=True,
            )
        )
    return out


DOWNTREND = [
    (115, 116, 112, 113),
    (113, 114, 109, 110),
    (110, 111, 105, 106),
    (106, 107, 101, 102),
]

UPTREND = [
    (90, 94, 89, 93),
    (93, 98, 92, 97),
    (97, 102, 96, 101),
    (101, 106, 100, 105),
]


def test_catalog_has_exact_27_patterns():
    assert len(PATTERN_CATALOG) == 27
    assert len({p.slug for p in PATTERN_CATALOG}) == 27


@pytest.mark.parametrize(
    ("expected_slug", "candles"),
    [
        # 1. Hammer
        ("hammer", DOWNTREND + [(101.0, 102.2, 95.0, 102.0)]),
        # 2. Inverted Hammer
        ("inverted_hammer", DOWNTREND + [(101.0, 108.0, 100.8, 102.0)]),
        # 3. Hanging Man
        ("hanging_man", UPTREND + [(106.0, 107.2, 100.0, 107.0)]),
        # 4. Shooting Star
        ("shooting_star", UPTREND + [(106.0, 113.0, 105.8, 107.0)]),
        # 5. Doji
        ("doji", [(100.0, 105.0, 95.0, 100.2)]),
        # 6. Dragonfly Doji
        ("dragonfly_doji", [(100.0, 100.3, 92.0, 100.1)]),
        # 7. Gravestone Doji
        ("gravestone_doji", [(100.0, 108.0, 99.8, 100.1)]),
        # 8. Marubozu
        ("marubozu", [(100.0, 110.2, 99.9, 110.0)]),
        # 9. Spinning Top
        ("spinning_top", [(100.0, 106.0, 94.0, 102.0)]),
        # 10. Bullish Engulfing
        ("bullish_engulfing", [(105.0, 106.0, 100.0, 101.0), (100.5, 108.0, 100.0, 107.0)]),
        # 11. Bearish Engulfing
        ("bearish_engulfing", [(101.0, 106.0, 100.0, 105.0), (105.5, 106.0, 98.0, 99.0)]),
        # 12. Bullish Harami
        ("bullish_harami", [(110.0, 111.0, 99.0, 100.0), (103.0, 106.0, 102.0, 105.0)]),
        # 13. Bearish Harami
        ("bearish_harami", [(100.0, 111.0, 99.0, 110.0), (107.0, 108.0, 104.0, 105.0)]),
        # 14. Piercing Line
        ("piercing_line", [(110.0, 111.0, 100.0, 100.0), (98.0, 108.0, 97.0, 107.0)]),
        # 15. Dark Cloud Cover
        ("dark_cloud_cover", [(100.0, 111.0, 99.0, 110.0), (112.0, 113.0, 102.0, 103.0)]),
        # 16. Tweezer Top
        ("tweezer_top", [(100.0, 110.0, 99.0, 108.0), (108.0, 110.1, 101.0, 102.0)]),
        # 17. Tweezer Bottom
        ("tweezer_bottom", [(108.0, 109.0, 100.0, 102.0), (102.0, 108.0, 100.1, 107.0)]),
        # 18. Morning Star
        (
            "morning_star",
            [
                (110.0, 111.0, 99.0, 100.0),
                (99.5, 101.5, 97.5, 99.8),
                (100.5, 108.5, 100.0, 107.5),
            ],
        ),
        # 19. Evening Star
        (
            "evening_star",
            [
                (100.0, 111.0, 99.0, 110.0),
                (110.5, 112.5, 108.5, 110.2),
                (109.5, 110.0, 101.5, 102.5),
            ],
        ),
        # 20. Three White Soldiers
        (
            "three_white_soldiers",
            [
                (100.0, 105.5, 99.5, 105.0),
                (104.0, 110.5, 103.5, 110.0),
                (109.0, 116.5, 108.5, 116.0),
            ],
        ),
        # 21. Three Black Crows
        (
            "three_black_crows",
            [
                (116.0, 116.5, 110.5, 111.0),
                (112.0, 112.5, 105.5, 106.0),
                (107.0, 107.5, 99.5, 100.0),
            ],
        ),
        # 22. Three Inside Up
        (
            "three_inside_up",
            [
                (110.0, 111.0, 99.0, 100.0),
                (103.0, 106.5, 102.0, 106.0),
                (106.0, 113.0, 105.5, 112.0),
            ],
        ),
        # 23. Three Inside Down
        (
            "three_inside_down",
            [
                (100.0, 111.0, 99.0, 110.0),
                (107.0, 108.0, 103.5, 104.0),
                (104.0, 104.5, 97.0, 98.0),
            ],
        ),
        # 24. Rising Three Methods
        (
            "rising_three_methods",
            [
                (100.0, 112.0, 99.0, 111.0),
                (110.0, 110.5, 107.0, 108.0),
                (108.0, 109.0, 105.0, 106.0),
                (106.0, 107.0, 103.0, 104.0),
                (105.0, 116.0, 104.5, 115.0),
            ],
        ),
        # 25. Falling Three Methods
        (
            "falling_three_methods",
            [
                (115.0, 116.0, 103.0, 104.0),
                (105.0, 108.0, 104.5, 107.0),
                (107.0, 110.0, 106.5, 109.0),
                (109.0, 112.0, 108.5, 111.0),
                (110.0, 110.5, 99.0, 100.0),
            ],
        ),
        # 26. Bullish Mat Hold
        (
            "bullish_mat_hold",
            [
                (100.0, 112.0, 99.0, 111.0),
                (111.5, 113.0, 109.0, 110.0),
                (110.0, 111.0, 107.0, 108.0),
                (108.0, 109.0, 105.0, 106.0),
                (107.0, 118.0, 106.5, 117.0),
            ],
        ),
        # 27. Bearish Mat Hold
        (
            "bearish_mat_hold",
            [
                (117.0, 118.0, 105.0, 106.0),
                (105.5, 108.0, 104.0, 107.0),
                (107.0, 110.0, 106.0, 109.0),
                (109.0, 112.0, 108.0, 111.0),
                (110.0, 110.5, 99.0, 100.0),
            ],
        ),
    ],
)
def test_each_of_27_patterns_detected(expected_slug: str, candles: list[tuple[float, float, float, float]]):
    hits = detect_patterns(_bars(candles), enabled_slugs={expected_slug})
    assert any(h.slug == expected_slug for h in hits), f"Expected pattern '{expected_slug}' not detected"


def test_configurable_threshold_overrides():
    # A candle with lower_wick / body = 2.5 triggers hammer at default 2.0, not at 3.5
    bars = _bars(DOWNTREND + [(101.0, 102.1, 98.5, 102.0)])
    default_hits = detect_patterns(bars, enabled_slugs={"hammer"})
    strict_hits = detect_patterns(
        bars,
        rule_params={"hammer": {"min_lower_wick_body_ratio": 3.5}},
        enabled_slugs={"hammer"},
    )
    assert len(default_hits) == 1
    assert len(strict_hits) == 0
