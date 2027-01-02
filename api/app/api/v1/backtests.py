"""Phase 3 endpoints for strategies, immutable strategy versions, and chronological backtests."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.providers.base import SUPPORTED_TIMEFRAMES
from app.services.backtest_service import (
    create_immutable_strategy_version,
    execute_backtest_run,
    get_backtest_run,
    get_backtest_trades,
    list_backtest_runs,
    list_strategies_with_versions,
)

router = APIRouter(tags=["backtests"])


class StrategyVersionCreateRequest(BaseModel):
    parameters: dict = Field(default_factory=dict)


class BacktestCreateRequest(BaseModel):
    strategy_version_id: int | None = None
    symbols: list[str] = Field(default_factory=lambda: ["AAPL", "MSFT", "NVDA"])
    timeframe: str = Field(default="1d")
    limit: int = Field(default=180, ge=30, le=500)
    split_type: str = Field(default="walk_forward")
    initial_capital: float = Field(default=100_000.0, gt=0)
    position_size_pct: float = Field(default=0.20, gt=0, le=1.0)
    slippage_bps: float = Field(default=5.0, ge=0, le=200)
    commission_bps: float = Field(default=2.0, ge=0, le=100)
    stop_atr_mult: float = Field(default=1.5, gt=0, le=10)
    target_atr_mult: float = Field(default=3.0, gt=0, le=20)
    max_hold_bars: int = Field(default=10, ge=1, le=120)
    min_confidence: float = Field(default=0.55, ge=0.0, le=1.0)
    train_ratio: float = Field(default=0.60, gt=0, lt=1)
    validation_ratio: float = Field(default=0.20, gt=0, lt=1)
    oos_ratio: float = Field(default=0.20, gt=0, lt=1)
    require_trend_alignment: bool = Field(default=False)
    min_adx: float = Field(default=0.0, ge=0.0, le=100.0)
    min_rvol: float = Field(default=0.0, ge=0.0, le=10.0)
    use_rsi_filter: bool = Field(default=False)
    allowed_regimes: list[str] | None = Field(default=None)
    breakeven_r: float = Field(default=0.0, ge=0.0, le=10.0)
    trailing_stop_atr_mult: float = Field(default=0.0, ge=0.0, le=10.0)


@router.get("/strategies")
async def get_strategies(db: AsyncSession = Depends(get_db)) -> list[dict]:
    return await list_strategies_with_versions(db)


@router.post("/strategies/{strategy_id}/versions", status_code=status.HTTP_201_CREATED)
async def post_strategy_version(
    strategy_id: int,
    payload: StrategyVersionCreateRequest,
    db: AsyncSession = Depends(get_db),
) -> dict:
    created = await create_immutable_strategy_version(db, strategy_id, payload.parameters)
    if created is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Strategy not found")
    return created


@router.post("/backtests", status_code=status.HTTP_201_CREATED)
async def post_backtest(
    payload: BacktestCreateRequest,
    db: AsyncSession = Depends(get_db),
) -> dict:
    if payload.timeframe not in SUPPORTED_TIMEFRAMES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported timeframe '{payload.timeframe}'",
        )
    if payload.split_type not in {"walk_forward", "train", "validation", "out_of_sample"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="split_type must be one of walk_forward, train, validation, out_of_sample",
        )
    try:
        return await execute_backtest_run(
            db=db,
            strategy_version_id=payload.strategy_version_id,
            symbols=payload.symbols,
            timeframe=payload.timeframe,
            limit=payload.limit,
            split_type=payload.split_type,
            initial_capital=payload.initial_capital,
            position_size_pct=payload.position_size_pct,
            slippage_bps=payload.slippage_bps,
            commission_bps=payload.commission_bps,
            stop_atr_mult=payload.stop_atr_mult,
            target_atr_mult=payload.target_atr_mult,
            max_hold_bars=payload.max_hold_bars,
            min_confidence=payload.min_confidence,
            train_ratio=payload.train_ratio,
            validation_ratio=payload.validation_ratio,
            oos_ratio=payload.oos_ratio,
            require_trend_alignment=payload.require_trend_alignment,
            min_adx=payload.min_adx,
            min_rvol=payload.min_rvol,
            use_rsi_filter=payload.use_rsi_filter,
            allowed_regimes=payload.allowed_regimes,
            breakeven_r=payload.breakeven_r,
            trailing_stop_atr_mult=payload.trailing_stop_atr_mult,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/backtests")
async def get_backtests(
    limit: int = Query(default=25, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    return await list_backtest_runs(db, limit=limit)


@router.get("/backtests/{run_id}")
async def get_backtest_detail(
    run_id: int,
    db: AsyncSession = Depends(get_db),
) -> dict:
    run = await get_backtest_run(db, run_id)
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Backtest run not found")
    return run


@router.get("/backtests/{run_id}/trades")
async def get_backtest_run_trades(
    run_id: int,
    symbol: str | None = Query(default=None),
    direction: str | None = Query(default=None),
    split_type: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    trades = await get_backtest_trades(
        db, run_id=run_id, symbol=symbol, direction=direction, split_type=split_type
    )
    if trades is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Backtest run not found")
    return trades
