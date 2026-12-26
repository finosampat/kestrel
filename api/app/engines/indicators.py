"""Deterministic technical indicator engine over OHLCV bars.

Computes:
- RSI(14)
- MACD(12, 26, 9) -> macd_line, macd_signal, macd_hist
- Volume SMA(20) & Relative Volume (RVOL)
- Cumulative/Rolling VWAP
- EMA(9), EMA(21), EMA(50), EMA(200)
- ATR(14)
- Bollinger Bands(20, 2.0) -> bb_upper, bb_middle, bb_lower
- ADX(14)
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

import numpy as np
import pandas as pd

from app.providers.base import CandleDTO


@dataclass(frozen=True)
class IndicatorRow:
    timestamp: datetime
    rsi_14: float | None
    macd_line: float | None
    macd_signal: float | None
    macd_hist: float | None
    volume_sma_20: float | None
    relative_volume: float | None
    vwap: float | None
    ema_9: float | None
    ema_21: float | None
    ema_50: float | None
    ema_200: float | None
    atr_14: float | None
    bb_upper: float | None
    bb_middle: float | None
    bb_lower: float | None
    adx_14: float | None


def _clean(val: float) -> float | None:
    if val is None or pd.isna(val) or np.isinf(val):
        return None
    return round(float(val), 4)


def compute_indicators(bars: list[CandleDTO]) -> list[IndicatorRow]:
    if not bars:
        return []

    df = pd.DataFrame(
        {
            "open": [float(b.open) for b in bars],
            "high": [float(b.high) for b in bars],
            "low": [float(b.low) for b in bars],
            "close": [float(b.close) for b in bars],
            "volume": [float(b.volume) for b in bars],
        }
    )

    close = df["close"]
    high = df["high"]
    low = df["low"]
    volume = df["volume"]

    # EMAs: 9, 21, 50, 200
    ema_9 = close.ewm(span=9, adjust=False).mean()
    ema_21 = close.ewm(span=21, adjust=False).mean()
    ema_50 = close.ewm(span=50, adjust=False).mean()
    ema_200 = close.ewm(span=200, adjust=False).mean()

    # RSI(14) via Wilder smoothing
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = (-delta).clip(lower=0.0)
    avg_gain = gain.ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0.0, np.nan)
    rsi_14 = 100.0 - (100.0 / (1.0 + rs))
    rsi_14 = rsi_14.where(avg_loss != 0.0, 100.0)
    rsi_14 = rsi_14.where(~((avg_gain == 0.0) & (avg_loss == 0.0)), 50.0)

    # MACD(12, 26, 9)
    ema_12 = close.ewm(span=12, adjust=False).mean()
    ema_26 = close.ewm(span=26, adjust=False).mean()
    macd_line = ema_12 - ema_26
    macd_signal = macd_line.ewm(span=9, adjust=False).mean()
    macd_hist = macd_line - macd_signal

    # Volume SMA(20) & Relative Volume
    vol_sma_20 = volume.rolling(window=20, min_periods=1).mean()
    rvol = volume / vol_sma_20.replace(0.0, np.nan)

    # Rolling 20-bar VWAP (typical price weighted by volume)
    typical_price = (high + low + close) / 3.0
    tp_vol = (typical_price * volume).rolling(window=20, min_periods=1).sum()
    vol_sum = volume.rolling(window=20, min_periods=1).sum().replace(0.0, np.nan)
    vwap = tp_vol / vol_sum

    # ATR(14) via Wilder smoothing
    prev_close = close.shift(1)
    tr = pd.concat(
        [
            high - low,
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    atr_14 = tr.ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()

    # Bollinger Bands(20, 2)
    bb_mid = close.rolling(window=20, min_periods=20).mean()
    bb_std = close.rolling(window=20, min_periods=20).std(ddof=0)
    bb_upper = bb_mid + 2.0 * bb_std
    bb_lower = bb_mid - 2.0 * bb_std

    # ADX(14)
    up_move = high.diff()
    down_move = -low.diff()
    plus_dm = pd.Series(
        np.where((up_move > down_move) & (up_move > 0), up_move, 0.0), index=df.index
    )
    minus_dm = pd.Series(
        np.where((down_move > up_move) & (down_move > 0), down_move, 0.0), index=df.index
    )
    tr_smooth = tr.ewm(alpha=1 / 14, min_periods=14, adjust=False).mean().replace(0.0, np.nan)
    plus_di = 100.0 * (plus_dm.ewm(alpha=1 / 14, min_periods=14, adjust=False).mean() / tr_smooth)
    minus_di = 100.0 * (minus_dm.ewm(alpha=1 / 14, min_periods=14, adjust=False).mean() / tr_smooth)
    di_sum = (plus_di + minus_di).replace(0.0, np.nan)
    dx = 100.0 * (plus_di - minus_di).abs() / di_sum
    adx_14 = dx.ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()

    results: list[IndicatorRow] = []
    for i, bar in enumerate(bars):
        results.append(
            IndicatorRow(
                timestamp=bar.timestamp,
                rsi_14=_clean(rsi_14.iloc[i]),
                macd_line=_clean(macd_line.iloc[i]),
                macd_signal=_clean(macd_signal.iloc[i]),
                macd_hist=_clean(macd_hist.iloc[i]),
                volume_sma_20=_clean(vol_sma_20.iloc[i]),
                relative_volume=_clean(rvol.iloc[i]),
                vwap=_clean(vwap.iloc[i]),
                ema_9=_clean(ema_9.iloc[i]),
                ema_21=_clean(ema_21.iloc[i]),
                ema_50=_clean(ema_50.iloc[i]),
                ema_200=_clean(ema_200.iloc[i]),
                atr_14=_clean(atr_14.iloc[i]),
                bb_upper=_clean(bb_upper.iloc[i]),
                bb_middle=_clean(bb_mid.iloc[i]),
                bb_lower=_clean(bb_lower.iloc[i]),
                adx_14=_clean(adx_14.iloc[i]),
            )
        )
    return results
