from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.market import MarketCandle
from app.providers.base import CORE_SIMULATED_TICKERS, SUPPORTED_TIMEFRAMES
from app.providers.registry import get_active_provider
from app.schemas.market import (
    CandleOut,
    MarketBarsResponse,
    MarketIndicatorsResponse,
    MarketQuotesResponse,
    MarketStatusResponse,
    QuoteOut,
)
from app.services.market_service import (
    fetch_latest_quote,
    fetch_or_ingest_bars,
    get_or_create_active_source,
    get_symbol_by_ticker,
)

router = APIRouter(prefix="/market", tags=["market"])


@router.get("/bars", response_model=MarketBarsResponse)
async def get_market_bars(
    symbol: str = Query(default="AAPL", min_length=1, max_length=16),
    timeframe: str = Query(default="1d"),
    limit: int = Query(default=180, ge=20, le=500),
    db: AsyncSession = Depends(get_db),
) -> MarketBarsResponse:
    if timeframe not in SUPPORTED_TIMEFRAMES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported timeframe '{timeframe}'. Supported: {list(SUPPORTED_TIMEFRAMES)}",
        )
    sym = await get_symbol_by_ticker(db, symbol)
    if sym is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Symbol '{symbol.upper()}' not found",
        )
    bars, source = await fetch_or_ingest_bars(db, sym, timeframe=timeframe, limit=limit)
    return MarketBarsResponse(
        symbol=sym.ticker,
        timeframe=timeframe,
        source_code=source.code,
        is_simulated=source.is_simulated,
        count=len(bars),
        bars=[
            CandleOut(
                timestamp=b.timestamp,
                time=int(b.timestamp.timestamp()),
                open=float(b.open),
                high=float(b.high),
                low=float(b.low),
                close=float(b.close),
                volume=b.volume,
                vwap=float(b.vwap),
            )
            for b in bars
        ],
    )


@router.get("/quotes", response_model=MarketQuotesResponse)
async def get_market_quotes(
    symbols: str = Query(default="AAPL,MSFT,NVDA,AMZN,GOOGL,META,TSLA"),
    db: AsyncSession = Depends(get_db),
) -> MarketQuotesResponse:
    source = await get_or_create_active_source(db)
    tickers = [t.strip().upper() for t in symbols.split(",") if t.strip()][:50]
    quotes: list[QuoteOut] = []
    for ticker in tickers:
        sym = await get_symbol_by_ticker(db, ticker)
        if sym is None:
            continue
        q = await fetch_latest_quote(db, sym)
        quotes.append(
            QuoteOut(
                ticker=q.ticker,
                bid=float(q.bid),
                ask=float(q.ask),
                last_price=float(q.last_price),
                prev_close=float(q.prev_close),
                change_pct=float(q.change_pct),
                volume=q.volume,
                quoted_at=q.quoted_at,
                source_code=q.source_code,
                is_simulated=q.is_simulated,
            )
        )
    return MarketQuotesResponse(
        source_code=source.code,
        is_simulated=source.is_simulated,
        quotes=quotes,
    )


@router.get("/indicators", response_model=MarketIndicatorsResponse)
async def get_market_indicators(
    symbol: str = Query(default="AAPL", min_length=1, max_length=16),
    timeframe: str = Query(default="1d"),
    limit: int = Query(default=180, ge=20, le=500),
    db: AsyncSession = Depends(get_db),
) -> MarketIndicatorsResponse:
    from app.engines.indicators import compute_indicators
    from app.schemas.market import IndicatorPointOut

    if timeframe not in SUPPORTED_TIMEFRAMES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported timeframe '{timeframe}'.",
        )
    sym = await get_symbol_by_ticker(db, symbol)
    if sym is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Symbol not found")
    bars, source = await fetch_or_ingest_bars(db, sym, timeframe=timeframe, limit=limit)
    rows = compute_indicators(bars)
    series = [
        IndicatorPointOut(
            timestamp=r.timestamp,
            time=int(r.timestamp.timestamp()),
            rsi_14=r.rsi_14,
            macd_line=r.macd_line,
            macd_signal=r.macd_signal,
            macd_hist=r.macd_hist,
            volume_sma_20=r.volume_sma_20,
            relative_volume=r.relative_volume,
            vwap=r.vwap,
            ema_9=r.ema_9,
            ema_21=r.ema_21,
            ema_50=r.ema_50,
            ema_200=r.ema_200,
            atr_14=r.atr_14,
            bb_upper=r.bb_upper,
            bb_middle=r.bb_middle,
            bb_lower=r.bb_lower,
            adx_14=r.adx_14,
        )
        for r in rows
    ]
    return MarketIndicatorsResponse(
        symbol=sym.ticker,
        timeframe=timeframe,
        source_code=source.code,
        is_simulated=source.is_simulated,
        latest=series[-1] if series else None,
        series=series,
    )


@router.get("/status", response_model=MarketStatusResponse)
async def get_market_status(db: AsyncSession = Depends(get_db)) -> MarketStatusResponse:
    provider = get_active_provider()
    health = await provider.health_check()
    source = await get_or_create_active_source(db)
    last_bar_at = (
        await db.execute(
            select(MarketCandle.timestamp)
            .where(MarketCandle.source_id == source.id)
            .order_by(desc(MarketCandle.timestamp))
            .limit(1)
        )
    ).scalar_one_or_none()
    return MarketStatusResponse(
        provider_code=health.source_code,
        provider_name=health.source_name,
        provider_type=health.provider_type,
        is_simulated=health.is_simulated,
        status=health.status,
        latency_ms=health.latency_ms,
        supported_timeframes=list(SUPPORTED_TIMEFRAMES),
        seeded_tickers=list(CORE_SIMULATED_TICKERS),
        last_bar_at=last_bar_at,
        error_message=health.error_message,
    )
