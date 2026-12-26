from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.market import MarketSymbol
from app.models.patterns import CandlestickPattern, DetectedPattern, TradingSignal
from app.providers.registry import get_active_provider
from app.schemas.signals import TradingSignalOut

router = APIRouter(prefix="/signals", tags=["signals"])


@router.get("", response_model=list[TradingSignalOut])
async def list_signals(
    symbol: str = Query(default=""),
    timeframe: str = Query(default="1d"),
    direction: str = Query(default=""),
    status_filter: str = Query(default="", alias="status"),
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
) -> list[TradingSignalOut]:
    provider = get_active_provider()
    stmt = (
        select(TradingSignal, MarketSymbol.ticker, CandlestickPattern.slug, CandlestickPattern.name)
        .join(MarketSymbol, TradingSignal.symbol_id == MarketSymbol.id)
        .outerjoin(DetectedPattern, TradingSignal.detected_pattern_id == DetectedPattern.id)
        .outerjoin(CandlestickPattern, DetectedPattern.pattern_id == CandlestickPattern.id)
        .where(
            TradingSignal.source_code == provider.source_code,
            TradingSignal.is_simulated.is_(provider.is_simulated),
        )
    )
    if symbol.strip():
        stmt = stmt.where(MarketSymbol.ticker == symbol.upper().strip())
    if timeframe.strip():
        stmt = stmt.where(TradingSignal.timeframe == timeframe.strip())
    if direction.strip():
        stmt = stmt.where(TradingSignal.direction == direction.strip().lower())
    if status_filter.strip():
        stmt = stmt.where(TradingSignal.status == status_filter.strip().lower())
    stmt = stmt.order_by(desc(TradingSignal.signal_timestamp)).limit(limit)
    rows = (await db.execute(stmt)).all()
    return [
        TradingSignalOut(
            id=sig.id,
            symbol=ticker,
            timeframe=sig.timeframe,
            signal_timestamp=sig.signal_timestamp,
            time=int(sig.signal_timestamp.timestamp()),
            direction=sig.direction,
            status=sig.status,
            entry_price=float(sig.entry_price),
            stop_loss=float(sig.stop_loss),
            target_price=float(sig.target_price),
            risk_reward=sig.risk_reward,
            confidence=sig.confidence,
            pattern_slug=p_slug,
            pattern_name=p_name,
            rationale=sig.rationale,
            is_simulated=sig.is_simulated,
            source_code=sig.source_code,
        )
        for sig, ticker, p_slug, p_name in rows
    ]


@router.get("/{signal_id}", response_model=TradingSignalOut)
async def get_signal(signal_id: int, db: AsyncSession = Depends(get_db)) -> TradingSignalOut:
    row = (
        await db.execute(
            select(TradingSignal, MarketSymbol.ticker, CandlestickPattern.slug, CandlestickPattern.name)
            .join(MarketSymbol, TradingSignal.symbol_id == MarketSymbol.id)
            .outerjoin(DetectedPattern, TradingSignal.detected_pattern_id == DetectedPattern.id)
            .outerjoin(CandlestickPattern, DetectedPattern.pattern_id == CandlestickPattern.id)
            .where(TradingSignal.id == signal_id)
        )
    ).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Signal not found")
    sig, ticker, p_slug, p_name = row
    return TradingSignalOut(
        id=sig.id,
        symbol=ticker,
        timeframe=sig.timeframe,
        signal_timestamp=sig.signal_timestamp,
        time=int(sig.signal_timestamp.timestamp()),
        direction=sig.direction,
        status=sig.status,
        entry_price=float(sig.entry_price),
        stop_loss=float(sig.stop_loss),
        target_price=float(sig.target_price),
        risk_reward=sig.risk_reward,
        confidence=sig.confidence,
        pattern_slug=p_slug,
        pattern_name=p_name,
        rationale=sig.rationale,
        is_simulated=sig.is_simulated,
        source_code=sig.source_code,
    )
