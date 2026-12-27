"""Deterministic walk-forward calibrated ML scorer (pure NumPy L2 Logistic + Platt calibration).

Hard rules:
- Strictly chronological train (60%) / validation (20%) / out_of_sample (20%) splits.
- Scaler fit ONLY on train; weights fit ONLY on train; Platt calibration fit ONLY on validation;
  out-of-sample metrics evaluated on unseen chronological tail.
- Never used for candlestick pattern detection (patterns remain 100% deterministic math).
- Never presents calibrated probabilities as guaranteed future results.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from app.engines.indicators import IndicatorRow, compute_indicators
from app.engines.patterns import PatternHit, detect_patterns
from app.providers.base import CandleDTO

ML_DISCLAIMER = (
    "Probabilistic ML ranking score calibrated on historical/simulated data for research only. "
    "Model scores are not guaranteed predictions of future market outcomes."
)

FEATURE_NAMES: tuple[str, ...] = (
    "rsi_14_norm",
    "macd_hist_atr",
    "relative_volume",
    "ema_9_21_spread_pct",
    "ema_21_50_spread_pct",
    "adx_14_norm",
    "atr_pct",
    "bb_pct_b",
    "pattern_confidence",
    "direction_sign",
)


@dataclass(frozen=True)
class CalibratedModelArtifact:
    feature_names: tuple[str, ...]
    means: list[float]
    stds: list[float]
    weights: list[float]
    bias: float
    platt_a: float
    platt_b: float

    def to_dict(self) -> dict:
        return {
            "feature_names": list(self.feature_names),
            "means": [round(x, 6) for x in self.means],
            "stds": [round(x, 6) for x in self.stds],
            "weights": [round(x, 6) for x in self.weights],
            "bias": round(self.bias, 6),
            "platt_a": round(self.platt_a, 6),
            "platt_b": round(self.platt_b, 6),
        }

    @classmethod
    def from_dict(cls, data: dict) -> CalibratedModelArtifact:
        return cls(
            feature_names=tuple(data.get("feature_names", FEATURE_NAMES)),
            means=[float(x) for x in data["means"]],
            stds=[float(x) for x in data["stds"]],
            weights=[float(x) for x in data["weights"]],
            bias=float(data["bias"]),
            platt_a=float(data.get("platt_a", 1.0)),
            platt_b=float(data.get("platt_b", 0.0)),
        )


def _sigmoid(z: np.ndarray) -> np.ndarray:
    clipped = np.clip(z, -30.0, 30.0)
    return 1.0 / (1.0 + np.exp(-clipped))


def extract_feature_vector(
    bar: CandleDTO,
    ind: IndicatorRow | None,
    hit: PatternHit | None = None,
) -> dict[str, float]:
    """Extract strictly causal tabular features for a bar + indicator + optional pattern hit."""
    close = max(float(bar.close), 0.01)
    atr = (ind.atr_14 if ind and ind.atr_14 else max(float(bar.high) - float(bar.low), close * 0.015))
    rsi_norm = ((ind.rsi_14 if ind and ind.rsi_14 is not None else 50.0) - 50.0) / 50.0
    macd_hist_atr = (ind.macd_hist if ind and ind.macd_hist is not None else 0.0) / max(atr, 0.01)
    rvol = min(5.0, float(ind.relative_volume if ind and ind.relative_volume is not None else 1.0))

    ema9 = ind.ema_9 if ind and ind.ema_9 is not None else close
    ema21 = ind.ema_21 if ind and ind.ema_21 is not None else close
    ema50 = ind.ema_50 if ind and ind.ema_50 is not None else close
    ema_9_21 = ((ema9 - ema21) / close) * 100.0
    ema_21_50 = ((ema21 - ema50) / close) * 100.0

    adx_norm = (ind.adx_14 if ind and ind.adx_14 is not None else 20.0) / 50.0
    atr_pct = (atr / close) * 100.0

    bb_upper = ind.bb_upper if ind and ind.bb_upper is not None else close * 1.02
    bb_lower = ind.bb_lower if ind and ind.bb_lower is not None else close * 0.98
    bb_width = max(bb_upper - bb_lower, 0.01)
    bb_pct_b = max(-0.5, min(1.5, (close - bb_lower) / bb_width))

    pat_conf = float(hit.confidence) if hit is not None else 0.55
    dir_sign = 1.0 if (hit is None or hit.direction == "bullish") else (-1.0 if hit.direction == "bearish" else 0.0)

    return {
        "rsi_14_norm": round(rsi_norm, 5),
        "macd_hist_atr": round(max(-5.0, min(5.0, macd_hist_atr)), 5),
        "relative_volume": round(rvol, 5),
        "ema_9_21_spread_pct": round(ema_9_21, 5),
        "ema_21_50_spread_pct": round(ema_21_50, 5),
        "adx_14_norm": round(adx_norm, 5),
        "atr_pct": round(atr_pct, 5),
        "bb_pct_b": round(bb_pct_b, 5),
        "pattern_confidence": round(pat_conf, 5),
        "direction_sign": dir_sign,
    }


def _dict_to_array(feat: dict[str, float]) -> np.ndarray:
    return np.array([float(feat[name]) for name in FEATURE_NAMES], dtype=np.float64)


def _fit_l2_logistic(
    X: np.ndarray,
    y: np.ndarray,
    l2_reg: float = 1.0,
    lr: float = 0.15,
    epochs: int = 350,
) -> tuple[np.ndarray, float]:
    n, d = X.shape
    w = np.zeros(d, dtype=np.float64)
    b = 0.0
    if n == 0:
        return w, b
    for _ in range(epochs):
        preds = _sigmoid(X @ w + b)
        err = preds - y
        grad_w = (X.T @ err) / n + (l2_reg / max(n, 1)) * w
        grad_b = float(np.mean(err))
        w -= lr * grad_w
        b -= lr * grad_b
    return w, b


def _fit_platt_scaling(
    raw_logits: np.ndarray,
    y: np.ndarray,
    lr: float = 0.1,
    epochs: int = 200,
) -> tuple[float, float]:
    if len(raw_logits) < 4 or len(set(y.tolist())) < 2:
        return 1.0, 0.0
    a = 1.0
    b = 0.0
    for _ in range(epochs):
        preds = _sigmoid(a * raw_logits + b)
        err = preds - y
        grad_a = float(np.mean(err * raw_logits)) + 0.05 * (a - 1.0)
        grad_b = float(np.mean(err))
        a = max(0.1, min(5.0, a - lr * grad_a))
        b = max(-3.0, min(3.0, b - lr * grad_b))
    return a, b


def _roc_auc(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    pos = y_prob[y_true == 1]
    neg = y_prob[y_true == 0]
    if len(pos) == 0 or len(neg) == 0:
        return 0.5
    wins = 0.0
    for p in pos:
        wins += float(np.sum(p > neg)) + 0.5 * float(np.sum(p == neg))
    return round(wins / (len(pos) * len(neg)), 4)


def _calibration_ece(y_true: np.ndarray, y_prob: np.ndarray, bins: int = 5) -> float:
    if len(y_true) == 0:
        return 0.0
    ece = 0.0
    edges = np.linspace(0.0, 1.0, bins + 1)
    for k in range(bins):
        lo, hi = edges[k], edges[k + 1]
        mask = (y_prob >= lo) & (y_prob <= hi if k == bins - 1 else y_prob < hi)
        if not np.any(mask):
            continue
        acc = float(np.mean(y_true[mask]))
        conf = float(np.mean(y_prob[mask]))
        ece += (float(np.sum(mask)) / len(y_true)) * abs(acc - conf)
    return round(ece, 4)


def evaluate_predictions(y_true: np.ndarray, y_prob: np.ndarray) -> dict:
    n = len(y_true)
    if n == 0:
        return {
            "sample_size": 0,
            "base_rate": 0.0,
            "accuracy": 0.0,
            "roc_auc": 0.5,
            "brier_score": 0.25,
            "log_loss": 0.6931,
            "ece": 0.0,
        }
    eps = 1e-6
    p_clip = np.clip(y_prob, eps, 1.0 - eps)
    preds = (y_prob >= 0.5).astype(np.float64)
    acc = float(np.mean(preds == y_true))
    brier = float(np.mean((y_prob - y_true) ** 2))
    ll = float(-np.mean(y_true * np.log(p_clip) + (1.0 - y_true) * np.log(1.0 - p_clip)))
    return {
        "sample_size": int(n),
        "base_rate": round(float(np.mean(y_true)), 4),
        "accuracy": round(acc, 4),
        "roc_auc": _roc_auc(y_true, y_prob),
        "brier_score": round(brier, 4),
        "log_loss": round(ll, 4),
        "ece": _calibration_ece(y_true, y_prob),
    }


def score_features(artifact: CalibratedModelArtifact, feat: dict[str, float]) -> dict:
    """Compute calibrated probability and top feature contributions for a feature dict."""
    x = _dict_to_array(feat)
    means = np.array(artifact.means, dtype=np.float64)
    stds = np.array(artifact.stds, dtype=np.float64)
    weights = np.array(artifact.weights, dtype=np.float64)
    z_vec = (x - means) / np.where(stds > 1e-8, stds, 1.0)
    raw_logit = float(np.dot(z_vec, weights) + artifact.bias)
    cal_logit = artifact.platt_a * raw_logit + artifact.platt_b
    prob = float(1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, cal_logit)))))

    contribs = [
        {"feature": name, "contribution": round(float(z_vec[i] * weights[i]), 4)}
        for i, name in enumerate(artifact.feature_names)
    ]
    contribs.sort(key=lambda item: abs(item["contribution"]), reverse=True)
    return {
        "calibrated_probability": round(prob, 4),
        "raw_logit": round(raw_logit, 4),
        "top_drivers": contribs[:5],
        "disclaimer": ML_DISCLAIMER,
    }


def train_calibrated_walk_forward_model(
    bars_by_symbol: dict[str, list[CandleDTO]],
    horizon_bars: int = 5,
    train_ratio: float = 0.60,
    validation_ratio: float = 0.20,
) -> dict:
    """Build chronological labeled snapshots across symbols, train L2 logistic + Platt calibration."""
    samples: list[tuple] = []  # (timestamp, ticker, feat_dict, label)

    for ticker, raw_bars in sorted(bars_by_symbol.items()):
        bars = sorted(raw_bars, key=lambda b: b.timestamp)
        if len(bars) < horizon_bars + 25:
            continue
        indicators = compute_indicators(bars)
        hits = detect_patterns(bars)
        hit_by_idx: dict[int, PatternHit] = {}
        for h in hits:
            prev = hit_by_idx.get(h.candle_index)
            if prev is None or h.confidence > prev.confidence:
                hit_by_idx[h.candle_index] = h

        for idx in range(20, len(bars) - horizon_bars):
            bar = bars[idx]
            ind = indicators[idx]
            hit = hit_by_idx.get(idx)
            feat = extract_feature_vector(bar, ind, hit)

            close_now = float(bar.close)
            close_fut = float(bars[idx + horizon_bars].close)
            atr = ind.atr_14 if ind.atr_14 else close_now * 0.015
            dir_sign = 1.0 if (hit is None or hit.direction != "bearish") else -1.0
            fwd_move = (close_fut - close_now) * dir_sign
            label = 1.0 if fwd_move >= (0.35 * atr) else 0.0
            samples.append((bar.timestamp, ticker, feat, label))

    # Strict chronological ordering across all symbols
    samples.sort(key=lambda item: (item[0], item[1]))
    n = len(samples)
    if n < 30:
        raise ValueError(f"At least 30 chronological snapshots required for ML training (got {n})")

    train_end = max(15, int(round(n * train_ratio)))
    val_end = max(train_end + 6, int(round(n * (train_ratio + validation_ratio))))
    if val_end >= n - 5:
        val_end = n - 6

    X_all = np.vstack([_dict_to_array(s[2]) for s in samples])
    y_all = np.array([s[3] for s in samples], dtype=np.float64)

    X_train, y_train = X_all[:train_end], y_all[:train_end]
    X_val, y_val = X_all[train_end:val_end], y_all[train_end:val_end]
    X_oos, y_oos = X_all[val_end:], y_all[val_end:]

    # Fit scaler strictly on train split (zero leakage)
    means = np.mean(X_train, axis=0)
    stds = np.std(X_train, axis=0)
    stds_safe = np.where(stds > 1e-8, stds, 1.0)

    X_train_z = (X_train - means) / stds_safe
    X_val_z = (X_val - means) / stds_safe
    X_oos_z = (X_oos - means) / stds_safe

    weights, bias = _fit_l2_logistic(X_train_z, y_train)
    val_logits = X_val_z @ weights + bias
    platt_a, platt_b = _fit_platt_scaling(val_logits, y_val)

    artifact = CalibratedModelArtifact(
        feature_names=FEATURE_NAMES,
        means=means.tolist(),
        stds=stds_safe.tolist(),
        weights=weights.tolist(),
        bias=bias,
        platt_a=platt_a,
        platt_b=platt_b,
    )

    p_train = _sigmoid(platt_a * (X_train_z @ weights + bias) + platt_b)
    p_val = _sigmoid(platt_a * val_logits + platt_b)
    p_oos = _sigmoid(platt_a * (X_oos_z @ weights + bias) + platt_b)

    return {
        "artifact": artifact.to_dict(),
        "evaluations": {
            "train": evaluate_predictions(y_train, p_train),
            "validation": evaluate_predictions(y_val, p_val),
            "out_of_sample": evaluate_predictions(y_oos, p_oos),
        },
        "snapshots_sample": [
            {
                "timestamp": s[0],
                "ticker": s[1],
                "features": s[2],
            }
            for s in samples[-25:]
        ],
        "disclaimer": ML_DISCLAIMER,
    }
