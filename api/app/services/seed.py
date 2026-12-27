"""Idempotent database seeding for KESTREL (demo user, S&P 500, simulated core bars)."""

from __future__ import annotations

import csv
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import hash_password
from app.models.auth import User, UserSettings
from app.models.market import (
    MarketCandle,
    MarketDataHealth,
    MarketDataSource,
    MarketQuote,
    MarketSymbol,
    Watchlist,
    WatchlistSymbol,
)
from app.models.paper import PaperAccount
from app.providers.base import CORE_SIMULATED_TICKERS
from app.providers.simulated import DeterministicSimulatedProvider

SP500_CSV_PATH = Path(__file__).resolve().parent.parent / "data" / "sp500.csv"


async def seed_demo_user(db: AsyncSession) -> User:
    settings = get_settings()
    email = settings.demo_user_email.strip().lower()
    user = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
    if user is None:
        user = User(
            email=email,
            hashed_password=hash_password(settings.demo_user_password),
            full_name="KESTREL Demo Analyst",
            role="analyst",
            is_active=True,
        )
        db.add(user)
        await db.flush()
        db.add(UserSettings(user_id=user.id, default_timeframe="1d", theme="dark"))
        db.add(PaperAccount(user_id=user.id, name="KESTREL Demo Paper Account"))
        await db.flush()
    return user


async def seed_sp500_symbols(db: AsyncSession) -> dict[str, MarketSymbol]:
    existing_rows = (await db.execute(select(MarketSymbol))).scalars().all()
    by_ticker = {row.ticker: row for row in existing_rows}

    if SP500_CSV_PATH.is_file():
        with SP500_CSV_PATH.open("r", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            for row in reader:
                ticker = row["ticker"].strip().upper()
                if ticker in by_ticker:
                    continue
                sym = MarketSymbol(
                    ticker=ticker,
                    name=row["name"].strip(),
                    exchange=row["exchange"].strip(),
                    sector=row["sector"].strip(),
                    sub_industry=row.get("sub_industry", "").strip(),
                    asset_class="us_equity",
                    is_sp500=True,
                    is_active=True,
                )
                db.add(sym)
                by_ticker[ticker] = sym
        await db.flush()
    return by_ticker


async def seed_data_sources(db: AsyncSession) -> dict[str, MarketDataSource]:
    existing = (await db.execute(select(MarketDataSource))).scalars().all()
    by_code = {s.code: s for s in existing}
    defaults = [
        ("simulated_deterministic", "KESTREL Deterministic Simulator", "simulated", True, True),
        ("alpaca_live", "Alpaca Market Data v2", "alpaca", False, False),
        ("polygon_live", "Polygon.io Market Data", "polygon", False, False),
    ]
    for code, name, ptype, is_sim, is_act in defaults:
        if code not in by_code:
            src = MarketDataSource(
                code=code,
                name=name,
                provider_type=ptype,
                is_simulated=is_sim,
                is_active=is_act,
            )
            db.add(src)
            by_code[code] = src
    await db.flush()
    return by_code


async def seed_default_watchlist(
    db: AsyncSession, user: User, symbols: dict[str, MarketSymbol]
) -> Watchlist:
    wl = (
        await db.execute(
            select(Watchlist).where(Watchlist.user_id == user.id, Watchlist.is_default.is_(True))
        )
    ).scalar_one_or_none()
    if wl is None:
        wl = Watchlist(user_id=user.id, name="Core Tech 7", is_default=True)
        db.add(wl)
        await db.flush()
        for idx, ticker in enumerate(CORE_SIMULATED_TICKERS):
            sym = symbols.get(ticker)
            if sym is not None:
                db.add(WatchlistSymbol(watchlist_id=wl.id, symbol_id=sym.id, sort_order=idx))
        await db.flush()
    return wl


async def seed_core_simulated_bars(
    db: AsyncSession,
    symbols: dict[str, MarketSymbol],
    sim_source: MarketDataSource,
) -> None:
    provider = DeterministicSimulatedProvider()
    last_bar_ts = None

    for ticker in CORE_SIMULATED_TICKERS:
        sym = symbols.get(ticker)
        if sym is None:
            continue
        existing_candle = (
            await db.execute(
                select(MarketCandle.id)
                .where(
                    MarketCandle.symbol_id == sym.id,
                    MarketCandle.timeframe == "1d",
                    MarketCandle.source_id == sim_source.id,
                )
                .limit(1)
            )
        ).scalar_one_or_none()
        if existing_candle is None:
            bars = provider.generate_bars_sync(symbol=ticker, timeframe="1d", limit=180)
            for b in bars:
                db.add(
                    MarketCandle(
                        symbol_id=sym.id,
                        source_id=sim_source.id,
                        timeframe=b.timeframe,
                        timestamp=b.timestamp,
                        open=b.open,
                        high=b.high,
                        low=b.low,
                        close=b.close,
                        volume=b.volume,
                        vwap=b.vwap,
                        is_simulated=True,
                    )
                )
            if bars:
                last_bar_ts = bars[-1].timestamp

        existing_quote = (
            await db.execute(
                select(MarketQuote.id)
                .where(MarketQuote.symbol_id == sym.id, MarketQuote.source_id == sim_source.id)
                .limit(1)
            )
        ).scalar_one_or_none()
        if existing_quote is None:
            q = await provider.fetch_quote(ticker)
            db.add(
                MarketQuote(
                    symbol_id=sym.id,
                    source_id=sim_source.id,
                    bid=q.bid,
                    ask=q.ask,
                    last_price=q.last_price,
                    prev_close=q.prev_close,
                    change_pct=q.change_pct,
                    volume=q.volume,
                    is_simulated=True,
                    quoted_at=q.quoted_at,
                )
            )

    existing_health = (
        await db.execute(
            select(MarketDataHealth.id).where(MarketDataHealth.source_id == sim_source.id).limit(1)
        )
    ).scalar_one_or_none()
    if existing_health is None:
        db.add(
            MarketDataHealth(
                source_id=sim_source.id,
                status="healthy",
                latency_ms=4,
                last_bar_at=last_bar_ts,
            )
        )
    await db.flush()


async def run_initial_seed(db: AsyncSession) -> None:
    from app.models.learning import BacktestRun
    from app.services.backtest_service import execute_backtest_run, seed_default_strategy
    from app.services.pattern_service import scan_symbol_timeframe, seed_candlestick_patterns

    user = await seed_demo_user(db)
    symbols = await seed_sp500_symbols(db)
    sources = await seed_data_sources(db)
    await seed_default_watchlist(db, user, symbols)
    await seed_core_simulated_bars(db, symbols, sources["simulated_deterministic"])
    await seed_candlestick_patterns(db)
    await seed_default_strategy(db, user)
    await db.commit()

    # Pre-scan core tickers on 1d so markers, detections, and signals are live on first load
    for ticker in CORE_SIMULATED_TICKERS:
        sym = symbols.get(ticker)
        if sym is not None:
            await scan_symbol_timeframe(db, sym, timeframe="1d", limit=180)

    # Seed one baseline chronological walk-forward backtest + proposals if none exist
    existing_bt = (await db.execute(select(BacktestRun.id).limit(1))).scalar_one_or_none()
    if existing_bt is None:
        from app.services.learning_service import generate_and_save_proposals

        seeded_run = await execute_backtest_run(
            db=db,
            symbols=["AAPL", "MSFT", "NVDA"],
            timeframe="1d",
            limit=180,
            split_type="walk_forward",
        )
        await generate_and_save_proposals(db, run_id=seeded_run["id"])

    # Seed Phase 5 knowledge sources and baseline calibrated walk-forward ML model
    from app.models.learning import ModelRegistry
    from app.services.ml_service import seed_knowledge_sources, train_and_register_model

    await seed_knowledge_sources(db)
    await db.commit()
    existing_model = (await db.execute(select(ModelRegistry.id).limit(1))).scalar_one_or_none()
    if existing_model is None:
        await train_and_register_model(
            db=db,
            symbols=["AAPL", "MSFT", "NVDA", "AMZN"],
            timeframe="1d",
            limit=180,
            horizon_bars=5,
        )

    # Seed Phase 6 default paper portfolio + 1 initial simulated paper position
    from app.models.paper import PaperAccount
    from app.services.paper_service import ensure_default_paper_account, submit_paper_order

    existing_paper = (await db.execute(select(PaperAccount.id).limit(1))).scalar_one_or_none()
    if existing_paper is None:
        acct = await ensure_default_paper_account(db, user=user)
        await db.commit()
        await submit_paper_order(
            db=db,
            ticker="AAPL",
            side="buy",
            quantity=10,
            order_type="market",
            account_id=acct.id,
        )
