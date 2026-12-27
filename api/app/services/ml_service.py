"""Phase 5 ML model registry, feature snapshots, and tool-grounded AI analysis service."""

from __future__ import annotations

import asyncio
from dataclasses import asdict

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.engines.grounded_ai import synthesize_grounded_explanation
from app.engines.indicators import compute_indicators
from app.engines.ml_scorer import (
    ML_DISCLAIMER,
    CalibratedModelArtifact,
    extract_feature_vector,
    score_features,
    train_calibrated_walk_forward_model,
)
from app.engines.patterns import detect_patterns
from app.engines.signals import generate_signals
from app.models.governance import AIAnalysisLog, KnowledgeSource
from app.models.learning import FeatureSnapshot, ModelEvaluation, ModelRegistry
from app.models.market import MarketSymbol
from app.providers.base import CORE_SIMULATED_TICKERS, CandleDTO
from app.services.market_service import fetch_or_ingest_bars, get_symbol_by_ticker

DEFAULT_MODEL_NAME = "kestrel-signal-ranker-l2"


async def seed_knowledge_sources(db: AsyncSession) -> list[KnowledgeSource]:
    existing = (await db.execute(select(KnowledgeSource))).scalars().all()
    by_title = {k.title: k for k in existing}
    defaults = [
        (
            "KESTREL 27-Pattern Deterministic Rulebook v1",
            "rulebook",
            "docs/pattern-rulebook",
            {"patterns": 27, "deterministic_only": True},
        ),
        (
            "KESTREL Technical Indicator & Regime Reference",
            "technical_reference",
            "docs/architecture.md",
            {"indicators": ["RSI14", "MACD", "RVOL", "VWAP", "EMA", "ATR14", "BB", "ADX14"]},
        ),
    ]
    for title, stype, uri, meta in defaults:
        if title not in by_title:
            ks = KnowledgeSource(title=title, source_type=stype, uri=uri, metadata_json=meta)
            db.add(ks)
            by_title[title] = ks
    await db.flush()
    return list(by_title.values())


async def train_and_register_model(
    db: AsyncSession,
    symbols: list[str] | None = None,
    timeframe: str = "1d",
    limit: int = 180,
    horizon_bars: int = 5,
    name: str = DEFAULT_MODEL_NAME,
) -> dict:
    tickers = [t.strip().upper() for t in (symbols or list(CORE_SIMULATED_TICKERS[:4])) if t.strip()]
    if not tickers:
        tickers = list(CORE_SIMULATED_TICKERS[:4])

    sym_rows = (
        await db.execute(select(MarketSymbol).where(MarketSymbol.ticker.in_(tickers)))
    ).scalars().all()
    sym_by_ticker = {s.ticker: s for s in sym_rows}
    missing = [t for t in tickers if t not in sym_by_ticker]
    if missing:
        raise ValueError(f"Unknown symbols: {', '.join(missing)}")

    bars_by_symbol: dict[str, list[CandleDTO]] = {}
    is_simulated = True
    for ticker in tickers:
        bars, src = await fetch_or_ingest_bars(db, sym_by_ticker[ticker], timeframe=timeframe, limit=limit)
        bars_by_symbol[ticker] = bars
        is_simulated = src.is_simulated

    result = await asyncio.to_thread(
        train_calibrated_walk_forward_model, bars_by_symbol, horizon_bars
    )

    existing_count = len(
        (await db.execute(select(ModelRegistry.id).where(ModelRegistry.name == name))).scalars().all()
    )
    version_str = f"v1.{existing_count}.0"

    model_row = ModelRegistry(
        name=name,
        version=version_str,
        model_type="calibrated_l2_logistic_platt",
        artifact_uri=f"kestrel://models/{name}/{version_str}",
        status="active",
    )
    db.add(model_row)
    await db.flush()

    for split_name in ("train", "validation", "out_of_sample"):
        metrics_payload = {
            **result["evaluations"][split_name],
            "symbols": tickers,
            "timeframe": timeframe,
            "horizon_bars": horizon_bars,
            "is_simulated": is_simulated,
        }
        if split_name == "train":
            metrics_payload["artifact"] = result["artifact"]
        db.add(
            ModelEvaluation(
                model_id=model_row.id,
                split_type=split_name,
                metrics=metrics_payload,
            )
        )

    for snap in result["snapshots_sample"]:
        sym = sym_by_ticker.get(snap["ticker"])
        if sym is not None:
            db.add(
                FeatureSnapshot(
                    symbol_id=sym.id,
                    timeframe=timeframe,
                    snapshot_at=snap["timestamp"],
                    features=snap["features"],
                    is_simulated=is_simulated,
                )
            )

    await db.commit()
    await db.refresh(model_row)
    return await _serialize_model(db, model_row)


async def _serialize_model(db: AsyncSession, model: ModelRegistry) -> dict:
    evals = (
        await db.execute(
            select(ModelEvaluation).where(ModelEvaluation.model_id == model.id)
        )
    ).scalars().all()
    eval_map: dict[str, dict] = {}
    is_sim = True
    symbols: list[str] = []
    timeframe = "1d"
    for ev in evals:
        m = dict(ev.metrics or {})
        is_sim = bool(m.get("is_simulated", is_sim))
        if m.get("symbols"):
            symbols = list(m["symbols"])
        if m.get("timeframe"):
            timeframe = str(m["timeframe"])
        # Do not leak raw weight arrays into list summary
        m.pop("artifact", None)
        eval_map[ev.split_type] = m

    return {
        "id": model.id,
        "name": model.name,
        "version": model.version,
        "model_type": model.model_type,
        "artifact_uri": model.artifact_uri,
        "status": model.status,
        "is_simulated": is_sim,
        "symbols": symbols,
        "timeframe": timeframe,
        "evaluations": eval_map,
        "created_at": model.created_at.isoformat().replace("+00:00", "Z"),
        "disclaimer": ML_DISCLAIMER,
    }


async def list_registered_models(db: AsyncSession) -> list[dict]:
    models = (await db.execute(select(ModelRegistry).order_by(desc(ModelRegistry.id)))).scalars().all()
    return [await _serialize_model(db, m) for m in models]


async def _load_latest_artifact(db: AsyncSession) -> tuple[ModelRegistry, CalibratedModelArtifact] | None:
    model = (
        await db.execute(select(ModelRegistry).order_by(desc(ModelRegistry.id)).limit(1))
    ).scalar_one_or_none()
    if model is None:
        return None
    train_eval = (
        await db.execute(
            select(ModelEvaluation).where(
                ModelEvaluation.model_id == model.id,
                ModelEvaluation.split_type == "train",
            )
        )
    ).scalar_one_or_none()
    if train_eval is None or "artifact" not in (train_eval.metrics or {}):
        return None
    return model, CalibratedModelArtifact.from_dict(train_eval.metrics["artifact"])


async def score_symbol_latest(
    db: AsyncSession,
    ticker: str,
    timeframe: str = "1d",
) -> dict:
    sym = await get_symbol_by_ticker(db, ticker)
    if sym is None:
        raise ValueError(f"Symbol '{ticker}' not found")

    bars, src = await fetch_or_ingest_bars(db, sym, timeframe=timeframe, limit=180)
    if not bars:
        raise ValueError(f"No bars available for {ticker}")

    indicators = compute_indicators(bars)
    hits = detect_patterns(bars)
    latest_hit = hits[-1] if hits and hits[-1].candle_index >= len(bars) - 3 else None
    feat = extract_feature_vector(bars[-1], indicators[-1], latest_hit)

    loaded = await _load_latest_artifact(db)
    if loaded is None:
        await train_and_register_model(db)
        loaded = await _load_latest_artifact(db)
    assert loaded is not None
    model, artifact = loaded
    scored = score_features(artifact, feat)

    return {
        "symbol": sym.ticker,
        "timeframe": timeframe,
        "model_id": model.id,
        "model_name": model.name,
        "model_version": model.version,
        "is_simulated": src.is_simulated,
        "source_code": src.code,
        "features": feat,
        **scored,
    }


async def explain_symbol_analysis(
    db: AsyncSession,
    ticker: str,
    timeframe: str = "1d",
    question: str = "",
    user_id: int | None = None,
) -> dict:
    sym = await get_symbol_by_ticker(db, ticker)
    if sym is None:
        raise ValueError(f"Symbol '{ticker}' not found")

    bars, src = await fetch_or_ingest_bars(db, sym, timeframe=timeframe, limit=180)
    indicators = compute_indicators(bars)
    hits = detect_patterns(bars)
    signals = generate_signals(bars, indicators, hits)

    latest_bar = (
        {
            "timestamp": bars[-1].timestamp.isoformat().replace("+00:00", "Z"),
            "open": float(bars[-1].open),
            "high": float(bars[-1].high),
            "low": float(bars[-1].low),
            "close": float(bars[-1].close),
            "volume": bars[-1].volume,
        }
        if bars
        else None
    )
    latest_ind = asdict(indicators[-1]) if indicators else None
    recent_dets = [
        {
            "pattern_slug": h.slug,
            "pattern_name": h.name,
            "direction": h.direction,
            "candle_timestamp": h.candle_timestamp.isoformat().replace("+00:00", "Z"),
            "confidence": h.confidence,
            "rule_version_number": 1,
        }
        for h in reversed(hits[-5:])
    ]
    recent_sigs = [
        {
            "direction": s.direction,
            "pattern_name": s.pattern_hit.name,
            "entry_price": float(s.entry_price),
            "stop_loss": float(s.stop_loss),
            "target_price": float(s.target_price),
            "risk_reward": s.risk_reward,
            "confidence": s.confidence,
        }
        for s in reversed(signals[-3:])
    ]

    ml_score = await score_symbol_latest(db, sym.ticker, timeframe=timeframe)
    ks_rows = await seed_knowledge_sources(db)
    ks_dicts = [
        {"id": k.id, "title": k.title, "source_type": k.source_type, "uri": k.uri}
        for k in ks_rows
    ]

    brief = synthesize_grounded_explanation(
        symbol=sym.ticker,
        timeframe=timeframe,
        is_simulated=src.is_simulated,
        source_code=src.code,
        latest_bar=latest_bar,
        latest_indicator=latest_ind,
        recent_detections=recent_dets,
        active_signals=recent_sigs,
        ml_score=ml_score,
        knowledge_sources=ks_dicts,
        question=question,
    )

    log_entry = AIAnalysisLog(
        user_id=user_id,
        symbol_id=sym.id,
        knowledge_source_id=ks_rows[0].id if ks_rows else None,
        prompt_hash=brief["prompt_hash"],
        response_summary=brief["summary"],
        model_name=brief["model_name"],
    )
    db.add(log_entry)
    await db.commit()
    await db.refresh(log_entry)
    brief["log_id"] = log_entry.id
    return brief


async def list_analysis_logs(db: AsyncSession, symbol: str | None = None, limit: int = 20) -> list[dict]:
    stmt = (
        select(AIAnalysisLog, MarketSymbol.ticker)
        .outerjoin(MarketSymbol, MarketSymbol.id == AIAnalysisLog.symbol_id)
        .order_by(desc(AIAnalysisLog.id))
        .limit(limit)
    )
    if symbol:
        stmt = stmt.where(MarketSymbol.ticker == symbol.strip().upper())
    rows = (await db.execute(stmt)).all()
    return [
        {
            "id": log.id,
            "symbol": ticker,
            "model_name": log.model_name,
            "prompt_hash": log.prompt_hash,
            "response_summary": log.response_summary,
            "created_at": log.created_at.isoformat().replace("+00:00", "Z"),
        }
        for log, ticker in rows
    ]
