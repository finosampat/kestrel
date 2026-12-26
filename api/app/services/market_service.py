"""Market data retrieval, bar persistence, and strict simulated/live isolation."""

from __future__ import annotations

from datetime import UTC
from decimal import Decimal

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.market import MarketCandle, MarketDataSource, MarketQuote, MarketSymbol
from app.providers.base import SUPPORTED_TIMEFRAMES, CandleDTO, QuoteDTO
from app.providers.registry import get_active_provider


async def get_or_create_active_source(db: AsyncSession) -> MarketDataSource:
    provider = get_active_provider()
    src = (
        await db.execute(
            select(MarketDataSource).where(MarketDataSource.code == provider.source_code)
        )
    ).scalar_one_or_none()
    if src is None:
        src = MarketDataSource(
            code=provider.source_code,
            name=provider.source_name,
            provider_type=provider.provider_type,
            is_simulated=provider.is_simulated,
            is_active=True,
        )
        db.add(src)
        await db.flush()
    return src


async def get_symbol_by_ticker(db: AsyncSession, ticker: str) -> MarketSymbol | None:
    return (
        await db.execute(
            select(MarketSymbol).where(MarketSymbol.ticker == ticker.upper().strip())
        )
    ).scalar_one_or_none()


async def fetch_or_ingest_bars(
    db: AsyncSession,
    symbol: MarketSymbol,
    timeframe: str = "1d",
    limit: int = 200,
) -> tuple[list[CandleDTO], MarketDataSource]:
    tf = timeframe if timeframe in SUPPORTED_TIMEFRAMES else "1d"
    bounded_limit = max(20, min(limit, 500))
    provider = get_active_provider()
    source = await get_or_create_active_source(db)

    # Strictly query only rows belonging to the active source (never mix simulated & live)
    rows = (
        await db.execute(
            select(MarketCandle)
            .where(
                MarketCandle.symbol_id == symbol.id,
                MarketCandle.timeframe == tf,
                MarketCandle.source_id == source.id,
                MarketCandle.is_simulated.is_(provider.is_simulated),
            )
            .order_by(desc(MarketCandle.timestamp))
            .limit(bounded_limit)
        )
    ).scalars().all()

    if len(rows) >= min(bounded_limit, 60):
        ordered = list(reversed(rows))
        dtos = [
            CandleDTO(
                ticker=symbol.ticker,
                timeframe=tf,
                timestamp=r.timestamp.replace(tzinfo=UTC) if r.timestamp.tzinfo is None else r.timestamp.astimezone(UTC),
                open=r.open,
                high=r.high,
                low=r.low,
                close=r.close,
                volume=int(r.volume),
                vwap=r.vwap if r.vwap is not None else r.close,
                source_code=source.code,
                is_simulated=r.is_simulated,
            )
            for r in ordered
        ]
        return dtos, source

    fetched = await provider.fetch_bars(symbol=symbol.ticker, timeframe=tf, limit=bounded_limit)
    existing_ts = {
        (r.timestamp.replace(tzinfo=UTC) if r.timestamp.tzinfo is None else r.timestamp.astimezone(UTC))
        for r in rows
    }
    inserted = False
    for b in fetched:
        if b.timestamp not in existing_ts:
            db.add(
                MarketCandle(
                    symbol_id=symbol.id,
                    source_id=source.id,
                    timeframe=tf,
                    timestamp=b.timestamp,
                    open=b.open,
                    high=b.high,
                    low=b.low,
                    close=b.close,
                    volume=b.volume,
                    vwap=b.vwap,
                    is_simulated=provider.is_simulated,
                )
            )
            inserted = True
    if inserted:
        await db.commit()
    return fetched[-bounded_limit:], source


async def fetch_latest_quote(
    db: AsyncSession,
    symbol: MarketSymbol,
) -> QuoteDTO:
    provider = get_active_provider()
    source = await get_or_create_active_source(db)
    row = (
        await db.execute(
            select(MarketQuote)
            .where(
                MarketQuote.symbol_id == symbol.id,
                MarketQuote.source_id == source.id,
                MarketQuote.is_simulated.is_(provider.is_simulated),
            )
            .order_by(desc(MarketQuote.quoted_at))
            .limit(1)
        )
    ).scalar_one_or_none()
    if row is not None:
        ts = row.quoted_at.replace(tzinfo=UTC) if row.quoted_at.tzinfo is None else row.quoted_at.astimezone(UTC)
        return QuoteDTO(
            ticker=symbol.ticker,
            bid=Decimal(row.bid),
            ask=Decimal(row.ask),
            last_price=Decimal(row.last_price),
            prev_close=Decimal(row.prev_close),
            change_pct=Decimal(row.change_pct),
            volume=int(row.volume),
            quoted_at=ts,
            source_code=source.code,
            is_simulated=row.is_simulated,
        )

    quote = await provider.fetch_quote(symbol.ticker)
    db.add(
        MarketQuote(
            symbol_id=symbol.id,
            source_id=source.id,
            bid=quote.bid,
            ask=quote.ask,
            last_price=quote.last_price,
            prev_close=quote.prev_close,
            change_pct=quote.change_pct,
            volume=quote.volume,
            is_simulated=provider.is_simulated,
            quoted_at=quote.quoted_at,
        )
    )
    await db.commit()
    return quote
