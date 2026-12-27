"""Phase 6 Paper Trading & Audit Logging service."""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy import delete, desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.engines.paper_broker import (
    PAPER_TRADING_DISCLAIMER,
    compute_unrealized_pnl,
    compute_updated_position,
    simulate_order_fill,
)
from app.models.auth import User
from app.models.governance import AuditLog
from app.models.market import MarketSymbol
from app.models.paper import PaperAccount, PaperOrder, PaperPosition, SimulatedTrade
from app.services.market_service import fetch_or_ingest_bars, get_symbol_by_ticker

DEFAULT_STARTING_CASH = Decimal("100000.00")


async def record_audit_event(
    db: AsyncSession,
    action: str,
    entity_type: str,
    entity_id: str | int,
    payload: dict | None = None,
    user_id: int | None = None,
) -> AuditLog:
    entry = AuditLog(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        payload=payload or {},
    )
    db.add(entry)
    await db.flush()
    return entry


async def ensure_default_paper_account(db: AsyncSession, user: User | None = None) -> PaperAccount:
    if user is None:
        user = (await db.execute(select(User).order_by(User.id).limit(1))).scalar_one_or_none()
        if user is None:
            raise ValueError("No user found for paper account")

    acct = (
        await db.execute(
            select(PaperAccount).where(PaperAccount.user_id == user.id).order_by(PaperAccount.id).limit(1)
        )
    ).scalar_one_or_none()
    if acct is not None:
        return acct

    acct = PaperAccount(
        user_id=user.id,
        name="KESTREL Paper Portfolio",
        starting_cash=DEFAULT_STARTING_CASH,
        cash_balance=DEFAULT_STARTING_CASH,
        equity=DEFAULT_STARTING_CASH,
        currency="USD",
    )
    db.add(acct)
    await db.flush()
    await record_audit_event(
        db,
        action="paper_account.created",
        entity_type="paper_account",
        entity_id=acct.id,
        payload={"starting_cash": float(DEFAULT_STARTING_CASH)},
        user_id=user.id,
    )
    return acct


async def _latest_mark_price(db: AsyncSession, sym: MarketSymbol) -> tuple[Decimal, bool, str]:
    bars, src = await fetch_or_ingest_bars(db, sym, timeframe="1d", limit=30)
    if not bars:
        raise ValueError(f"No market bars available to mark {sym.ticker}")
    return Decimal(str(bars[-1].close)).quantize(Decimal("0.0001")), src.is_simulated, src.code


async def _refresh_account_mark_to_market(db: AsyncSession, acct: PaperAccount) -> dict:
    pos_rows = (
        await db.execute(
            select(PaperPosition, MarketSymbol)
            .join(MarketSymbol, MarketSymbol.id == PaperPosition.symbol_id)
            .where(PaperPosition.account_id == acct.id, PaperPosition.quantity > 0)
        )
    ).all()

    positions_value = Decimal("0")
    total_unrealized = Decimal("0")
    is_sim = True
    for pos, sym in pos_rows:
        mark_px, sym_sim, _ = await _latest_mark_price(db, sym)
        is_sim = sym_sim
        upnl = compute_unrealized_pnl(pos.quantity, pos.avg_entry_price, mark_px)
        pos.unrealized_pnl = upnl
        positions_value += (pos.quantity * mark_px).quantize(Decimal("0.0001"))
        total_unrealized += upnl

    acct.equity = (acct.cash_balance + positions_value).quantize(Decimal("0.01"))
    await db.flush()

    ret_pct = (
        float(((acct.equity - acct.starting_cash) / acct.starting_cash) * Decimal("100"))
        if acct.starting_cash > 0
        else 0.0
    )
    return {
        "id": acct.id,
        "name": acct.name,
        "currency": acct.currency,
        "starting_cash": float(acct.starting_cash),
        "cash_balance": float(acct.cash_balance),
        "positions_value": round(float(positions_value), 2),
        "equity": float(acct.equity),
        "unrealized_pnl": round(float(total_unrealized), 2),
        "total_return_pct": round(ret_pct, 2),
        "open_positions_count": len(pos_rows),
        "is_simulated": is_sim,
        "disclaimer": PAPER_TRADING_DISCLAIMER,
    }


async def list_paper_accounts(db: AsyncSession) -> list[dict]:
    accts = (await db.execute(select(PaperAccount).order_by(PaperAccount.id))).scalars().all()
    if not accts:
        accts = [await ensure_default_paper_account(db)]
        await db.commit()
    results = [await _refresh_account_mark_to_market(db, a) for a in accts]
    await db.commit()
    return results


async def submit_paper_order(
    db: AsyncSession,
    ticker: str,
    side: str,
    quantity: float,
    order_type: str = "market",
    limit_price: float | None = None,
    account_id: int | None = None,
) -> dict:
    acct = (
        (await db.execute(select(PaperAccount).where(PaperAccount.id == account_id))).scalar_one_or_none()
        if account_id is not None
        else await ensure_default_paper_account(db)
    )
    if acct is None:
        raise ValueError(f"Paper account {account_id} not found")

    sym = await get_symbol_by_ticker(db, ticker)
    if sym is None:
        raise ValueError(f"Symbol '{ticker}' not found")

    qty_dec = Decimal(str(quantity)).quantize(Decimal("0.0001"))
    lim_dec = Decimal(str(limit_price)).quantize(Decimal("0.0001")) if limit_price is not None else None
    mark_px, is_sim, source_code = await _latest_mark_price(db, sym)

    sim = simulate_order_fill(
        side=side,
        order_type=order_type,
        quantity=qty_dec,
        market_price=mark_px,
        limit_price=lim_dec,
    )

    pos = (
        await db.execute(
            select(PaperPosition).where(
                PaperPosition.account_id == acct.id,
                PaperPosition.symbol_id == sym.id,
            )
        )
    ).scalar_one_or_none()

    side_norm = side.strip().lower()
    if sim.status == "filled" and sim.fill_price is not None:
        if side_norm == "buy":
            total_debit = (sim.notional + sim.commission).quantize(Decimal("0.01"))
            if total_debit > acct.cash_balance:
                raise ValueError(
                    f"Insufficient paper buying power: need ${total_debit}, available ${acct.cash_balance}"
                )
        elif side_norm == "sell":
            held = pos.quantity if pos is not None else Decimal("0")
            if qty_dec > held:
                raise ValueError(
                    f"Insufficient paper shares of {sym.ticker} to sell: requested {qty_dec}, held {held}"
                )

    order = PaperOrder(
        account_id=acct.id,
        symbol_id=sym.id,
        side=side_norm,
        order_type=order_type.strip().lower(),
        quantity=qty_dec,
        limit_price=lim_dec,
        status=sim.status,
    )
    db.add(order)
    await db.flush()

    trade_dict: dict | None = None
    if sim.status == "filled" and sim.fill_price is not None:
        if side_norm == "buy":
            acct.cash_balance = (acct.cash_balance - sim.notional - sim.commission).quantize(
                Decimal("0.01")
            )
        else:
            acct.cash_balance = (acct.cash_balance + sim.notional - sim.commission).quantize(
                Decimal("0.01")
            )

        existing_qty = pos.quantity if pos is not None else Decimal("0")
        existing_avg = pos.avg_entry_price if pos is not None else Decimal("0")
        new_qty, new_avg = compute_updated_position(
            existing_qty, existing_avg, side_norm, qty_dec, sim.fill_price
        )
        if pos is None:
            pos = PaperPosition(
                account_id=acct.id,
                symbol_id=sym.id,
                quantity=new_qty,
                avg_entry_price=new_avg,
                unrealized_pnl=compute_unrealized_pnl(new_qty, new_avg, mark_px),
            )
            db.add(pos)
        else:
            pos.quantity = new_qty
            pos.avg_entry_price = new_avg
            pos.unrealized_pnl = compute_unrealized_pnl(new_qty, new_avg, mark_px)

        trade = SimulatedTrade(
            account_id=acct.id,
            order_id=order.id,
            symbol_id=sym.id,
            side=side_norm,
            quantity=qty_dec,
            fill_price=sim.fill_price,
            commission=sim.commission,
        )
        db.add(trade)
        await db.flush()
        trade_dict = {
            "id": trade.id,
            "order_id": order.id,
            "symbol": sym.ticker,
            "side": trade.side,
            "quantity": float(trade.quantity),
            "fill_price": float(trade.fill_price),
            "commission": float(trade.commission),
            "filled_at": trade.filled_at.isoformat().replace("+00:00", "Z"),
        }

    acct_summary = await _refresh_account_mark_to_market(db, acct)
    await record_audit_event(
        db,
        action=f"paper_order.{order.status}",
        entity_type="paper_order",
        entity_id=order.id,
        payload={
            "symbol": sym.ticker,
            "side": side_norm,
            "order_type": order.order_type,
            "quantity": float(qty_dec),
            "fill_price": float(sim.fill_price) if sim.fill_price is not None else None,
            "is_simulated": is_sim,
            "source_code": source_code,
        },
        user_id=acct.user_id,
    )
    await db.commit()

    return {
        "order": {
            "id": order.id,
            "account_id": order.account_id,
            "symbol": sym.ticker,
            "side": order.side,
            "order_type": order.order_type,
            "quantity": float(order.quantity),
            "limit_price": float(order.limit_price) if order.limit_price is not None else None,
            "status": order.status,
            "created_at": order.created_at.isoformat().replace("+00:00", "Z"),
        },
        "trade": trade_dict,
        "account": acct_summary,
        "is_simulated": is_sim,
        "disclaimer": PAPER_TRADING_DISCLAIMER,
    }


async def list_paper_positions(db: AsyncSession, account_id: int | None = None) -> list[dict]:
    acct = (
        (await db.execute(select(PaperAccount).where(PaperAccount.id == account_id))).scalar_one_or_none()
        if account_id is not None
        else await ensure_default_paper_account(db)
    )
    if acct is None:
        return []

    rows = (
        await db.execute(
            select(PaperPosition, MarketSymbol)
            .join(MarketSymbol, MarketSymbol.id == PaperPosition.symbol_id)
            .where(PaperPosition.account_id == acct.id, PaperPosition.quantity > 0)
            .order_by(MarketSymbol.ticker)
        )
    ).all()

    out = []
    for pos, sym in rows:
        mark_px, is_sim, _ = await _latest_mark_price(db, sym)
        upnl = compute_unrealized_pnl(pos.quantity, pos.avg_entry_price, mark_px)
        pos.unrealized_pnl = upnl
        mkt_val = (pos.quantity * mark_px).quantize(Decimal("0.01"))
        cost_basis = (pos.quantity * pos.avg_entry_price).quantize(Decimal("0.01"))
        upnl_pct = float((upnl / cost_basis) * Decimal("100")) if cost_basis > 0 else 0.0
        out.append(
            {
                "id": pos.id,
                "account_id": pos.account_id,
                "symbol": sym.ticker,
                "name": sym.name,
                "quantity": float(pos.quantity),
                "avg_entry_price": float(pos.avg_entry_price),
                "mark_price": float(mark_px),
                "market_value": float(mkt_val),
                "unrealized_pnl": round(float(upnl), 2),
                "unrealized_pnl_pct": round(upnl_pct, 2),
                "is_simulated": is_sim,
            }
        )
    await db.commit()
    return out


async def list_paper_orders(db: AsyncSession, account_id: int | None = None, limit: int = 50) -> list[dict]:
    stmt = (
        select(PaperOrder, MarketSymbol.ticker)
        .join(MarketSymbol, MarketSymbol.id == PaperOrder.symbol_id)
        .order_by(desc(PaperOrder.id))
        .limit(limit)
    )
    if account_id is not None:
        stmt = stmt.where(PaperOrder.account_id == account_id)
    rows = (await db.execute(stmt)).all()
    return [
        {
            "id": o.id,
            "account_id": o.account_id,
            "symbol": ticker,
            "side": o.side,
            "order_type": o.order_type,
            "quantity": float(o.quantity),
            "limit_price": float(o.limit_price) if o.limit_price is not None else None,
            "status": o.status,
            "created_at": o.created_at.isoformat().replace("+00:00", "Z"),
        }
        for o, ticker in rows
    ]


async def list_paper_trades(db: AsyncSession, account_id: int | None = None, limit: int = 50) -> list[dict]:
    stmt = (
        select(SimulatedTrade, MarketSymbol.ticker)
        .join(MarketSymbol, MarketSymbol.id == SimulatedTrade.symbol_id)
        .order_by(desc(SimulatedTrade.id))
        .limit(limit)
    )
    if account_id is not None:
        stmt = stmt.where(SimulatedTrade.account_id == account_id)
    rows = (await db.execute(stmt)).all()
    return [
        {
            "id": t.id,
            "account_id": t.account_id,
            "order_id": t.order_id,
            "symbol": ticker,
            "side": t.side,
            "quantity": float(t.quantity),
            "fill_price": float(t.fill_price),
            "commission": float(t.commission),
            "filled_at": t.filled_at.isoformat().replace("+00:00", "Z"),
        }
        for t, ticker in rows
    ]


async def reset_paper_account(db: AsyncSession, account_id: int) -> dict:
    acct = (
        await db.execute(select(PaperAccount).where(PaperAccount.id == account_id))
    ).scalar_one_or_none()
    if acct is None:
        raise ValueError(f"Paper account {account_id} not found")

    await db.execute(delete(SimulatedTrade).where(SimulatedTrade.account_id == acct.id))
    await db.execute(delete(PaperPosition).where(PaperPosition.account_id == acct.id))
    await db.execute(delete(PaperOrder).where(PaperOrder.account_id == acct.id))
    acct.cash_balance = acct.starting_cash
    acct.equity = acct.starting_cash

    await record_audit_event(
        db,
        action="paper_account.reset",
        entity_type="paper_account",
        entity_id=acct.id,
        payload={"starting_cash": float(acct.starting_cash)},
        user_id=acct.user_id,
    )
    summary = await _refresh_account_mark_to_market(db, acct)
    await db.commit()
    return summary


async def list_audit_logs(db: AsyncSession, limit: int = 50) -> list[dict]:
    rows = (await db.execute(select(AuditLog).order_by(desc(AuditLog.id)).limit(limit))).scalars().all()
    return [
        {
            "id": row.id,
            "user_id": row.user_id,
            "action": row.action,
            "entity_type": row.entity_type,
            "entity_id": row.entity_id,
            "payload": row.payload,
            "created_at": row.created_at.isoformat().replace("+00:00", "Z"),
        }
        for row in rows
    ]
