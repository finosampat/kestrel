"""Unit tests for Phase 5 calibrated walk-forward ML scorer and tool-grounded AI synthesizer."""

from __future__ import annotations

from app.engines.grounded_ai import AI_NARRATIVE_DISCLAIMER, synthesize_grounded_explanation
from app.engines.ml_scorer import (
    ML_DISCLAIMER,
    CalibratedModelArtifact,
    extract_feature_vector,
    score_features,
    train_calibrated_walk_forward_model,
)
from app.providers.simulated import DeterministicSimulatedProvider


def test_walk_forward_ml_training_is_deterministic_and_calibrated() -> None:
    provider = DeterministicSimulatedProvider()
    bars_map = {
        "AAPL": provider.generate_bars_sync("AAPL", "1d", limit=180),
        "MSFT": provider.generate_bars_sync("MSFT", "1d", limit=180),
    }

    res1 = train_calibrated_walk_forward_model(bars_map, horizon_bars=5)
    res2 = train_calibrated_walk_forward_model(bars_map, horizon_bars=5)

    assert res1["disclaimer"] == ML_DISCLAIMER
    assert set(res1["evaluations"].keys()) == {"train", "validation", "out_of_sample"}
    assert res1["evaluations"]["out_of_sample"] == res2["evaluations"]["out_of_sample"]
    oos = res1["evaluations"]["out_of_sample"]
    assert oos["sample_size"] > 0
    assert 0.0 <= oos["brier_score"] <= 1.0
    assert 0.0 <= oos["roc_auc"] <= 1.0

    # Verify scoring produces valid calibrated probability in [0, 1]
    artifact = CalibratedModelArtifact.from_dict(res1["artifact"])
    feat = extract_feature_vector(bars_map["AAPL"][-1], None, None)
    scored = score_features(artifact, feat)
    assert 0.0 <= scored["calibrated_probability"] <= 1.0
    assert len(scored["top_drivers"]) == 5


def test_grounded_explanation_cites_deterministic_inputs_and_never_guarantees() -> None:
    brief = synthesize_grounded_explanation(
        symbol="AAPL",
        timeframe="1d",
        is_simulated=True,
        source_code="simulated_deterministic",
        latest_bar={"close": 228.5, "timestamp": "2026-12-24T21:00:00Z"},
        latest_indicator={"rsi_14": 36.2, "ema_9": 229.0, "ema_21": 226.5, "macd_hist": 0.45, "relative_volume": 1.4, "adx_14": 24.0},
        recent_detections=[
            {
                "pattern_name": "Hammer",
                "direction": "bullish",
                "candle_timestamp": "2026-12-24T21:00:00Z",
                "confidence": 0.78,
                "rule_version_number": 1,
            }
        ],
        active_signals=[
            {
                "direction": "bullish",
                "pattern_name": "Hammer",
                "entry_price": 228.5,
                "stop_loss": 223.0,
                "target_price": 239.5,
                "risk_reward": 2.0,
            }
        ],
        ml_score={"calibrated_probability": 0.62},
        knowledge_sources=[{"title": "KESTREL Pattern Rulebook v1", "source_type": "rulebook", "uri": "docs/pattern-rulebook"}],
        question="What is the risk/reward setup?",
    )

    assert "SIMULATED DATA" in brief["summary"]
    assert "$228.50" in brief["summary"]
    assert "62.0%" in brief["summary"]
    assert brief["disclaimer"] == AI_NARRATIVE_DISCLAIMER
    assert len(brief["citations"]) == 1
    assert len(brief["prompt_hash"]) == 64
