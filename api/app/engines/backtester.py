"""Deterministic event-driven backtester with strict chronological train/validation/OOS splits.

Hard guarantees:
- Zero lookahead leakage: each split slices bars[:end_idx] before computing indicators,
  patterns, and signals; entries execute on the next bar's open with slippage & commissions.
- Conservative intrabar fill order: if both stop-loss and target fall within the same bar's
  [low, high] range, stop-loss is assumed hit first.
- Never presents historical backtest results as guaranteed future performance.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

from app.engines.indicators import compute_indicators
from app.engines.learning import classify_regime, compute_r_multiple
from app.engines.patterns import detect_patterns
from app.engines.signals import GeneratedSignal, generate_signals
from app.providers.base import CandleDTO

BACKTEST_DISCLAIMER = (
    "Historical backtest on simulated or past market data for research only. "
    "Backtested performance is not indicative of and does not guarantee future results."
)


@dataclass(frozen=True)
class BacktestConfig:
    initial_capital: float = 100_000.0
    position_size_pct: float = 0.20  # fraction of current equity allocated per trade
    slippage_bps: float = 5.0
    commission_bps: float = 2.0
    stop_atr_mult: float = 1.5
    target_atr_mult: float = 3.0
    max_hold_bars: int = 10
    min_confidence: float = 0.55
    train_ratio: float = 0.60
    validation_ratio: float = 0.20
    oos_ratio: float = 0.20
    require_trend_alignment: bool = False
    min_adx: float = 0.0
    min_rvol: float = 0.0
    use_rsi_filter: bool = False
    allowed_regimes: tuple[str, ...] | None = None
    breakeven_r: float = 0.0
    trailing_stop_atr_mult: float = 0.0
    enabled_pattern_slugs: set[str] | None = None
    rule_params: dict[str, dict[str, float]] | None = None

    def validate(self) -> None:
        total = self.train_ratio + self.validation_ratio + self.oos_ratio
        if abs(total - 1.0) > 1e-6:
            raise ValueError(f"Split ratios must sum to 1.0 (got {total:.4f})")
        if self.train_ratio <= 0 or self.validation_ratio <= 0 or self.oos_ratio <= 0:
            raise ValueError("All split ratios (train, validation, out_of_sample) must be > 0")
        if self.initial_capital <= 0:
            raise ValueError("initial_capital must be > 0")
        if not (0 < self.position_size_pct <= 1.0):
            raise ValueError("position_size_pct must be in (0, 1]")
        if self.slippage_bps < 0 or self.commission_bps < 0:
            raise ValueError("slippage_bps and commission_bps must be >= 0")
        if self.max_hold_bars < 1:
            raise ValueError("max_hold_bars must be >= 1")
        if self.min_adx < 0 or self.min_rvol < 0:
            raise ValueError("min_adx and min_rvol must be >= 0")
        if self.breakeven_r < 0 or self.trailing_stop_atr_mult < 0:
            raise ValueError("breakeven_r and trailing_stop_atr_mult must be >= 0")


@dataclass(frozen=True)
class SplitWindow:
    split_type: str  # train | validation | out_of_sample
    start_idx: int
    end_idx: int  # exclusive
    start_at: datetime
    end_at: datetime


@dataclass(frozen=True)
class SimulatedBacktestTrade:
    ticker: str
    split_type: str
    direction: str  # bullish | bearish
    pattern_slug: str
    pattern_name: str
    entry_at: datetime
    exit_at: datetime
    entry_price: Decimal
    exit_price: Decimal
    stop_loss: Decimal
    target_price: Decimal
    shares: float
    pnl: Decimal
    return_pct: float
    hold_bars: int
    exit_reason: str  # target | stop_loss | max_hold | split_end
    confidence: float
    is_simulated: bool
    regime_bucket: str = "sideways"
    regime_label: str = "Sideways"
    r_multiple: float = 0.0


@dataclass(frozen=True)
class EquityPoint:
    split_type: str
    timestamp: datetime
    time: int
    equity: float
    drawdown_pct: float


@dataclass(frozen=True)
class SplitReport:
    split_type: str
    start_at: datetime
    end_at: datetime
    bar_count: int
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    initial_capital: float
    ending_equity: float
    net_pnl: float
    total_return_pct: float
    profit_factor: float
    expectancy_pct: float
    avg_win_pct: float
    avg_loss_pct: float
    max_drawdown_pct: float
    sharpe_ratio: float
    avg_hold_bars: float

    def to_dict(self) -> dict:
        return {
            "split_type": self.split_type,
            "start_at": self.start_at.isoformat().replace("+00:00", "Z"),
            "end_at": self.end_at.isoformat().replace("+00:00", "Z"),
            "bar_count": self.bar_count,
            "total_trades": self.total_trades,
            "winning_trades": self.winning_trades,
            "losing_trades": self.losing_trades,
            "win_rate": self.win_rate,
            "initial_capital": self.initial_capital,
            "ending_equity": self.ending_equity,
            "net_pnl": self.net_pnl,
            "total_return_pct": self.total_return_pct,
            "profit_factor": self.profit_factor,
            "expectancy_pct": self.expectancy_pct,
            "avg_win_pct": self.avg_win_pct,
            "avg_loss_pct": self.avg_loss_pct,
            "max_drawdown_pct": self.max_drawdown_pct,
            "sharpe_ratio": self.sharpe_ratio,
            "avg_hold_bars": self.avg_hold_bars,
        }


@dataclass(frozen=True)
class WalkForwardBacktestResult:
    symbols: list[str]
    timeframe: str
    is_simulated: bool
    source_code: str
    start_at: datetime
    end_at: datetime
    splits: dict[str, SplitReport]
    trades: list[SimulatedBacktestTrade]
    equity_curve: list[EquityPoint]
    disclaimer: str = BACKTEST_DISCLAIMER
    config_snapshot: dict = field(default_factory=dict)


def _dec(val: float) -> Decimal:
    return Decimal(f"{val:.4f}")


def compute_chronological_splits(
    bars: list[CandleDTO],
    train_ratio: float = 0.60,
    validation_ratio: float = 0.20,
    oos_ratio: float = 0.20,
) -> list[SplitWindow]:
    """Partition chronologically sorted bars into strictly non-overlapping Train / Val / OOS."""
    if len(bars) < 20:
        raise ValueError(f"At least 20 bars required for chronological splits (got {len(bars)})")

    for i in range(1, len(bars)):
        if bars[i].timestamp <= bars[i - 1].timestamp:
            raise ValueError("Bars must be strictly increasing in UTC timestamp order")

    n = len(bars)
    train_end = max(10, int(round(n * train_ratio)))
    val_end = max(train_end + 5, int(round(n * (train_ratio + validation_ratio))))
    if val_end >= n - 4:
        val_end = n - 5
        train_end = min(train_end, val_end - 5)

    return [
        SplitWindow(
            split_type="train",
            start_idx=0,
            end_idx=train_end,
            start_at=bars[0].timestamp,
            end_at=bars[train_end - 1].timestamp,
        ),
        SplitWindow(
            split_type="validation",
            start_idx=train_end,
            end_idx=val_end,
            start_at=bars[train_end].timestamp,
            end_at=bars[val_end - 1].timestamp,
        ),
        SplitWindow(
            split_type="out_of_sample",
            start_idx=val_end,
            end_idx=n,
            start_at=bars[val_end].timestamp,
            end_at=bars[n - 1].timestamp,
        ),
    ]


def _apply_slippage(price: float, side: str, slippage_bps: float) -> float:
    mult = slippage_bps / 10_000.0
    if side == "buy":
        return price * (1.0 + mult)
    return max(0.01, price * (1.0 - mult))


def _passes_entry_filters(
    sig: GeneratedSignal,
    bar: CandleDTO,
    ind: object | None,
    config: BacktestConfig,
) -> bool:
    """Apply strictly causal confluence and regime filters using only data at signal bar."""
    if config.require_trend_alignment:
        ema_9 = getattr(ind, "ema_9", None) if ind is not None else None
        ema_21 = getattr(ind, "ema_21", None) if ind is not None else None
        if ema_9 is None or ema_21 is None:
            return False
        if sig.direction == "bullish" and ema_9 <= ema_21:
            return False
        if sig.direction == "bearish" and ema_9 >= ema_21:
            return False

    if config.min_adx > 0:
        adx = getattr(ind, "adx_14", None) if ind is not None else None
        if adx is None or adx < config.min_adx:
            return False

    if config.min_rvol > 0:
        rvol = getattr(ind, "relative_volume", None) if ind is not None else None
        if rvol is None or rvol < config.min_rvol:
            return False

    if config.use_rsi_filter:
        rsi = getattr(ind, "rsi_14", None) if ind is not None else None
        if rsi is not None:
            if sig.direction == "bullish" and rsi > 68.0:
                return False
            if sig.direction == "bearish" and rsi < 32.0:
                return False

    if config.allowed_regimes:
        regime_bucket, _ = classify_regime(ind, float(bar.close))  # type: ignore[arg-type]
        if regime_bucket not in config.allowed_regimes:
            return False

    return True


def _simulate_symbol_split(
    bars: list[CandleDTO],
    window: SplitWindow,
    config: BacktestConfig,
    allocated_capital: float,
) -> tuple[list[SimulatedBacktestTrade], list[EquityPoint]]:
    """Run causal event-driven simulation on a single symbol for one split window.

    Slices `bars[:window.end_idx]` so bars beyond `window.end_idx` are never visible.
    """
    visible_bars = bars[: window.end_idx]
    indicators = compute_indicators(visible_bars)
    hits = detect_patterns(
        visible_bars,
        rule_params=config.rule_params,
        enabled_slugs=config.enabled_pattern_slugs,
    )
    signals = generate_signals(
        visible_bars,
        indicators,
        hits,
        stop_atr_mult=config.stop_atr_mult,
        target_atr_mult=config.target_atr_mult,
        min_rr=0.0,
    )

    # Map bar index -> highest-confidence qualifying signal on that bar
    signal_by_bar: dict[int, GeneratedSignal] = {}
    for sig in signals:
        idx = sig.pattern_hit.candle_index
        if idx < window.start_idx or idx >= window.end_idx - 1:
            continue
        if sig.confidence < config.min_confidence:
            continue
        ind_at_idx = indicators[idx] if idx < len(indicators) else None
        if not _passes_entry_filters(sig, visible_bars[idx], ind_at_idx, config):
            continue
        prev = signal_by_bar.get(idx)
        if prev is None or sig.confidence > prev.confidence:
            signal_by_bar[idx] = sig

    equity = allocated_capital
    peak_equity = equity
    trades: list[SimulatedBacktestTrade] = []
    equity_points: list[EquityPoint] = []

    i = window.start_idx
    while i < window.end_idx:
        bar = visible_bars[i]
        sig = signal_by_bar.get(i)

        if sig is not None and i + 1 < window.end_idx:
            entry_idx = i + 1
            entry_bar = visible_bars[entry_idx]
            is_long = sig.direction == "bullish"
            raw_entry = float(entry_bar.open)
            entry_px = _apply_slippage(
                raw_entry, "buy" if is_long else "sell", config.slippage_bps
            )

            # Anchor stop/target distances relative to actual next-bar open fill
            orig_entry = float(sig.entry_price)
            stop_dist = abs(orig_entry - float(sig.stop_loss))
            target_dist = abs(float(sig.target_price) - orig_entry)
            if is_long:
                stop_px = max(0.01, entry_px - stop_dist)
                target_px = entry_px + target_dist
            else:
                stop_px = entry_px + stop_dist
                target_px = max(0.01, entry_px - target_dist)

            initial_stop_px = stop_px
            risk = max(abs(entry_px - initial_stop_px), 0.01)
            stop_mode = "stop_loss"
            peak_high = entry_px
            trough_low = entry_px

            notional = equity * config.position_size_pct
            shares = notional / max(entry_px, 0.01)
            entry_comm = notional * (config.commission_bps / 10_000.0)

            exit_idx = entry_idx
            exit_px = float(entry_bar.close)
            exit_reason = "split_end"

            j = entry_idx
            while j < window.end_idx:
                b = visible_bars[j]
                hi = float(b.high)
                lo = float(b.low)
                if is_long:
                    hit_stop = lo <= stop_px
                    hit_target = hi >= target_px
                    if hit_stop:
                        exit_px = _apply_slippage(stop_px, "sell", config.slippage_bps)
                        exit_idx = j
                        exit_reason = stop_mode
                        break
                    if hit_target:
                        exit_px = _apply_slippage(target_px, "sell", config.slippage_bps)
                        exit_idx = j
                        exit_reason = "target"
                        break
                else:
                    hit_stop = hi >= stop_px
                    hit_target = lo <= target_px
                    if hit_stop:
                        exit_px = _apply_slippage(stop_px, "buy", config.slippage_bps)
                        exit_idx = j
                        exit_reason = stop_mode
                        break
                    if hit_target:
                        exit_px = _apply_slippage(target_px, "buy", config.slippage_bps)
                        exit_idx = j
                        exit_reason = "target"
                        break

                if (j - entry_idx + 1) >= config.max_hold_bars:
                    exit_px = _apply_slippage(
                        float(b.close), "sell" if is_long else "buy", config.slippage_bps
                    )
                    exit_idx = j
                    exit_reason = "max_hold"
                    break

                if j == window.end_idx - 1:
                    exit_px = _apply_slippage(
                        float(b.close), "sell" if is_long else "buy", config.slippage_bps
                    )
                    exit_idx = j
                    exit_reason = "split_end"
                    break

                # Causal end-of-bar stop ratcheting (takes effect starting bar j + 1)
                if is_long:
                    peak_high = max(peak_high, hi)
                    if config.breakeven_r > 0 and hi >= entry_px + risk * config.breakeven_r:
                        if entry_px > stop_px:
                            stop_px = entry_px
                            stop_mode = "breakeven_stop"
                    if config.trailing_stop_atr_mult > 0:
                        ind_j = indicators[j] if j < len(indicators) else None
                        atr_j = (
                            ind_j.atr_14
                            if (ind_j is not None and ind_j.atr_14)
                            else max(hi - lo, entry_px * 0.015)
                        )
                        trail_px = peak_high - atr_j * config.trailing_stop_atr_mult
                        if trail_px > stop_px:
                            stop_px = trail_px
                            stop_mode = "trailing_stop"
                else:
                    trough_low = min(trough_low, lo)
                    if config.breakeven_r > 0 and lo <= entry_px - risk * config.breakeven_r:
                        if entry_px < stop_px:
                            stop_px = entry_px
                            stop_mode = "breakeven_stop"
                    if config.trailing_stop_atr_mult > 0:
                        ind_j = indicators[j] if j < len(indicators) else None
                        atr_j = (
                            ind_j.atr_14
                            if (ind_j is not None and ind_j.atr_14)
                            else max(hi - lo, entry_px * 0.015)
                        )
                        trail_px = trough_low + atr_j * config.trailing_stop_atr_mult
                        if trail_px < stop_px:
                            stop_px = trail_px
                            stop_mode = "trailing_stop"

                j += 1

            exit_bar = visible_bars[exit_idx]
            exit_comm = (shares * exit_px) * (config.commission_bps / 10_000.0)
            gross_pnl = (exit_px - entry_px) * shares if is_long else (entry_px - exit_px) * shares
            net_pnl = gross_pnl - entry_comm - exit_comm
            ret_pct = (net_pnl / max(notional, 0.01)) * 100.0

            equity = max(0.01, equity + net_pnl)
            peak_equity = max(peak_equity, equity)
            dd_pct = ((peak_equity - equity) / peak_equity) * 100.0 if peak_equity > 0 else 0.0

            ind_at_sig = indicators[i] if i < len(indicators) else None
            regime_bucket, regime_label = classify_regime(ind_at_sig, float(bar.close))
            r_mult = compute_r_multiple(sig.direction, entry_px, exit_px, initial_stop_px)

            trades.append(
                SimulatedBacktestTrade(
                    ticker=bar.ticker,
                    split_type=window.split_type,
                    direction=sig.direction,
                    pattern_slug=sig.pattern_hit.slug,
                    pattern_name=sig.pattern_hit.name,
                    entry_at=entry_bar.timestamp,
                    exit_at=exit_bar.timestamp,
                    entry_price=_dec(entry_px),
                    exit_price=_dec(exit_px),
                    stop_loss=_dec(stop_px),
                    target_price=_dec(target_px),
                    shares=round(shares, 4),
                    pnl=_dec(net_pnl),
                    return_pct=round(ret_pct, 4),
                    hold_bars=(exit_idx - entry_idx + 1),
                    exit_reason=exit_reason,
                    confidence=sig.confidence,
                    is_simulated=bar.is_simulated,
                    regime_bucket=regime_bucket,
                    regime_label=regime_label,
                    r_multiple=r_mult,
                )
            )

            equity_points.append(
                EquityPoint(
                    split_type=window.split_type,
                    timestamp=exit_bar.timestamp,
                    time=int(exit_bar.timestamp.timestamp()),
                    equity=round(equity, 2),
                    drawdown_pct=round(dd_pct, 4),
                )
            )
            # Advance past the exit bar (no overlapping positions on the same symbol)
            i = exit_idx + 1
            continue

        # Record flat equity mark on bar close
        peak_equity = max(peak_equity, equity)
        dd_pct = ((peak_equity - equity) / peak_equity) * 100.0 if peak_equity > 0 else 0.0
        equity_points.append(
            EquityPoint(
                split_type=window.split_type,
                timestamp=bar.timestamp,
                time=int(bar.timestamp.timestamp()),
                equity=round(equity, 2),
                drawdown_pct=round(dd_pct, 4),
            )
        )
        i += 1

    return trades, equity_points


def _summarize_split(
    split_type: str,
    start_at: datetime,
    end_at: datetime,
    bar_count: int,
    initial_capital: float,
    trades: list[SimulatedBacktestTrade],
    equity_curve: list[EquityPoint],
) -> SplitReport:
    total = len(trades)
    wins = [t for t in trades if float(t.pnl) > 0]
    losses = [t for t in trades if float(t.pnl) <= 0]
    win_rate = (len(wins) / total * 100.0) if total > 0 else 0.0

    gross_profit = sum(float(t.pnl) for t in wins)
    gross_loss = abs(sum(float(t.pnl) for t in losses))
    if gross_loss > 0:
        profit_factor = gross_profit / gross_loss
    elif gross_profit > 0:
        profit_factor = 99.0
    else:
        profit_factor = 0.0

    avg_win_pct = (sum(t.return_pct for t in wins) / len(wins)) if wins else 0.0
    avg_loss_pct = (sum(t.return_pct for t in losses) / len(losses)) if losses else 0.0
    expectancy_pct = (sum(t.return_pct for t in trades) / total) if total > 0 else 0.0
    avg_hold = (sum(t.hold_bars for t in trades) / total) if total > 0 else 0.0

    net_pnl = sum(float(t.pnl) for t in trades)
    ending_equity = initial_capital + net_pnl
    total_return_pct = (net_pnl / initial_capital) * 100.0 if initial_capital > 0 else 0.0

    max_dd = max((pt.drawdown_pct for pt in equity_curve), default=0.0)

    # Trade-level annualized Sharpe approximation (bounded & deterministic)
    sharpe = 0.0
    if total >= 2:
        rets = [t.return_pct / 100.0 for t in trades]
        mean_r = sum(rets) / len(rets)
        var_r = sum((r - mean_r) ** 2 for r in rets) / (len(rets) - 1)
        std_r = math.sqrt(var_r)
        if std_r > 1e-9:
            sharpe = (mean_r / std_r) * math.sqrt(min(len(rets), 252))

    return SplitReport(
        split_type=split_type,
        start_at=start_at,
        end_at=end_at,
        bar_count=bar_count,
        total_trades=total,
        winning_trades=len(wins),
        losing_trades=len(losses),
        win_rate=round(win_rate, 2),
        initial_capital=round(initial_capital, 2),
        ending_equity=round(ending_equity, 2),
        net_pnl=round(net_pnl, 2),
        total_return_pct=round(total_return_pct, 2),
        profit_factor=round(profit_factor, 2),
        expectancy_pct=round(expectancy_pct, 3),
        avg_win_pct=round(avg_win_pct, 3),
        avg_loss_pct=round(avg_loss_pct, 3),
        max_drawdown_pct=round(max_dd, 2),
        sharpe_ratio=round(sharpe, 2),
        avg_hold_bars=round(avg_hold, 2),
    )


def run_walk_forward_backtest(
    bars_by_symbol: dict[str, list[CandleDTO]],
    timeframe: str,
    config: BacktestConfig | None = None,
) -> WalkForwardBacktestResult:
    """Execute a multi-symbol chronological walk-forward backtest (Train / Val / OOS)."""
    cfg = config or BacktestConfig()
    cfg.validate()

    if not bars_by_symbol:
        raise ValueError("bars_by_symbol must contain at least one symbol")

    # Enforce strict simulated/live isolation across all input bars
    sim_flags = {b.is_simulated for bars in bars_by_symbol.values() for b in bars}
    if len(sim_flags) > 1:
        raise ValueError("Cannot mix simulated and live bars in a single backtest run")
    is_simulated = next(iter(sim_flags), True)
    source_code = next(
        (b.source_code for bars in bars_by_symbol.values() for b in bars),
        "simulated_deterministic",
    )

    symbols = sorted(bars_by_symbol.keys())
    per_symbol_capital = cfg.initial_capital / len(symbols)

    split_trades: dict[str, list[SimulatedBacktestTrade]] = {
        "train": [],
        "validation": [],
        "out_of_sample": [],
    }
    split_curves_by_ts: dict[str, dict[datetime, float]] = {
        "train": {},
        "validation": {},
        "out_of_sample": {},
    }
    split_starts: dict[str, list[datetime]] = {"train": [], "validation": [], "out_of_sample": []}
    split_ends: dict[str, list[datetime]] = {"train": [], "validation": [], "out_of_sample": []}
    split_bars: dict[str, int] = {"train": 0, "validation": 0, "out_of_sample": 0}

    for ticker in symbols:
        bars = sorted(bars_by_symbol[ticker], key=lambda b: b.timestamp)
        windows = compute_chronological_splits(
            bars,
            train_ratio=cfg.train_ratio,
            validation_ratio=cfg.validation_ratio,
            oos_ratio=cfg.oos_ratio,
        )
        for w in windows:
            t_list, eq_list = _simulate_symbol_split(bars, w, cfg, per_symbol_capital)
            split_trades[w.split_type].extend(t_list)
            split_starts[w.split_type].append(w.start_at)
            split_ends[w.split_type].append(w.end_at)
            split_bars[w.split_type] += w.end_idx - w.start_idx
            for pt in eq_list:
                split_curves_by_ts[w.split_type][pt.timestamp] = (
                    split_curves_by_ts[w.split_type].get(pt.timestamp, 0.0) + pt.equity
                )

    splits_report: dict[str, SplitReport] = {}
    combined_curve: list[EquityPoint] = []
    all_trades: list[SimulatedBacktestTrade] = []

    for split_name in ("train", "validation", "out_of_sample"):
        trades_s = sorted(split_trades[split_name], key=lambda t: t.entry_at)
        all_trades.extend(trades_s)

        ts_map = split_curves_by_ts[split_name]
        sorted_ts = sorted(ts_map.keys())
        peak = cfg.initial_capital
        curve_s: list[EquityPoint] = []
        for ts in sorted_ts:
            eq = round(ts_map[ts], 2)
            peak = max(peak, eq)
            dd = ((peak - eq) / peak) * 100.0 if peak > 0 else 0.0
            curve_s.append(
                EquityPoint(
                    split_type=split_name,
                    timestamp=ts,
                    time=int(ts.timestamp()),
                    equity=eq,
                    drawdown_pct=round(dd, 4),
                )
            )
        combined_curve.extend(curve_s)

        splits_report[split_name] = _summarize_split(
            split_type=split_name,
            start_at=min(split_starts[split_name]),
            end_at=max(split_ends[split_name]),
            bar_count=split_bars[split_name],
            initial_capital=cfg.initial_capital,
            trades=trades_s,
            equity_curve=curve_s,
        )

    return WalkForwardBacktestResult(
        symbols=symbols,
        timeframe=timeframe,
        is_simulated=is_simulated,
        source_code=source_code,
        start_at=splits_report["train"].start_at,
        end_at=splits_report["out_of_sample"].end_at,
        splits=splits_report,
        trades=all_trades,
        equity_curve=combined_curve,
        disclaimer=BACKTEST_DISCLAIMER,
        config_snapshot={
            "initial_capital": cfg.initial_capital,
            "position_size_pct": cfg.position_size_pct,
            "slippage_bps": cfg.slippage_bps,
            "commission_bps": cfg.commission_bps,
            "stop_atr_mult": cfg.stop_atr_mult,
            "target_atr_mult": cfg.target_atr_mult,
            "max_hold_bars": cfg.max_hold_bars,
            "min_confidence": cfg.min_confidence,
            "train_ratio": cfg.train_ratio,
            "validation_ratio": cfg.validation_ratio,
            "oos_ratio": cfg.oos_ratio,
            "require_trend_alignment": cfg.require_trend_alignment,
            "min_adx": cfg.min_adx,
            "min_rvol": cfg.min_rvol,
            "use_rsi_filter": cfg.use_rsi_filter,
            "allowed_regimes": list(cfg.allowed_regimes) if cfg.allowed_regimes else None,
            "breakeven_r": cfg.breakeven_r,
            "trailing_stop_atr_mult": cfg.trailing_stop_atr_mult,
        },
    )
