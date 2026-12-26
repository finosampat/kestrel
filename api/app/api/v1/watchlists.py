from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import get_current_user_optional
from app.models.auth import User
from app.models.market import MarketSymbol, Watchlist, WatchlistSymbol
from app.schemas.market import (
    QuoteOut,
    WatchlistAddSymbolRequest,
    WatchlistCreateRequest,
    WatchlistItemOut,
    WatchlistOut,
)
from app.services.market_service import fetch_latest_quote

router = APIRouter(prefix="/watchlists", tags=["watchlists"])


async def _resolve_user(db: AsyncSession, current_user: User | None) -> User:
    if current_user is not None:
        return current_user
    demo_email = get_settings().demo_user_email.strip().lower()
    user = (await db.execute(select(User).where(User.email == demo_email))).scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demo user not seeded")
    return user


async def _serialize_watchlist(db: AsyncSession, wl: Watchlist) -> WatchlistOut:
    items_out: list[WatchlistItemOut] = []
    for item in wl.items:
        q = await fetch_latest_quote(db, item.symbol)
        items_out.append(
            WatchlistItemOut(
                ticker=item.symbol.ticker,
                name=item.symbol.name,
                sector=item.symbol.sector,
                sort_order=item.sort_order,
                quote=QuoteOut(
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
                ),
            )
        )
    return WatchlistOut(id=wl.id, name=wl.name, is_default=wl.is_default, items=items_out)


@router.get("", response_model=list[WatchlistOut])
async def list_watchlists(
    current_user: User | None = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db),
) -> list[WatchlistOut]:
    user = await _resolve_user(db, current_user)
    rows = (
        await db.execute(
            select(Watchlist)
            .options(selectinload(Watchlist.items).selectinload(WatchlistSymbol.symbol))
            .where(Watchlist.user_id == user.id)
            .order_by(Watchlist.is_default.desc(), Watchlist.id.asc())
        )
    ).scalars().all()
    return [await _serialize_watchlist(db, wl) for wl in rows]


@router.post("", response_model=WatchlistOut, status_code=status.HTTP_201_CREATED)
async def create_watchlist(
    payload: WatchlistCreateRequest,
    current_user: User | None = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db),
) -> WatchlistOut:
    user = await _resolve_user(db, current_user)
    wl = Watchlist(user_id=user.id, name=payload.name.strip(), is_default=False)
    db.add(wl)
    await db.flush()
    for idx, ticker in enumerate(payload.symbols):
        sym = (
            await db.execute(
                select(MarketSymbol).where(MarketSymbol.ticker == ticker.upper().strip())
            )
        ).scalar_one_or_none()
        if sym is not None:
            db.add(WatchlistSymbol(watchlist_id=wl.id, symbol_id=sym.id, sort_order=idx))
    await db.commit()
    loaded = (
        await db.execute(
            select(Watchlist)
            .options(selectinload(Watchlist.items).selectinload(WatchlistSymbol.symbol))
            .where(Watchlist.id == wl.id)
        )
    ).scalar_one()
    return await _serialize_watchlist(db, loaded)


@router.post("/{watchlist_id}/symbols", response_model=WatchlistOut)
async def add_symbol_to_watchlist(
    watchlist_id: int,
    payload: WatchlistAddSymbolRequest,
    current_user: User | None = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db),
) -> WatchlistOut:
    user = await _resolve_user(db, current_user)
    wl = (
        await db.execute(
            select(Watchlist)
            .options(selectinload(Watchlist.items).selectinload(WatchlistSymbol.symbol))
            .where(Watchlist.id == watchlist_id, Watchlist.user_id == user.id)
        )
    ).scalar_one_or_none()
    if wl is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Watchlist not found")

    sym = (
        await db.execute(
            select(MarketSymbol).where(MarketSymbol.ticker == payload.ticker.upper().strip())
        )
    ).scalar_one_or_none()
    if sym is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Symbol '{payload.ticker.upper()}' not found in universe",
        )
    if not any(item.symbol_id == sym.id for item in wl.items):
        db.add(WatchlistSymbol(watchlist_id=wl.id, symbol_id=sym.id, sort_order=len(wl.items)))
        await db.commit()

    refreshed = (
        await db.execute(
            select(Watchlist)
            .options(selectinload(Watchlist.items).selectinload(WatchlistSymbol.symbol))
            .where(Watchlist.id == wl.id)
        )
    ).scalar_one()
    return await _serialize_watchlist(db, refreshed)


@router.delete("/{watchlist_id}/symbols/{ticker}", response_model=WatchlistOut)
async def remove_symbol_from_watchlist(
    watchlist_id: int,
    ticker: str,
    current_user: User | None = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db),
) -> WatchlistOut:
    user = await _resolve_user(db, current_user)
    wl = (
        await db.execute(
            select(Watchlist)
            .options(selectinload(Watchlist.items).selectinload(WatchlistSymbol.symbol))
            .where(Watchlist.id == watchlist_id, Watchlist.user_id == user.id)
        )
    ).scalar_one_or_none()
    if wl is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Watchlist not found")

    target = ticker.upper().strip()
    for item in list(wl.items):
        if item.symbol.ticker == target:
            await db.delete(item)
    await db.commit()

    refreshed = (
        await db.execute(
            select(Watchlist)
            .options(selectinload(Watchlist.items).selectinload(WatchlistSymbol.symbol))
            .where(Watchlist.id == wl.id)
        )
    ).scalar_one()
    return await _serialize_watchlist(db, refreshed)
