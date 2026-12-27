"""Phase 4 learning analytics persistence, heatmap queries, and strategy proposal workflow."""

from __future__ import annotations

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.engines.learning import (
    LEARNING_DISCLAIMER,
    compute_conditional_heatmap,
    generate_strategy_proposals,
)
from app.models.learning import BacktestRun, ConditionalPerformance, LearningMetric
from app.models.strategies import Strategy, StrategyProposal, StrategyVersion
from app.services.backtest_service import create_immutable_strategy_version


async def persist_learning_artifacts_for_run(
    db: AsyncSession,
    run: BacktestRun,
    trade_details: list[dict],
) -> None:
    """Persist ConditionalPerformance and LearningMetric rows for a completed backtest run."""
    # Persist overall conditional performance cells (Pattern x Regime)
    overall = compute_conditional_heatmap(trade_details, split_filter="all")
    for cell in overall["cells"]:
        db.add(
            ConditionalPerformance(
                backtest_run_id=run.id,
                pattern_slug=cell["pattern_slug"],
                regime_bucket=cell["regime_bucket"],
                sample_size=int(cell["sample_size"]),
                win_rate=float(cell["win_rate"]),
                expectancy=float(cell["expectancy"]),
                profit_factor=float(cell["profit_factor"]),
            )
        )

    # Persist split-level learning metrics (train, validation, out_of_sample)
    for split_name in ("train", "validation", "out_of_sample"):
        hm = compute_conditional_heatmap(trade_details, split_filter=split_name)
        kpis = hm["kpis"]
        for metric_name in ("win_rate", "expectancy_r", "profit_factor", "sample_size"):
            db.add(
                LearningMetric(
                    backtest_run_id=run.id,
                    metric_name=metric_name,
                    metric_value=float(kpis[metric_name]),
                    split_type=split_name,
                )
            )
    await db.flush()


async def _resolve_backtest_run(db: AsyncSession, run_id: int | None) -> BacktestRun | None:
    if run_id is not None:
        return (await db.execute(select(BacktestRun).where(BacktestRun.id == run_id))).scalar_one_or_none()
    return (
        await db.execute(select(BacktestRun).order_by(desc(BacktestRun.id)).limit(1))
    ).scalar_one_or_none()


async def get_learning_heatmap(
    db: AsyncSession,
    run_id: int | None = None,
    split_type: str = "out_of_sample",
) -> dict:
    run = await _resolve_backtest_run(db, run_id)
    if run is None:
        empty = compute_conditional_heatmap([], split_filter=split_type)
        return {
            "run_id": None,
            "is_simulated": True,
            "source_code": "simulated_deterministic",
            "symbols": [],
            "timeframe": "1d",
            **empty,
        }

    sm = run.summary_metrics or {}
    trades = list(sm.get("trade_details", []))
    hm = compute_conditional_heatmap(trades, split_filter=split_type)
    return {
        "run_id": run.id,
        "is_simulated": run.is_simulated,
        "source_code": sm.get("source_code", "simulated_deterministic"),
        "symbols": sm.get("symbols", []),
        "timeframe": sm.get("timeframe", "1d"),
        **hm,
    }


async def get_hypothetical_trades(
    db: AsyncSession,
    run_id: int | None = None,
    split_type: str = "all",
    regime: str | None = None,
    pattern_slug: str | None = None,
    symbol: str | None = None,
) -> list[dict]:
    run = await _resolve_backtest_run(db, run_id)
    if run is None:
        return []

    sm = run.summary_metrics or {}
    trades = list(sm.get("trade_details", []))
    out: list[dict] = []
    for t in trades:
        if split_type and split_type != "all" and t.get("split_type") != split_type:
            continue
        if regime and t.get("regime_bucket") != regime:
            continue
        if pattern_slug and t.get("pattern_slug") != pattern_slug:
            continue
        if symbol and str(t.get("ticker", "")).upper() != symbol.strip().upper():
            continue
        out.append(t)
    return out


def _serialize_proposal(p: StrategyProposal) -> dict:
    return {
        "id": p.id,
        "strategy_id": p.strategy_id,
        "title": p.title,
        "status": p.status,
        "proposed_diff": p.proposed_diff,
        "evidence_summary": p.evidence_summary,
        "created_at": p.created_at.isoformat().replace("+00:00", "Z"),
        "updated_at": p.updated_at.isoformat().replace("+00:00", "Z"),
    }


async def list_strategy_proposals(
    db: AsyncSession,
    status_filter: str | None = None,
) -> list[dict]:
    stmt = select(StrategyProposal).order_by(desc(StrategyProposal.id))
    if status_filter and status_filter != "all":
        stmt = stmt.where(StrategyProposal.status == status_filter)
    rows = (await db.execute(stmt)).scalars().all()
    return [_serialize_proposal(p) for p in rows]


async def generate_and_save_proposals(
    db: AsyncSession,
    run_id: int | None = None,
) -> list[dict]:
    run = await _resolve_backtest_run(db, run_id)
    if run is None:
        return []

    sv = (
        await db.execute(select(StrategyVersion).where(StrategyVersion.id == run.strategy_version_id))
    ).scalar_one_or_none()
    if sv is None:
        strategy = (await db.execute(select(Strategy).limit(1))).scalar_one_or_none()
        if strategy is None:
            return []
        strategy_id = strategy.id
    else:
        strategy_id = sv.strategy_id

    sm = run.summary_metrics or {}
    trades = list(sm.get("trade_details", []))
    base_cfg = dict(sm.get("config", {}))
    drafts = generate_strategy_proposals(trades, base_config=base_cfg)

    existing_titles = set(
        (
            await db.execute(
                select(StrategyProposal.title).where(StrategyProposal.strategy_id == strategy_id)
            )
        )
        .scalars()
        .all()
    )

    created: list[StrategyProposal] = []
    for d in drafts:
        if d.title in existing_titles:
            continue
        prop = StrategyProposal(
            strategy_id=strategy_id,
            title=d.title,
            status="pending_review",
            proposed_diff=d.proposed_diff,
            evidence_summary={**d.evidence_summary, "backtest_run_id": run.id},
        )
        db.add(prop)
        created.append(prop)
        existing_titles.add(d.title)

    await db.commit()
    for p in created:
        await db.refresh(p)
    return [_serialize_proposal(p) for p in created]


async def approve_strategy_proposal(db: AsyncSession, proposal_id: int) -> dict | None:
    prop = (
        await db.execute(select(StrategyProposal).where(StrategyProposal.id == proposal_id))
    ).scalar_one_or_none()
    if prop is None:
        return None
    if prop.status == "approved":
        return {"proposal": _serialize_proposal(prop), "new_strategy_version": None}

    latest_ver = (
        await db.execute(
            select(StrategyVersion)
            .where(StrategyVersion.strategy_id == prop.strategy_id)
            .order_by(desc(StrategyVersion.version_number))
            .limit(1)
        )
    ).scalar_one_or_none()
    base_params = dict(latest_ver.parameters if latest_ver else {})
    merged_params = {**base_params, **(prop.proposed_diff or {}), "approved_proposal_id": prop.id}

    prop.status = "approved"
    prop.evidence_summary = {
        **(prop.evidence_summary or {}),
        "human_review_status": "approved",
        "disclaimer": LEARNING_DISCLAIMER,
    }
    await db.flush()

    new_ver = await create_immutable_strategy_version(db, prop.strategy_id, merged_params)
    await db.refresh(prop)
    return {
        "proposal": _serialize_proposal(prop),
        "new_strategy_version": new_ver,
    }


async def reject_strategy_proposal(
    db: AsyncSession, proposal_id: int, reason: str = ""
) -> dict | None:
    prop = (
        await db.execute(select(StrategyProposal).where(StrategyProposal.id == proposal_id))
    ).scalar_one_or_none()
    if prop is None:
        return None

    prop.status = "rejected"
    prop.evidence_summary = {
        **(prop.evidence_summary or {}),
        "human_review_status": "rejected",
        "rejection_reason": reason or "Rejected during human review",
    }
    await db.commit()
    await db.refresh(prop)
    return _serialize_proposal(prop)
