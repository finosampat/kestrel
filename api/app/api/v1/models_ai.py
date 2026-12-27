"""Phase 5 endpoints for calibrated ML model registry, scoring, and tool-grounded AI explanations."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.providers.base import SUPPORTED_TIMEFRAMES
from app.services.ml_service import (
    explain_symbol_analysis,
    list_analysis_logs,
    list_registered_models,
    score_symbol_latest,
    train_and_register_model,
)

router = APIRouter(tags=["models_and_ai"])


class ModelTrainRequest(BaseModel):
    symbols: list[str] = Field(default_factory=lambda: ["AAPL", "MSFT", "NVDA", "AMZN"])
    timeframe: str = Field(default="1d")
    limit: int = Field(default=180, ge=40, le=500)
    horizon_bars: int = Field(default=5, ge=1, le=20)
    name: str = Field(default="kestrel-signal-ranker-l2")


class ExplainAnalysisRequest(BaseModel):
    symbol: str = Field(default="AAPL")
    timeframe: str = Field(default="1d")
    question: str = Field(default="")


@router.get("/models")
async def get_models(db: AsyncSession = Depends(get_db)) -> list[dict]:
    return await list_registered_models(db)


@router.post("/models/train", status_code=status.HTTP_201_CREATED)
async def post_train_model(
    payload: ModelTrainRequest,
    db: AsyncSession = Depends(get_db),
) -> dict:
    if payload.timeframe not in SUPPORTED_TIMEFRAMES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported timeframe '{payload.timeframe}'",
        )
    try:
        return await train_and_register_model(
            db=db,
            symbols=payload.symbols,
            timeframe=payload.timeframe,
            limit=payload.limit,
            horizon_bars=payload.horizon_bars,
            name=payload.name,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/models/score")
async def get_model_score(
    symbol: str = Query(default="AAPL"),
    timeframe: str = Query(default="1d"),
    db: AsyncSession = Depends(get_db),
) -> dict:
    try:
        return await score_symbol_latest(db, ticker=symbol, timeframe=timeframe)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/analysis/explain")
async def post_explain_analysis(
    payload: ExplainAnalysisRequest,
    db: AsyncSession = Depends(get_db),
) -> dict:
    try:
        return await explain_symbol_analysis(
            db=db,
            ticker=payload.symbol,
            timeframe=payload.timeframe,
            question=payload.question,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/analysis/logs")
async def get_analysis_logs(
    symbol: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    return await list_analysis_logs(db, symbol=symbol, limit=limit)
