"""Strategy versioning and walk-forward backtesting persistence service."""

from __future__ import annotations

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.engines.backtester import (
    BACKTEST_DISCLAIMER,
    BacktestConfig,
    run_walk_forward_backtest,
)
from app.models.auth import User
from app.models.learning import BacktestRun, BacktestTrade
from app.models.market import MarketSymbol
from app.models.patterns import PatternRule, PatternRuleVersion
from app.models.strategies import Strategy, StrategyRuleConfiguration, StrategyVersion
from app.providers.base import CORE_SIMULATED_TICKERS, CandleDTO
from app.services.market_service import fetch_or_ingest_bars

DEFAULT_STRATEGY_SLUG = "kestrel-candlestick-v1"
DEFAULT_STRATEGY_PARAMS: dict = {
    "initial_capital": 100000.0,
    "position_size_pct": 0.20,
    "slippage_bps": 5.0,
    "commission_bps": 2.0,
    "stop_atr_mult": 1.5,
    "target_atr_mult": 3.0,
    "max_hold_bars": 10,
    "min_confidence": 0.55,
    "train_ratio": 0.60,
    "validation_ratio": 0.20,
    "oos_ratio": 0.20,
}


async def seed_default_strategy(db: AsyncSession, user: User | None = None) -> Strategy:
    existing = (
        await db.execute(select(Strategy).where(Strategy.slug == DEFAULT_STRATEGY_SLUG))
    ).scalar_one_or_none()
    if existing is not None:
        return existing

    strategy = Strategy(
        user_id=user.id if user is not None else None,
        slug=DEFAULT_STRATEGY_SLUG,
        name="KESTREL 27-Pattern Momentum & Reversal",
        description=(
            "Deterministic 27-pattern candlestick strategy with ATR-anchored stops/targets "
            "and chronological train/validation/out-of-sample evaluation."
        ),
        status="active",
    )
    db.add(strategy)
    await db.flush()

    version = StrategyVersion(
        strategy_id=strategy.id,
        version_number=1,
        parameters=dict(DEFAULT_STRATEGY_PARAMS),
        is_immutable=True,
    )
    db.add(version)
    await db.flush()

    rules = (await db.execute(select(PatternRule).where(PatternRule.is_enabled.is_(True)))).scalars().all()
    for rule in rules:
        if rule.active_version_id is not None:
            db.add(
                StrategyRuleConfiguration(
                    strategy_version_id=version.id,
                    pattern_rule_version_id=rule.active_version_id,
                    weight=1.0,
                    filter_conditions={},
                )
            )
    await db.flush()
    return strategy


async def list_strategies_with_versions(db: AsyncSession) -> list[dict]:
    strategies = (await db.execute(select(Strategy).order_by(Strategy.id))).scalars().all()
    out: list[dict] = []
    for st in strategies:
        versions = (
            await db.execute(
                select(StrategyVersion)
                .where(StrategyVersion.strategy_id == st.id)
                .order_by(desc(StrategyVersion.version_number))
            )
        ).scalars().all()
        ver_items = []
        for v in versions:
            cfg_count = len(
                (
                    await db.execute(
                        select(StrategyRuleConfiguration.id).where(
                            StrategyRuleConfiguration.strategy_version_id == v.id
                        )
                    )
                ).scalars().all()
            )
            ver_items.append(
                {
                    "id": v.id,
                    "strategy_id": v.strategy_id,
                    "version_number": v.version_number,
                    "parameters": v.parameters,
                    "is_immutable": v.is_immutable,
                    "rule_count": cfg_count,
                    "created_at": v.created_at.isoformat().replace("+00:00", "Z"),
                }
            )
        out.append(
            {
                "id": st.id,
                "slug": st.slug,
                "name": st.name,
                "description": st.description,
                "status": st.status,
                "versions": ver_items,
            }
        )
    return out


async def create_immutable_strategy_version(
    db: AsyncSession,
    strategy_id: int,
    parameters: dict,
) -> dict | None:
    strategy = (await db.execute(select(Strategy).where(Strategy.id == strategy_id))).scalar_one_or_none()
    if strategy is None:
        return None

    existing_versions = (
        await db.execute(
            select(StrategyVersion).where(StrategyVersion.strategy_id == strategy_id)
        )
    ).scalars().all()
    next_num = max((v.version_number for v in existing_versions), default=0) + 1

    new_ver = StrategyVersion(
        strategy_id=strategy_id,
        version_number=next_num,
        parameters=parameters,
        is_immutable=True,
    )
    db.add(new_ver)
    await db.flush()

    rules = (await db.execute(select(PatternRule).where(PatternRule.is_enabled.is_(True)))).scalars().all()
    for rule in rules:
        if rule.active_version_id is not None:
            db.add(
                StrategyRuleConfiguration(
                    strategy_version_id=new_ver.id,
                    pattern_rule_version_id=rule.active_version_id,
                    weight=1.0,
                    filter_conditions={},
                )
            )
    await db.commit()
    return {
        "id": new_ver.id,
        "strategy_id": new_ver.strategy_id,
        "version_number": new_ver.version_number,
        "parameters": new_ver.parameters,
        "is_immutable": new_ver.is_immutable,
        "rule_count": len(rules),
        "created_at": new_ver.created_at.isoformat().replace("+00:00", "Z"),
    }


async def _load_rule_params_for_strategy_version(
    db: AsyncSession, strategy_version_id: int
) -> tuple[dict[str, dict[str, float]], set[str] | None]:
    configs = (
        await db.execute(
            select(StrategyRuleConfiguration).where(
                StrategyRuleConfiguration.strategy_version_id == strategy_version_id
            )
        )
    ).scalars().all()

    rule_params: dict[str, dict[str, float]] = {}
    enabled_slugs: set[str] = set()

    if configs:
        ver_ids = [c.pattern_rule_version_id for c in configs]
        versions = (
            await db.execute(
                select(PatternRuleVersion)
                .options(selectinload(PatternRuleVersion.rule).selectinload(PatternRule.pattern))
                .where(PatternRuleVersion.id.in_(ver_ids))
            )
        ).scalars().all()
        for ver in versions:
            if ver.rule and ver.rule.pattern:
                slug = ver.rule.pattern.slug
                enabled_slugs.add(slug)
                rule_params[slug] = {
                    k: float(v) for k, v in (ver.parameters or {}).items() if isinstance(v, (int, float))
                }
        return rule_params, enabled_slugs or None

    # Fallback to active pattern rules
    rules = (
        await db.execute(
            select(PatternRule)
            .options(selectinload(PatternRule.pattern), selectinload(PatternRule.versions))
            .where(PatternRule.is_enabled.is_(True))
        )
    ).scalars().all()
    for r in rules:
        if r.pattern:
            enabled_slugs.add(r.pattern.slug)
            active = next((v for v in r.versions if v.id == r.active_version_id), None)
            if active:
                rule_params[r.pattern.slug] = {
                    k: float(v) for k, v in (active.parameters or {}).items() if isinstance(v, (int, float))
                }
    return rule_params, enabled_slugs or None


async def execute_backtest_run(
    db: AsyncSession,
    strategy_version_id: int | None = None,
    symbols: list[str] | None = None,
    timeframe: str = "1d",
    limit: int = 180,
    split_type: str = "walk_forward",
    initial_capital: float = 100_000.0,
    position_size_pct: float = 0.20,
    slippage_bps: float = 5.0,
    commission_bps: float = 2.0,
    stop_atr_mult: float = 1.5,
    target_atr_mult: float = 3.0,
    max_hold_bars: int = 10,
    min_confidence: float = 0.55,
    train_ratio: float = 0.60,
    validation_ratio: float = 0.20,
    oos_ratio: float = 0.20,
    require_trend_alignment: bool = False,
    min_adx: float = 0.0,
    min_rvol: float = 0.0,
    use_rsi_filter: bool = False,
    allowed_regimes: list[str] | None = None,
    breakeven_r: float = 0.0,
    trailing_stop_atr_mult: float = 0.0,
) -> dict:
    # Resolve strategy version (defaulting to latest version of default strategy)
    if strategy_version_id is not None:
        sv = (
            await db.execute(
                select(StrategyVersion).where(StrategyVersion.id == strategy_version_id)
            )
        ).scalar_one_or_none()
        if sv is None:
            raise ValueError(f"StrategyVersion {strategy_version_id} not found")
    else:
        st = await seed_default_strategy(db)
        sv = (
            await db.execute(
                select(StrategyVersion)
                .where(StrategyVersion.strategy_id == st.id)
                .order_by(desc(StrategyVersion.version_number))
                .limit(1)
            )
        ).scalar_one()

    tickers = [t.strip().upper() for t in (symbols or list(CORE_SIMULATED_TICKERS[:3])) if t.strip()]
    if not tickers:
        tickers = list(CORE_SIMULATED_TICKERS[:3])

    sym_rows = (
        await db.execute(select(MarketSymbol).where(MarketSymbol.ticker.in_(tickers)))
    ).scalars().all()
    sym_by_ticker = {s.ticker: s for s in sym_rows}
    missing = [t for t in tickers if t not in sym_by_ticker]
    if missing:
        raise ValueError(f"Unknown symbols: {', '.join(missing)}")

    bars_by_symbol: dict[str, list[CandleDTO]] = {}
    for ticker in tickers:
        bars, _ = await fetch_or_ingest_bars(db, sym_by_ticker[ticker], timeframe=timeframe, limit=limit)
        if len(bars) < 20:
            raise ValueError(f"Insufficient bars for {ticker} ({len(bars)} < 20)")
        bars_by_symbol[ticker] = bars

    rule_params, enabled_slugs = await _load_rule_params_for_strategy_version(db, sv.id)
    cfg = BacktestConfig(
        initial_capital=initial_capital,
        position_size_pct=position_size_pct,
        slippage_bps=slippage_bps,
        commission_bps=commission_bps,
        stop_atr_mult=stop_atr_mult,
        target_atr_mult=target_atr_mult,
        max_hold_bars=max_hold_bars,
        min_confidence=min_confidence,
        train_ratio=train_ratio,
        validation_ratio=validation_ratio,
        oos_ratio=oos_ratio,
        require_trend_alignment=require_trend_alignment,
        min_adx=min_adx,
        min_rvol=min_rvol,
        use_rsi_filter=use_rsi_filter,
        allowed_regimes=tuple(allowed_regimes) if allowed_regimes else None,
        breakeven_r=breakeven_r,
        trailing_stop_atr_mult=trailing_stop_atr_mult,
        enabled_pattern_slugs=enabled_slugs,
        rule_params=rule_params,
    )

    result = run_walk_forward_backtest(bars_by_symbol, timeframe=timeframe, config=cfg)

    # Filter trades/equity if a single split was requested; default walk_forward stores all 3
    if split_type in {"train", "validation", "out_of_sample"}:
        active_trades = [t for t in result.trades if t.split_type == split_type]
        primary_split = result.splits[split_type]
        run_start = primary_split.start_at
        run_end = primary_split.end_at
    else:
        split_type = "walk_forward"
        active_trades = result.trades
        run_start = result.start_at
        run_end = result.end_at

    trade_metadata = [
        {
            "ticker": t.ticker,
            "split_type": t.split_type,
            "direction": t.direction,
            "pattern_slug": t.pattern_slug,
            "pattern_name": t.pattern_name,
            "entry_at": t.entry_at.isoformat().replace("+00:00", "Z"),
            "exit_at": t.exit_at.isoformat().replace("+00:00", "Z"),
            "entry_price": float(t.entry_price),
            "exit_price": float(t.exit_price),
            "stop_loss": float(t.stop_loss),
            "target_price": float(t.target_price),
            "shares": t.shares,
            "pnl": float(t.pnl),
            "return_pct": t.return_pct,
            "hold_bars": t.hold_bars,
            "exit_reason": t.exit_reason,
            "confidence": t.confidence,
            "is_simulated": t.is_simulated,
            "regime_bucket": t.regime_bucket,
            "regime_label": t.regime_label,
            "r_multiple": t.r_multiple,
        }
        for t in active_trades
    ]

    summary_payload = {
        "symbols": result.symbols,
        "timeframe": result.timeframe,
        "source_code": result.source_code,
        "is_simulated": result.is_simulated,
        "config": result.config_snapshot,
        "splits": {k: v.to_dict() for k, v in result.splits.items()},
        "equity_curve": [
            {
                "split_type": pt.split_type,
                "timestamp": pt.timestamp.isoformat().replace("+00:00", "Z"),
                "time": pt.time,
                "equity": pt.equity,
                "drawdown_pct": pt.drawdown_pct,
            }
            for pt in result.equity_curve
        ],
        "trade_details": trade_metadata,
        "total_trades": len(active_trades),
        "oos_return_pct": result.splits["out_of_sample"].total_return_pct,
        "oos_win_rate": result.splits["out_of_sample"].win_rate,
        "oos_max_drawdown_pct": result.splits["out_of_sample"].max_drawdown_pct,
        "disclaimer": BACKTEST_DISCLAIMER,
    }

    run = BacktestRun(
        strategy_version_id=sv.id,
        split_type=split_type,
        start_at=run_start,
        end_at=run_end,
        status="completed",
        summary_metrics=summary_payload,
        is_simulated=result.is_simulated,
    )
    db.add(run)
    await db.flush()

    for t in active_trades:
        sym = sym_by_ticker[t.ticker]
        db.add(
            BacktestTrade(
                backtest_run_id=run.id,
                symbol_id=sym.id,
                direction=t.direction,
                entry_at=t.entry_at,
                exit_at=t.exit_at,
                entry_price=t.entry_price,
                exit_price=t.exit_price,
                pnl=t.pnl,
                return_pct=t.return_pct,
            )
        )

    from app.services.learning_service import persist_learning_artifacts_for_run

    await persist_learning_artifacts_for_run(db, run, trade_metadata)
    await db.commit()
    await db.refresh(run)
    return serialize_backtest_run(run, include_curve=True)


def serialize_backtest_run(run: BacktestRun, include_curve: bool = False) -> dict:
    sm = run.summary_metrics or {}
    data = {
        "id": run.id,
        "strategy_version_id": run.strategy_version_id,
        "split_type": run.split_type,
        "status": run.status,
        "start_at": run.start_at.isoformat().replace("+00:00", "Z"),
        "end_at": run.end_at.isoformat().replace("+00:00", "Z"),
        "created_at": run.created_at.isoformat().replace("+00:00", "Z"),
        "is_simulated": run.is_simulated,
        "source_code": sm.get("source_code", "simulated_deterministic"),
        "symbols": sm.get("symbols", []),
        "timeframe": sm.get("timeframe", "1d"),
        "config": sm.get("config", {}),
        "splits": sm.get("splits", {}),
        "total_trades": sm.get("total_trades", 0),
        "oos_return_pct": sm.get("oos_return_pct", 0.0),
        "oos_win_rate": sm.get("oos_win_rate", 0.0),
        "oos_max_drawdown_pct": sm.get("oos_max_drawdown_pct", 0.0),
        "disclaimer": sm.get("disclaimer", BACKTEST_DISCLAIMER),
    }
    if include_curve:
        data["equity_curve"] = sm.get("equity_curve", [])
    return data


async def list_backtest_runs(db: AsyncSession, limit: int = 25) -> list[dict]:
    runs = (
        await db.execute(select(BacktestRun).order_by(desc(BacktestRun.id)).limit(limit))
    ).scalars().all()
    return [serialize_backtest_run(r, include_curve=False) for r in runs]


async def get_backtest_run(db: AsyncSession, run_id: int) -> dict | None:
    run = (await db.execute(select(BacktestRun).where(BacktestRun.id == run_id))).scalar_one_or_none()
    if run is None:
        return None
    return serialize_backtest_run(run, include_curve=True)


async def get_backtest_trades(
    db: AsyncSession,
    run_id: int,
    symbol: str | None = None,
    direction: str | None = None,
    split_type: str | None = None,
) -> list[dict] | None:
    run = (await db.execute(select(BacktestRun).where(BacktestRun.id == run_id))).scalar_one_or_none()
    if run is None:
        return None

    details = list((run.summary_metrics or {}).get("trade_details", []))
    if details:
        if symbol:
            sym_u = symbol.strip().upper()
            details = [d for d in details if d.get("ticker") == sym_u]
        if direction:
            dir_l = direction.strip().lower()
            details = [d for d in details if d.get("direction") == dir_l]
        if split_type:
            sp_l = split_type.strip().lower()
            details = [d for d in details if d.get("split_type") == sp_l]
        return details

    # Fallback directly from backtest_trades table
    rows = (
        await db.execute(
            select(BacktestTrade, MarketSymbol.ticker)
            .join(MarketSymbol, MarketSymbol.id == BacktestTrade.symbol_id)
            .where(BacktestTrade.backtest_run_id == run_id)
            .order_by(BacktestTrade.entry_at)
        )
    ).all()
    out = []
    for trade, ticker in rows:
        if symbol and ticker != symbol.strip().upper():
            continue
        if direction and trade.direction != direction.strip().lower():
            continue
        out.append(
            {
                "id": trade.id,
                "ticker": ticker,
                "split_type": run.split_type,
                "direction": trade.direction,
                "entry_at": trade.entry_at.isoformat().replace("+00:00", "Z"),
                "exit_at": trade.exit_at.isoformat().replace("+00:00", "Z") if trade.exit_at else None,
                "entry_price": float(trade.entry_price),
                "exit_price": float(trade.exit_price) if trade.exit_price is not None else None,
                "pnl": float(trade.pnl),
                "return_pct": trade.return_pct,
                "is_simulated": run.is_simulated,
            }
        )
    return out
