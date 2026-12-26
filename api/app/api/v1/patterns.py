from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.models.market import MarketSymbol
from app.models.patterns import CandlestickPattern, DetectedPattern, PatternRule
from app.providers.registry import get_active_provider
from app.schemas.patterns import (
    CandlestickPatternOut,
    DetectedPatternOut,
    PatternRuleOut,
    PatternRuleVersionOut,
)

router = APIRouter(prefix="/patterns", tags=["patterns"])


@router.get("", response_model=list[CandlestickPatternOut])
async def list_patterns(db: AsyncSession = Depends(get_db)) -> list[CandlestickPatternOut]:
    patterns = (
        await db.execute(select(CandlestickPattern).order_by(CandlestickPattern.name.asc()))
    ).scalars().all()
    rules = (
        await db.execute(select(PatternRule).options(selectinload(PatternRule.versions)))
    ).scalars().all()
    rule_by_pid = {r.pattern_id: r for r in rules}
    out: list[CandlestickPatternOut] = []
    for p in patterns:
        rule = rule_by_pid.get(p.id)
        active_ver = None
        if rule and rule.versions:
            active_ver = next((v for v in rule.versions if v.id == rule.active_version_id), rule.versions[0])
        out.append(
            CandlestickPatternOut(
                id=p.id,
                slug=p.slug,
                name=p.name,
                category=p.category,
                direction=p.direction,
                candle_count=p.candle_count,
                description=p.description,
                is_active=p.is_active,
                rule_id=rule.id if rule else None,
                active_version_number=active_ver.version_number if active_ver else None,
                parameters=active_ver.parameters if active_ver else {},
            )
        )
    return out


@router.get("/rules", response_model=list[PatternRuleOut])
async def list_pattern_rules(db: AsyncSession = Depends(get_db)) -> list[PatternRuleOut]:
    rules = (
        await db.execute(
            select(PatternRule)
            .options(selectinload(PatternRule.pattern), selectinload(PatternRule.versions))
            .order_by(PatternRule.id.asc())
        )
    ).scalars().all()
    out: list[PatternRuleOut] = []
    for r in rules:
        versions_out = [
            PatternRuleVersionOut(
                id=v.id,
                rule_id=v.rule_id,
                version_number=v.version_number,
                parameters=v.parameters,
                checksum=v.checksum,
                notes=v.notes,
                is_immutable=v.is_immutable,
                created_at=v.created_at,
            )
            for v in r.versions
        ]
        active = next((v for v in versions_out if v.id == r.active_version_id), versions_out[0] if versions_out else None)
        out.append(
            PatternRuleOut(
                id=r.id,
                pattern_id=r.pattern_id,
                pattern_slug=r.pattern.slug,
                pattern_name=r.pattern.name,
                direction=r.pattern.direction,
                category=r.pattern.category,
                candle_count=r.pattern.candle_count,
                name=r.name,
                is_enabled=r.is_enabled,
                active_version_id=r.active_version_id,
                active_version=active,
                versions=versions_out,
            )
        )
    return out


@router.get("/detections", response_model=list[DetectedPatternOut])
async def list_detections(
    symbol: str = Query(default="AAPL"),
    timeframe: str = Query(default="1d"),
    direction: str = Query(default=""),
    pattern_slug: str = Query(default=""),
    limit: int = Query(default=100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
) -> list[DetectedPatternOut]:
    provider = get_active_provider()
    sym = (
        await db.execute(select(MarketSymbol).where(MarketSymbol.ticker == symbol.upper().strip()))
    ).scalar_one_or_none()
    if sym is None:
        return []
    stmt = (
        select(DetectedPattern)
        .options(selectinload(DetectedPattern.pattern), selectinload(DetectedPattern.rule_version))
        .where(
            DetectedPattern.symbol_id == sym.id,
            DetectedPattern.timeframe == timeframe,
            DetectedPattern.source_code == provider.source_code,
            DetectedPattern.is_simulated.is_(provider.is_simulated),
        )
    )
    if direction.strip():
        stmt = stmt.where(DetectedPattern.direction == direction.strip().lower())
    if pattern_slug.strip():
        stmt = stmt.join(CandlestickPattern).where(CandlestickPattern.slug == pattern_slug.strip().lower())
    stmt = stmt.order_by(desc(DetectedPattern.candle_timestamp)).limit(limit)
    rows = (await db.execute(stmt)).scalars().all()
    return [
        DetectedPatternOut(
            id=r.id,
            symbol=sym.ticker,
            pattern_slug=r.pattern.slug,
            pattern_name=r.pattern.name,
            category=r.pattern.category,
            direction=r.direction,
            timeframe=r.timeframe,
            candle_timestamp=r.candle_timestamp,
            time=int(r.candle_timestamp.timestamp()),
            confidence=r.confidence,
            rule_version_id=r.rule_version_id,
            rule_version_number=r.rule_version.version_number,
            metrics=r.metrics,
            is_simulated=r.is_simulated,
            source_code=r.source_code,
        )
        for r in rows
    ]
