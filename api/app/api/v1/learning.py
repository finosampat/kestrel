"""Phase 4 endpoints for /learning conditional performance heatmap, hypothetical trades, and proposals."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.learning_service import (
    approve_strategy_proposal,
    generate_and_save_proposals,
    get_hypothetical_trades,
    get_learning_heatmap,
    list_strategy_proposals,
    reject_strategy_proposal,
)

router = APIRouter(tags=["learning"])


class ProposalRejectRequest(BaseModel):
    reason: str = ""


@router.get("/learning/heatmap")
async def learning_heatmap(
    run_id: int | None = Query(default=None),
    split_type: str = Query(default="out_of_sample"),
    db: AsyncSession = Depends(get_db),
) -> dict:
    if split_type not in {"all", "train", "validation", "out_of_sample"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="split_type must be one of all, train, validation, out_of_sample",
        )
    return await get_learning_heatmap(db, run_id=run_id, split_type=split_type)


@router.get("/learning/hypothetical-trades")
async def learning_hypothetical_trades(
    run_id: int | None = Query(default=None),
    split_type: str = Query(default="all"),
    regime: str | None = Query(default=None),
    pattern_slug: str | None = Query(default=None),
    symbol: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    return await get_hypothetical_trades(
        db,
        run_id=run_id,
        split_type=split_type,
        regime=regime,
        pattern_slug=pattern_slug,
        symbol=symbol,
    )


@router.get("/strategies/proposals")
async def get_proposals(
    status_filter: str | None = Query(default=None, alias="status"),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    return await list_strategy_proposals(db, status_filter=status_filter)


@router.post("/strategies/proposals/generate", status_code=status.HTTP_201_CREATED)
async def post_generate_proposals(
    run_id: int | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    return await generate_and_save_proposals(db, run_id=run_id)


@router.post("/strategies/proposals/{proposal_id}/approve")
async def post_approve_proposal(
    proposal_id: int,
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await approve_strategy_proposal(db, proposal_id)
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Proposal not found")
    return result


@router.post("/strategies/proposals/{proposal_id}/reject")
async def post_reject_proposal(
    proposal_id: int,
    payload: ProposalRejectRequest | None = None,
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await reject_strategy_proposal(
        db, proposal_id, reason=payload.reason if payload else ""
    )
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Proposal not found")
    return result
