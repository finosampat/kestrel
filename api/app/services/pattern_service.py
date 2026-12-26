"""Deterministic pattern seeding, immutable rule versioning, and scan persistence."""

from __future__ import annotations

from datetime import UTC

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.engines.indicators import compute_indicators
from app.engines.patterns import PATTERN_CATALOG, detect_patterns, params_checksum
from app.engines.signals import generate_signals
from app.models.market import MarketSymbol
from app.models.patterns import (
    CandlestickPattern,
    DetectedPattern,
    PatternRule,
    PatternRuleVersion,
    TechnicalIndicator,
    TradingSignal,
)
from app.services.market_service import fetch_or_ingest_bars


async def seed_candlestick_patterns(db: AsyncSession) -> None:
    existing_patterns = {
        p.slug: p for p in (await db.execute(select(CandlestickPattern))).scalars().all()
    }
    for spec in PATTERN_CATALOG:
        pattern = existing_patterns.get(spec.slug)
        if pattern is None:
            pattern = CandlestickPattern(
                slug=spec.slug,
                name=spec.name,
                category=spec.category,
                direction=spec.direction,
                candle_count=spec.candle_count,
                description=spec.description,
                is_active=True,
            )
            db.add(pattern)
            await db.flush()
            existing_patterns[spec.slug] = pattern

        rule = (
            await db.execute(select(PatternRule).where(PatternRule.pattern_id == pattern.id))
        ).scalar_one_or_none()
        if rule is None:
            rule = PatternRule(
                pattern_id=pattern.id,
                name=f"{spec.name} Rule",
                is_enabled=True,
            )
            db.add(rule)
            await db.flush()
            ver = PatternRuleVersion(
                rule_id=rule.id,
                version_number=1,
                parameters=dict(spec.default_params),
                checksum=params_checksum(spec.default_params),
                notes="Initial deterministic v1 thresholds",
                is_immutable=True,
            )
            db.add(ver)
            await db.flush()
            rule.active_version_id = ver.id
    await db.flush()


async def create_immutable_rule_version(
    db: AsyncSession,
    rule_id: int,
    parameters: dict,
    notes: str = "",
) -> PatternRule | None:
    rule = (
        await db.execute(
            select(PatternRule)
            .options(selectinload(PatternRule.pattern), selectinload(PatternRule.versions))
            .where(PatternRule.id == rule_id)
        )
    ).scalar_one_or_none()
    if rule is None:
        return None

    next_num = max((v.version_number for v in rule.versions), default=0) + 1
    new_ver = PatternRuleVersion(
        rule_id=rule.id,
        version_number=next_num,
        parameters=parameters,
        checksum=params_checksum(parameters),
        notes=notes or f"Immutable rule version v{next_num}",
        is_immutable=True,
    )
    db.add(new_ver)
    await db.flush()
    rule.active_version_id = new_ver.id
    await db.commit()
    db.expire(rule)

    return (
        await db.execute(
            select(PatternRule)
            .options(selectinload(PatternRule.pattern), selectinload(PatternRule.versions))
            .where(PatternRule.id == rule_id)
            .execution_options(populate_existing=True)
        )
    ).scalar_one()


async def scan_symbol_timeframe(
    db: AsyncSession,
    symbol: MarketSymbol,
    timeframe: str = "1d",
    limit: int = 180,
) -> tuple[list[DetectedPattern], list[TradingSignal], str, bool]:
    bars, source = await fetch_or_ingest_bars(db, symbol, timeframe=timeframe, limit=limit)
    indicators = compute_indicators(bars)

    # Persist latest indicator bar idempotently
    if indicators:
        last_ind = indicators[-1]
        existing_ind = (
            await db.execute(
                select(TechnicalIndicator.id).where(
                    TechnicalIndicator.symbol_id == symbol.id,
                    TechnicalIndicator.timeframe == timeframe,
                    TechnicalIndicator.candle_timestamp == last_ind.timestamp,
                    TechnicalIndicator.source_code == source.code,
                )
            )
        ).scalar_one_or_none()
        if existing_ind is None:
            db.add(
                TechnicalIndicator(
                    symbol_id=symbol.id,
                    timeframe=timeframe,
                    candle_timestamp=last_ind.timestamp,
                    rsi_14=last_ind.rsi_14,
                    macd_line=last_ind.macd_line,
                    macd_signal=last_ind.macd_signal,
                    macd_hist=last_ind.macd_hist,
                    volume_sma_20=last_ind.volume_sma_20,
                    relative_volume=last_ind.relative_volume,
                    vwap=last_ind.vwap,
                    ema_9=last_ind.ema_9,
                    ema_21=last_ind.ema_21,
                    ema_50=last_ind.ema_50,
                    ema_200=last_ind.ema_200,
                    atr_14=last_ind.atr_14,
                    bb_upper=last_ind.bb_upper,
                    bb_middle=last_ind.bb_middle,
                    bb_lower=last_ind.bb_lower,
                    adx_14=last_ind.adx_14,
                    is_simulated=source.is_simulated,
                    source_code=source.code,
                )
            )

    # Load active rules & immutable versions
    rules = (
        await db.execute(
            select(PatternRule).options(
                selectinload(PatternRule.pattern),
                selectinload(PatternRule.versions),
            )
        )
    ).scalars().all()

    rule_params: dict[str, dict[str, float]] = {}
    enabled_slugs: set[str] = set()
    meta_by_slug: dict[str, tuple[int, int]] = {}  # slug -> (pattern_id, active_version_id)

    for r in rules:
        if not r.is_enabled:
            continue
        active_ver = next((v for v in r.versions if v.id == r.active_version_id), r.versions[0] if r.versions else None)
        if active_ver is None:
            continue
        slug = r.pattern.slug
        enabled_slugs.add(slug)
        rule_params[slug] = {k: float(v) for k, v in active_ver.parameters.items() if isinstance(v, (int, float))}
        meta_by_slug[slug] = (r.pattern_id, active_ver.id)

    hits = detect_patterns(bars, rule_params=rule_params, enabled_slugs=enabled_slugs)
    signals_gen = generate_signals(bars, indicators, hits)

    # Load existing detections to stay idempotent
    existing_rows = (
        await db.execute(
            select(DetectedPattern)
            .where(
                DetectedPattern.symbol_id == symbol.id,
                DetectedPattern.timeframe == timeframe,
                DetectedPattern.source_code == source.code,
            )
        )
    ).scalars().all()
    existing_keys = {
        (
            r.pattern_id,
            r.rule_version_id,
            r.candle_timestamp.replace(tzinfo=UTC) if r.candle_timestamp.tzinfo is None else r.candle_timestamp.astimezone(UTC),
        ): r
        for r in existing_rows
    }

    det_by_hit_key: dict[tuple[str, object], DetectedPattern] = {}
    persisted_detections: list[DetectedPattern] = []

    for hit in hits:
        pair = meta_by_slug.get(hit.slug)
        if pair is None:
            continue
        pattern_id, version_id = pair
        ts = hit.candle_timestamp.astimezone(UTC)
        key = (pattern_id, version_id, ts)
        det = existing_keys.get(key)
        if det is None:
            det = DetectedPattern(
                symbol_id=symbol.id,
                pattern_id=pattern_id,
                rule_version_id=version_id,
                timeframe=timeframe,
                candle_timestamp=ts,
                direction=hit.direction,
                confidence=hit.confidence,
                metrics=hit.metrics,
                is_simulated=source.is_simulated,
                source_code=source.code,
            )
            db.add(det)
            await db.flush()
            existing_keys[key] = det
        det_by_hit_key[(hit.slug, ts)] = det
        persisted_detections.append(det)

    # Persist generated signals idempotently by detected_pattern_id
    existing_sig_det_ids = set(
        (
            await db.execute(
                select(TradingSignal.detected_pattern_id).where(
                    TradingSignal.symbol_id == symbol.id,
                    TradingSignal.timeframe == timeframe,
                    TradingSignal.source_code == source.code,
                )
            )
        ).scalars().all()
    )

    persisted_signals: list[TradingSignal] = []
    for gen in signals_gen:
        ts = gen.signal_timestamp.astimezone(UTC)
        det = det_by_hit_key.get((gen.pattern_hit.slug, ts))
        if det is None or det.id in existing_sig_det_ids:
            continue
        sig = TradingSignal(
            symbol_id=symbol.id,
            detected_pattern_id=det.id,
            timeframe=timeframe,
            signal_timestamp=ts,
            direction=gen.direction,
            status="active",
            entry_price=gen.entry_price,
            stop_loss=gen.stop_loss,
            target_price=gen.target_price,
            risk_reward=gen.risk_reward,
            confidence=gen.confidence,
            rationale=gen.rationale,
            is_simulated=source.is_simulated,
            source_code=source.code,
        )
        db.add(sig)
        existing_sig_det_ids.add(det.id)
        persisted_signals.append(sig)

    await db.commit()

    # Reload with relationships for serialization
    loaded_dets = (
        await db.execute(
            select(DetectedPattern)
            .options(selectinload(DetectedPattern.pattern), selectinload(DetectedPattern.rule_version))
            .where(
                DetectedPattern.symbol_id == symbol.id,
                DetectedPattern.timeframe == timeframe,
                DetectedPattern.source_code == source.code,
            )
            .order_by(DetectedPattern.candle_timestamp.desc())
            .limit(100)
        )
    ).scalars().all()
    return list(loaded_dets), persisted_signals, source.code, source.is_simulated
