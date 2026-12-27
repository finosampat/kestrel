"""Phase 6 Paper Trading & Audit Log API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.paper_service import (
    list_audit_logs,
    list_paper_accounts,
    list_paper_orders,
    list_paper_positions,
    list_paper_trades,
    reset_paper_account,
    submit_paper_order,
)

router = APIRouter(tags=["paper_trading"])


class PaperOrderCreateRequest(BaseModel):
    symbol: str = Field(min_length=1, max_length=16)
    side: str = Field(pattern="^(buy|sell|BUY|SELL)$")
    order_type: str = Field(default="market", pattern="^(market|limit|MARKET|LIMIT)$")
    quantity: float = Field(gt=0)
    limit_price: float | None = Field(default=None, gt=0)
    account_id: int | None = None


@router.get("/paper/accounts")
async def get_paper_accounts(db: AsyncSession = Depends(get_db)) -> list[dict]:
    return await list_paper_accounts(db)


@router.post("/paper/orders", status_code=status.HTTP_201_CREATED)
async def post_paper_order(
    payload: PaperOrderCreateRequest,
    db: AsyncSession = Depends(get_db),
) -> dict:
    try:
        return await submit_paper_order(
            db=db,
            ticker=payload.symbol,
            side=payload.side,
            quantity=payload.quantity,
            order_type=payload.order_type,
            limit_price=payload.limit_price,
            account_id=payload.account_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/paper/orders")
async def get_paper_orders(
    account_id: int | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    return await list_paper_orders(db, account_id=account_id, limit=limit)


@router.get("/paper/positions")
async def get_paper_positions(
    account_id: int | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    return await list_paper_positions(db, account_id=account_id)


@router.get("/paper/trades")
async def get_paper_trades(
    account_id: int | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    return await list_paper_trades(db, account_id=account_id, limit=limit)


@router.post("/paper/accounts/{account_id}/reset")
async def post_reset_paper_account(
    account_id: int,
    db: AsyncSession = Depends(get_db),
) -> dict:
    try:
        return await reset_paper_account(db, account_id=account_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/audit/logs")
async def get_audit_logs(
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    return await list_audit_logs(db, limit=limit)
