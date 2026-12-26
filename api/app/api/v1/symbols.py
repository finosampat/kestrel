from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.market import MarketSymbol
from app.providers.base import CORE_SIMULATED_TICKERS
from app.schemas.market import SymbolOut

router = APIRouter(prefix="/symbols", tags=["symbols"])


@router.get("", response_model=list[SymbolOut])
async def list_symbols(
    q: str = Query(default="", max_length=64),
    sector: str = Query(default="", max_length=100),
    seeded_only: bool = Query(default=False),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> list[SymbolOut]:
    stmt = select(MarketSymbol).where(MarketSymbol.is_active.is_(True))
    if q.strip():
        term = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(MarketSymbol.ticker.ilike(term), MarketSymbol.name.ilike(term))
        )
    if sector.strip():
        stmt = stmt.where(MarketSymbol.sector.ilike(f"%{sector.strip()}%"))
    if seeded_only:
        stmt = stmt.where(MarketSymbol.ticker.in_(CORE_SIMULATED_TICKERS))
    stmt = stmt.order_by(MarketSymbol.ticker.asc()).offset(offset).limit(limit)
    rows = (await db.execute(stmt)).scalars().all()
    core_set = set(CORE_SIMULATED_TICKERS)
    return [
        SymbolOut(
            id=r.id,
            ticker=r.ticker,
            name=r.name,
            exchange=r.exchange,
            sector=r.sector,
            sub_industry=r.sub_industry,
            asset_class=r.asset_class,
            is_sp500=r.is_sp500,
            is_seeded=r.ticker in core_set,
        )
        for r in rows
    ]


@router.get("/{ticker}", response_model=SymbolOut)
async def get_symbol(ticker: str, db: AsyncSession = Depends(get_db)) -> SymbolOut:
    row = (
        await db.execute(
            select(MarketSymbol).where(MarketSymbol.ticker == ticker.upper().strip())
        )
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Symbol '{ticker.upper()}' not found",
        )
    return SymbolOut(
        id=row.id,
        ticker=row.ticker,
        name=row.name,
        exchange=row.exchange,
        sector=row.sector,
        sub_industry=row.sub_industry,
        asset_class=row.asset_class,
        is_sp500=row.is_sp500,
        is_seeded=row.ticker in set(CORE_SIMULATED_TICKERS),
    )
