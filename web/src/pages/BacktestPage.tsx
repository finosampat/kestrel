import React, { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, Play, RefreshCw, ShieldAlert } from "lucide-react";
import { EquityCurveChart } from "@/components/backtest/EquityCurveChart";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { kestrelApi } from "@/lib/api";
import { BacktestRun, SplitReport } from "@/types/backtest";
import { TIMEFRAMES } from "@/types/market";

const CORE_TICKERS = ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA"];

const REGIME_OPTIONS = [
  { key: "low_vol_up", label: "Low Vol Up" },
  { key: "high_vol_up", label: "High Vol Up" },
  { key: "low_vol_down", label: "Low Vol Down" },
  { key: "high_vol_down", label: "High Vol Down" },
  { key: "sideways", label: "Sideways" },
] as const;

const ALL_REGIME_KEYS = REGIME_OPTIONS.map((r) => r.key);

const SPLIT_LABELS: Record<string, { label: string; badge: string }> = {
  train: { label: "Train (60%)", badge: "In-Sample" },
  validation: { label: "Validation (20%)", badge: "Selection" },
  out_of_sample: { label: "Out-of-Sample (20%)", badge: "Unseen OOS" },
};

export const BacktestPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [selectedRunId, setSelectedRunId] = useState<number | null>(null);
  const [selectedSymbols, setSelectedSymbols] = useState<string[]>(["AAPL", "MSFT", "NVDA"]);
  const [timeframe, setTimeframe] = useState<string>("1d");
  const [slippageBps, setSlippageBps] = useState<number>(5);
  const [commissionBps, setCommissionBps] = useState<number>(2);
  const [stopAtrMult, setStopAtrMult] = useState<number>(1.5);
  const [targetAtrMult, setTargetAtrMult] = useState<number>(3.0);
  const [maxHoldBars, setMaxHoldBars] = useState<number>(10);
  const [minConfidence, setMinConfidence] = useState<number>(0.55);
  const [requireTrendAlignment, setRequireTrendAlignment] = useState<boolean>(false);
  const [useRsiFilter, setUseRsiFilter] = useState<boolean>(false);
  const [minAdx, setMinAdx] = useState<number>(0);
  const [minRvol, setMinRvol] = useState<number>(0);
  const [allowedRegimes, setAllowedRegimes] = useState<string[]>([...ALL_REGIME_KEYS]);
  const [breakevenR, setBreakevenR] = useState<number>(0);
  const [trailingStopAtrMult, setTrailingStopAtrMult] = useState<number>(0);
  const [tradeSplitFilter, setTradeSplitFilter] = useState<string>("all");

  const { data: strategies = [] } = useQuery({
    queryKey: ["strategies"],
    queryFn: kestrelApi.getStrategies,
  });

  const { data: runs = [] } = useQuery({
    queryKey: ["backtests"],
    queryFn: () => kestrelApi.getBacktests(20),
  });

  useEffect(() => {
    if (selectedRunId === null && runs.length > 0) {
      setSelectedRunId(runs[0].id);
    }
  }, [runs, selectedRunId]);

  const { data: activeRun } = useQuery({
    queryKey: ["backtest-detail", selectedRunId],
    queryFn: () => kestrelApi.getBacktestDetail(selectedRunId!),
    enabled: selectedRunId !== null,
  });

  const { data: trades = [] } = useQuery({
    queryKey: ["backtest-trades", selectedRunId, tradeSplitFilter],
    queryFn: () => kestrelApi.getBacktestTrades(selectedRunId!, tradeSplitFilter),
    enabled: selectedRunId !== null,
  });

  const runMutation = useMutation({
    mutationFn: () =>
      kestrelApi.runBacktest({
        strategy_version_id: strategies[0]?.versions[0]?.id,
        symbols: selectedSymbols.length > 0 ? selectedSymbols : ["AAPL"],
        timeframe,
        limit: 180,
        split_type: "walk_forward",
        initial_capital: 100_000,
        position_size_pct: 0.2,
        slippage_bps: slippageBps,
        commission_bps: commissionBps,
        stop_atr_mult: stopAtrMult,
        target_atr_mult: targetAtrMult,
        max_hold_bars: maxHoldBars,
        min_confidence: minConfidence,
        train_ratio: 0.6,
        validation_ratio: 0.2,
        oos_ratio: 0.2,
        require_trend_alignment: requireTrendAlignment,
        min_adx: minAdx,
        min_rvol: minRvol,
        use_rsi_filter: useRsiFilter,
        allowed_regimes:
          allowedRegimes.length > 0 && allowedRegimes.length < ALL_REGIME_KEYS.length
            ? allowedRegimes
            : null,
        breakeven_r: breakevenR,
        trailing_stop_atr_mult: trailingStopAtrMult,
      }),
    onSuccess: (created: BacktestRun) => {
      setSelectedRunId(created.id);
      queryClient.invalidateQueries({ queryKey: ["backtests"] });
      queryClient.invalidateQueries({ queryKey: ["backtest-detail", created.id] });
      queryClient.invalidateQueries({ queryKey: ["backtest-trades", created.id] });
    },
  });

  const toggleTicker = (ticker: string) => {
    setSelectedSymbols((prev) =>
      prev.includes(ticker) ? prev.filter((t) => t !== ticker) : [...prev, ticker]
    );
  };

  const toggleRegime = (regimeKey: string) => {
    setAllowedRegimes((prev) =>
      prev.includes(regimeKey) ? prev.filter((r) => r !== regimeKey) : [...prev, regimeKey]
    );
  };

  const applyHighConfluencePreset = () => {
    setStopAtrMult(1.5);
    setTargetAtrMult(1.75);
    setMinConfidence(0.6);
    setRequireTrendAlignment(true);
    setUseRsiFilter(true);
    setMinAdx(15);
    setMinRvol(1.1);
    setAllowedRegimes(["low_vol_up", "high_vol_up", "low_vol_down", "high_vol_down"]);
    setBreakevenR(1.0);
    setTrailingStopAtrMult(1.25);
  };

  const resetDefaults = () => {
    setStopAtrMult(1.5);
    setTargetAtrMult(3.0);
    setMaxHoldBars(10);
    setMinConfidence(0.55);
    setRequireTrendAlignment(false);
    setUseRsiFilter(false);
    setMinAdx(0);
    setMinRvol(0);
    setAllowedRegimes([...ALL_REGIME_KEYS]);
    setBreakevenR(0);
    setTrailingStopAtrMult(0);
  };

  const renderSplitCard = (key: "train" | "validation" | "out_of_sample", rep?: SplitReport) => {
    if (!rep) return null;
    const meta = SPLIT_LABELS[key];
    const retPositive = rep.total_return_pct >= 0;
    return (
      <div
        key={key}
        className={`rounded-lg border p-3.5 ${
          key === "out_of_sample"
            ? "border-[#00D4AA]/40 bg-[#111A2E]"
            : "border-[#1E2B45] bg-[#0F172A]"
        }`}
      >
        <div className="flex items-center justify-between">
          <span className="text-xs font-semibold text-slate-100">{meta.label}</span>
          <Badge variant={key === "out_of_sample" ? "teal" : "default"}>{meta.badge}</Badge>
        </div>
        <p className="mt-1 text-[10px] font-mono text-[#AAB7C4]">
          {rep.start_at.slice(0, 10)} → {rep.end_at.slice(0, 10)} ({rep.bar_count} bars)
        </p>
        <div className="mt-3 grid grid-cols-3 gap-2 text-xs">
          <div>
            <div className="text-[10px] text-[#AAB7C4]">Return</div>
            <div
              className={`font-mono font-semibold ${
                retPositive ? "text-[#16C784]" : "text-[#EA3943]"
              }`}
            >
              {retPositive ? "+" : ""}
              {rep.total_return_pct.toFixed(2)}%
            </div>
          </div>
          <div>
            <div className="text-[10px] text-[#AAB7C4]">Win Rate</div>
            <div className="font-mono font-semibold text-slate-100">{rep.win_rate.toFixed(1)}%</div>
          </div>
          <div>
            <div className="text-[10px] text-[#AAB7C4]">Trades</div>
            <div className="font-mono font-semibold text-slate-100">{rep.total_trades}</div>
          </div>
          <div>
            <div className="text-[10px] text-[#AAB7C4]">Profit Factor</div>
            <div className="font-mono text-slate-200">{rep.profit_factor.toFixed(2)}</div>
          </div>
          <div>
            <div className="text-[10px] text-[#AAB7C4]">Max DD</div>
            <div className="font-mono text-[#F0B44D]">-{rep.max_drawdown_pct.toFixed(2)}%</div>
          </div>
          <div>
            <div className="text-[10px] text-[#AAB7C4]">Sharpe</div>
            <div className="font-mono text-slate-200">{rep.sharpe_ratio.toFixed(2)}</div>
          </div>
        </div>
      </div>
    );
  };

  return (
    <div className="flex flex-1 flex-col overflow-hidden bg-[#0B1220] text-slate-100 lg:flex-row">
      {/* Left Configuration & Run History Sidebar */}
      <aside className="w-full shrink-0 overflow-y-auto border-b border-[#1E2B45] bg-[#0F172A] p-4 lg:w-80 lg:border-b-0 lg:border-r">
        <div className="flex items-center justify-between">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-[#00D4AA]">
            Walk-Forward Runner
          </h2>
          <Badge variant="amber">Chronological</Badge>
        </div>

        <p className="mt-1.5 text-[11px] text-[#AAB7C4]">
          Strict 60% Train / 20% Validation / 20% OOS splits with next-bar open fills and zero
          lookahead.
        </p>

        <div className="mt-4 space-y-3 text-xs">
          <div>
            <label className="text-[11px] text-[#AAB7C4]">Strategy</label>
            <div className="mt-1 rounded border border-[#1E2B45] bg-[#0B1220] px-2.5 py-1.5 text-slate-200">
              {strategies[0]?.name ?? "KESTREL 27-Pattern Momentum & Reversal"}
              {strategies[0]?.versions[0] && (
                <span className="ml-1.5 font-mono text-[10px] text-[#00D4AA]">
                  v{strategies[0].versions[0].version_number}
                </span>
              )}
            </div>
          </div>

          <div>
            <label className="text-[11px] text-[#AAB7C4]">Universe (Simulated Core 7)</label>
            <div className="mt-1.5 flex flex-wrap gap-1.5">
              {CORE_TICKERS.map((t) => {
                const active = selectedSymbols.includes(t);
                return (
                  <button
                    key={t}
                    type="button"
                    onClick={() => toggleTicker(t)}
                    className={`rounded px-2 py-1 font-mono text-[11px] transition-colors ${
                      active
                        ? "bg-[#00D4AA]/15 text-[#00D4AA] border border-[#00D4AA]/50"
                        : "bg-[#0B1220] text-[#AAB7C4] border border-[#1E2B45] hover:text-slate-100"
                    }`}
                  >
                    {t}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="text-[11px] text-[#AAB7C4]">Timeframe</label>
              <select
                value={timeframe}
                onChange={(e) => setTimeframe(e.target.value)}
                className="mt-1 w-full rounded border border-[#1E2B45] bg-[#0B1220] px-2 py-1.5 font-mono text-xs text-slate-100"
              >
                {TIMEFRAMES.map((tf) => (
                  <option key={tf} value={tf}>
                    {tf}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="text-[11px] text-[#AAB7C4]">Max Hold Bars</label>
              <input
                type="number"
                min={1}
                max={60}
                value={maxHoldBars}
                onChange={(e) => setMaxHoldBars(Number(e.target.value))}
                className="mt-1 w-full rounded border border-[#1E2B45] bg-[#0B1220] px-2 py-1.5 font-mono text-xs text-slate-100"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="text-[11px] text-[#AAB7C4]">Slippage (bps)</label>
              <input
                type="number"
                min={0}
                max={100}
                step={1}
                value={slippageBps}
                onChange={(e) => setSlippageBps(Number(e.target.value))}
                className="mt-1 w-full rounded border border-[#1E2B45] bg-[#0B1220] px-2 py-1.5 font-mono text-xs text-slate-100"
              />
            </div>
            <div>
              <label className="text-[11px] text-[#AAB7C4]">Commission (bps)</label>
              <input
                type="number"
                min={0}
                max={50}
                step={1}
                value={commissionBps}
                onChange={(e) => setCommissionBps(Number(e.target.value))}
                className="mt-1 w-full rounded border border-[#1E2B45] bg-[#0B1220] px-2 py-1.5 font-mono text-xs text-slate-100"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="text-[11px] text-[#AAB7C4]">Stop ATR Mult</label>
              <input
                type="number"
                min={0.5}
                max={5}
                step={0.25}
                value={stopAtrMult}
                onChange={(e) => setStopAtrMult(Number(e.target.value))}
                className="mt-1 w-full rounded border border-[#1E2B45] bg-[#0B1220] px-2 py-1.5 font-mono text-xs text-slate-100"
              />
            </div>
            <div>
              <label className="text-[11px] text-[#AAB7C4]">Target ATR Mult</label>
              <input
                type="number"
                min={0.5}
                max={10}
                step={0.25}
                value={targetAtrMult}
                onChange={(e) => setTargetAtrMult(Number(e.target.value))}
                className="mt-1 w-full rounded border border-[#1E2B45] bg-[#0B1220] px-2 py-1.5 font-mono text-xs text-slate-100"
              />
            </div>
          </div>

          {/* Confluence & Regime Filters */}
          <div className="space-y-2 rounded border border-[#1E2B45] bg-[#0B1220]/70 p-2.5">
            <div className="flex items-center justify-between">
              <span className="text-[10px] font-semibold uppercase tracking-wider text-[#00D4AA]">
                Confluence & Regime Filters
              </span>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={applyHighConfluencePreset}
                  className="text-[10px] font-medium text-[#00D4AA] hover:underline"
                >
                  Preset
                </button>
                <button
                  type="button"
                  onClick={resetDefaults}
                  className="text-[10px] text-[#AAB7C4] hover:text-slate-100"
                >
                  Reset
                </button>
              </div>
            </div>

            <label className="flex items-center justify-between gap-2 text-[11px] text-slate-200 cursor-pointer">
              <span>EMA(9/21) Trend Alignment</span>
              <input
                type="checkbox"
                checked={requireTrendAlignment}
                onChange={(e) => setRequireTrendAlignment(e.target.checked)}
                className="accent-[#00D4AA]"
              />
            </label>

            <label className="flex items-center justify-between gap-2 text-[11px] text-slate-200 cursor-pointer">
              <span>RSI Exhaustion Guard (32–68)</span>
              <input
                type="checkbox"
                checked={useRsiFilter}
                onChange={(e) => setUseRsiFilter(e.target.checked)}
                className="accent-[#00D4AA]"
              />
            </label>

            <div className="grid grid-cols-3 gap-1.5">
              <div>
                <label className="text-[10px] text-[#AAB7C4]">Min Conf</label>
                <input
                  type="number"
                  min={0.45}
                  max={0.95}
                  step={0.05}
                  value={minConfidence}
                  onChange={(e) => setMinConfidence(Number(e.target.value))}
                  className="mt-0.5 w-full rounded border border-[#1E2B45] bg-[#0B1220] px-1.5 py-1 font-mono text-[11px] text-slate-100"
                />
              </div>
              <div>
                <label className="text-[10px] text-[#AAB7C4]">Min ADX</label>
                <input
                  type="number"
                  min={0}
                  max={60}
                  step={1}
                  value={minAdx}
                  onChange={(e) => setMinAdx(Number(e.target.value))}
                  className="mt-0.5 w-full rounded border border-[#1E2B45] bg-[#0B1220] px-1.5 py-1 font-mono text-[11px] text-slate-100"
                />
              </div>
              <div>
                <label className="text-[10px] text-[#AAB7C4]">Min RVOL</label>
                <input
                  type="number"
                  min={0}
                  max={5}
                  step={0.1}
                  value={minRvol}
                  onChange={(e) => setMinRvol(Number(e.target.value))}
                  className="mt-0.5 w-full rounded border border-[#1E2B45] bg-[#0B1220] px-1.5 py-1 font-mono text-[11px] text-slate-100"
                />
              </div>
            </div>

            <div>
              <span className="text-[10px] text-[#AAB7C4]">Allowed Regimes</span>
              <div className="mt-1 flex flex-wrap gap-1">
                {REGIME_OPTIONS.map((reg) => {
                  const active = allowedRegimes.includes(reg.key);
                  return (
                    <button
                      key={reg.key}
                      type="button"
                      onClick={() => toggleRegime(reg.key)}
                      className={`rounded px-1.5 py-0.5 text-[10px] transition-colors ${
                        active
                          ? "bg-[#00D4AA]/15 text-[#00D4AA] border border-[#00D4AA]/40"
                          : "bg-[#0B1220] text-[#AAB7C4] border border-[#1E2B45] hover:text-slate-100"
                      }`}
                    >
                      {reg.label}
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="grid grid-cols-2 gap-1.5 pt-1 border-t border-[#1E2B45]/70">
              <div>
                <label className="text-[10px] text-[#AAB7C4]">Breakeven (R)</label>
                <input
                  type="number"
                  min={0}
                  max={5}
                  step={0.25}
                  value={breakevenR}
                  onChange={(e) => setBreakevenR(Number(e.target.value))}
                  className="mt-0.5 w-full rounded border border-[#1E2B45] bg-[#0B1220] px-1.5 py-1 font-mono text-[11px] text-slate-100"
                />
              </div>
              <div>
                <label className="text-[10px] text-[#AAB7C4]">Trail Stop (ATR)</label>
                <input
                  type="number"
                  min={0}
                  max={5}
                  step={0.25}
                  value={trailingStopAtrMult}
                  onChange={(e) => setTrailingStopAtrMult(Number(e.target.value))}
                  className="mt-0.5 w-full rounded border border-[#1E2B45] bg-[#0B1220] px-1.5 py-1 font-mono text-[11px] text-slate-100"
                />
              </div>
            </div>
          </div>

          <Button
            className="w-full gap-1.5"
            onClick={() => runMutation.mutate()}
            disabled={runMutation.isPending || selectedSymbols.length === 0}
          >
            {runMutation.isPending ? (
              <RefreshCw className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <Play className="h-3.5 w-3.5" />
            )}
            {runMutation.isPending ? "Running Backtest..." : "Run Walk-Forward Backtest"}
          </Button>
          {runMutation.isError && (
            <p className="text-[11px] text-[#EA3943]">
              {(runMutation.error as Error).message}
            </p>
          )}
        </div>

        {/* Recent Runs */}
        <div className="mt-6 border-t border-[#1E2B45] pt-4">
          <h3 className="text-[11px] font-semibold uppercase tracking-wider text-[#AAB7C4]">
            Recent Runs ({runs.length})
          </h3>
          <div className="mt-2 space-y-1.5">
            {runs.map((r) => {
              const selected = r.id === selectedRunId;
              return (
                <button
                  key={r.id}
                  type="button"
                  onClick={() => setSelectedRunId(r.id)}
                  className={`w-full rounded border px-2.5 py-2 text-left text-xs transition-colors ${
                    selected
                      ? "border-[#00D4AA]/50 bg-[#162138]"
                      : "border-[#1E2B45] bg-[#0B1220] hover:bg-[#111A2E]"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="font-mono font-semibold text-slate-100">Run #{r.id}</span>
                    <span
                      className={`font-mono text-[11px] ${
                        r.oos_return_pct >= 0 ? "text-[#16C784]" : "text-[#EA3943]"
                      }`}
                    >
                      OOS {r.oos_return_pct >= 0 ? "+" : ""}
                      {r.oos_return_pct.toFixed(2)}%
                    </span>
                  </div>
                  <div className="mt-0.5 flex items-center justify-between text-[10px] text-[#AAB7C4]">
                    <span>{r.symbols.join(", ")}</span>
                    <span>
                      {r.timeframe} · {r.total_trades} trades
                    </span>
                  </div>
                </button>
              );
            })}
          </div>
        </div>
      </aside>

      {/* Main Results Workspace */}
      <main className="flex-1 overflow-y-auto p-4 lg:p-6 space-y-5">
        {/* Non-Guarantee Research Disclaimer */}
        <div className="flex items-start gap-2.5 rounded-lg border border-[#F0B44D]/35 bg-[#F0B44D]/10 px-3.5 py-2.5 text-xs text-[#F0B44D]">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
          <div>
            <span className="font-semibold">Research Disclaimer: </span>
            {activeRun?.disclaimer ??
              "Historical backtest on simulated or past market data for research only. Backtested performance is not indicative of and does not guarantee future results."}
          </div>
        </div>

        {activeRun ? (
          <>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h1 className="text-base font-semibold text-slate-100">
                  Backtest Run #{activeRun.id} — {activeRun.symbols.join(", ")} ({activeRun.timeframe})
                </h1>
                <p className="text-xs text-[#AAB7C4]">
                  Strategy Version #{activeRun.strategy_version_id} · Source:{" "}
                  <span className="font-mono text-slate-200">{activeRun.source_code}</span>
                </p>
              </div>
              {activeRun.is_simulated && (
                <Badge variant="amber" className="gap-1">
                  <ShieldAlert className="h-3 w-3" />
                  SIMULATED BACKTEST
                </Badge>
              )}
            </div>

            {/* Train / Validation / OOS Cards */}
            <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
              {renderSplitCard("train", activeRun.splits?.train)}
              {renderSplitCard("validation", activeRun.splits?.validation)}
              {renderSplitCard("out_of_sample", activeRun.splits?.out_of_sample)}
            </div>

            {/* Equity Curve */}
            <section className="rounded-lg border border-[#1E2B45] bg-[#0F172A] p-4">
              <div className="mb-2 flex items-center justify-between">
                <h2 className="text-xs font-semibold uppercase tracking-wider text-[#AAB7C4]">
                  Walk-Forward Equity Curve (Chronological)
                </h2>
                <span className="font-mono text-[11px] text-[#00D4AA]">
                  Initial Capital: $100,000
                </span>
              </div>
              <EquityCurveChart points={activeRun.equity_curve ?? []} />
            </section>

            {/* Trade Ledger */}
            <section className="rounded-lg border border-[#1E2B45] bg-[#0F172A] p-4">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-xs font-semibold uppercase tracking-wider text-[#AAB7C4]">
                  Simulated Trade Ledger ({trades.length})
                </h2>
                <div className="flex items-center gap-1">
                  {(["all", "train", "validation", "out_of_sample"] as const).map((sp) => (
                    <button
                      key={sp}
                      type="button"
                      onClick={() => setTradeSplitFilter(sp)}
                      className={`rounded px-2 py-1 text-[11px] transition-colors ${
                        tradeSplitFilter === sp
                          ? "bg-[#00D4AA]/15 text-[#00D4AA] border border-[#00D4AA]/40"
                          : "bg-[#0B1220] text-[#AAB7C4] border border-[#1E2B45] hover:text-slate-100"
                      }`}
                    >
                      {sp === "out_of_sample" ? "OOS" : sp.charAt(0).toUpperCase() + sp.slice(1)}
                    </button>
                  ))}
                </div>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-[#1E2B45] text-[10px] uppercase text-[#AAB7C4]">
                    <tr>
                      <th className="py-2 pr-3">Ticker</th>
                      <th className="py-2 pr-3">Split</th>
                      <th className="py-2 pr-3">Pattern</th>
                      <th className="py-2 pr-3">Dir</th>
                      <th className="py-2 pr-3">Entry</th>
                      <th className="py-2 pr-3">Exit</th>
                      <th className="py-2 pr-3">Reason</th>
                      <th className="py-2 pr-3 text-right">PnL</th>
                      <th className="py-2 text-right">Return</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#1E2B45]/60 font-mono">
                    {trades.slice(0, 100).map((t, idx) => (
                      <tr key={`${t.ticker}-${t.entry_at}-${idx}`} className="hover:bg-[#111A2E]">
                        <td className="py-2 pr-3 font-semibold text-slate-100">{t.ticker}</td>
                        <td className="py-2 pr-3 text-[11px] text-[#AAB7C4]">
                          {t.split_type === "out_of_sample" ? "OOS" : t.split_type}
                        </td>
                        <td className="py-2 pr-3 font-sans text-slate-200">
                          {t.pattern_name ?? t.pattern_slug ?? "—"}
                        </td>
                        <td className="py-2 pr-3">
                          <span
                            className={
                              t.direction === "bullish" ? "text-[#16C784]" : "text-[#EA3943]"
                            }
                          >
                            {t.direction.toUpperCase()}
                          </span>
                        </td>
                        <td className="py-2 pr-3 text-slate-200">${t.entry_price.toFixed(2)}</td>
                        <td className="py-2 pr-3 text-slate-200">
                          {t.exit_price !== null && t.exit_price !== undefined
                            ? `$${t.exit_price.toFixed(2)}`
                            : "—"}
                        </td>
                        <td className="py-2 pr-3 text-[11px] text-[#AAB7C4]">
                          {t.exit_reason ?? "—"}
                        </td>
                        <td
                          className={`py-2 pr-3 text-right ${
                            t.pnl >= 0 ? "text-[#16C784]" : "text-[#EA3943]"
                          }`}
                        >
                          {t.pnl >= 0 ? "+" : ""}${t.pnl.toFixed(2)}
                        </td>
                        <td
                          className={`py-2 text-right ${
                            t.return_pct >= 0 ? "text-[#16C784]" : "text-[#EA3943]"
                          }`}
                        >
                          {t.return_pct >= 0 ? "+" : ""}
                          {t.return_pct.toFixed(2)}%
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          </>
        ) : (
          <div className="rounded-lg border border-[#1E2B45] bg-[#0F172A] p-8 text-center text-sm text-[#AAB7C4]">
            Select a historical run or click <strong>Run Walk-Forward Backtest</strong> to evaluate
            chronological Train / Validation / Out-of-Sample performance.
          </div>
        )}
      </main>
    </div>
  );
};
