import React, { Suspense, lazy, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CandlestickChart } from "@/components/chart/CandlestickChart";
import { IndicatorStrip } from "@/components/dashboard/IndicatorStrip";
import { RightAnalysisPanel } from "@/components/dashboard/RightAnalysisPanel";
import { WatchlistSidebar } from "@/components/dashboard/WatchlistSidebar";
import { AppView, TopBar } from "@/components/layout/TopBar";
import { Badge } from "@/components/ui/badge";
import { useMarketSocket } from "@/hooks/useMarketSocket";
import { kestrelApi } from "@/lib/api";
import { cn, formatPct, formatPrice } from "@/lib/utils";
import { OverlayState, useDashboardStore } from "@/store/useDashboardStore";
import { TIMEFRAMES } from "@/types/market";

const BacktestPage = lazy(() =>
  import("@/pages/BacktestPage").then((m) => ({ default: m.BacktestPage }))
);
const LearningPage = lazy(() =>
  import("@/pages/LearningPage").then((m) => ({ default: m.LearningPage }))
);
const PaperTradingPage = lazy(() =>
  import("@/pages/PaperTradingPage").then((m) => ({ default: m.PaperTradingPage }))
);

function initialViewFromPath(): AppView {
  const path = typeof window !== "undefined" ? window.location.pathname : "/";
  if (path.startsWith("/paper")) return "paper";
  if (path.startsWith("/learning")) return "learning";
  if (path.startsWith("/backtest")) return "backtesting";
  return "workstation";
}

export const DashboardPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [activeView, setActiveView] = useState<AppView>(initialViewFromPath);

  const handleNavigate = (view: AppView) => {
    setActiveView(view);
    if (typeof window !== "undefined" && window.history?.pushState) {
      const nextPath =
        view === "paper"
          ? "/paper"
          : view === "learning"
            ? "/learning"
            : view === "backtesting"
              ? "/backtesting"
              : "/";
      window.history.pushState({}, "", nextPath);
    }
  };
  const {
    selectedSymbol,
    timeframe,
    setTimeframe,
    directionFilter,
    overlays,
    toggleOverlay,
  } = useDashboardStore();

  const { data: status } = useQuery({
    queryKey: ["market-status"],
    queryFn: kestrelApi.getMarketStatus,
  });

  const { data: watchlists = [] } = useQuery({
    queryKey: ["watchlists"],
    queryFn: kestrelApi.getWatchlists,
  });

  const activeWatchlist = watchlists[0];
  const watchlistTickers = useMemo(
    () => activeWatchlist?.items.map((i) => i.ticker) ?? ["AAPL", "MSFT", "NVDA"],
    [activeWatchlist]
  );

  const { liveQuotes, connected } = useMarketSocket(watchlistTickers);

  const isWorkstation = activeView === "workstation";

  const { data: barsResponse, isLoading: barsLoading } = useQuery({
    queryKey: ["bars", selectedSymbol, timeframe],
    queryFn: () => kestrelApi.getBars(selectedSymbol, timeframe, 180),
    enabled: isWorkstation,
  });

  const { data: indicatorsResponse } = useQuery({
    queryKey: ["indicators", selectedSymbol, timeframe],
    queryFn: () => kestrelApi.getIndicators(selectedSymbol, timeframe, 180),
    enabled: isWorkstation,
  });

  const { data: detections = [] } = useQuery({
    queryKey: ["detections", selectedSymbol, timeframe, directionFilter],
    queryFn: () => kestrelApi.getDetections(selectedSymbol, timeframe, directionFilter),
    enabled: isWorkstation,
  });

  const { data: signals = [] } = useQuery({
    queryKey: ["signals", selectedSymbol, timeframe],
    queryFn: () => kestrelApi.getSignals(selectedSymbol, timeframe),
    enabled: isWorkstation,
  });

  const { data: rules = [] } = useQuery({
    queryKey: ["pattern-rules"],
    queryFn: kestrelApi.getPatternRules,
  });

  const scanMutation = useMutation({
    mutationFn: () => kestrelApi.scanPatterns(selectedSymbol, timeframe),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["detections", selectedSymbol, timeframe] });
      queryClient.invalidateQueries({ queryKey: ["signals", selectedSymbol, timeframe] });
      queryClient.invalidateQueries({ queryKey: ["indicators", selectedSymbol, timeframe] });
    },
  });

  const selectedWatchlistItem = activeWatchlist?.items.find((i) => i.ticker === selectedSymbol);
  const currentQuote = liveQuotes[selectedSymbol] ?? selectedWatchlistItem?.quote;
  const isUp = (currentQuote?.change_pct ?? 0) >= 0;

  return (
    <div className="flex min-h-screen flex-col bg-[#0B1220] text-slate-100">
      <TopBar
        status={status}
        wsConnected={connected}
        activeView={activeView}
        onNavigate={handleNavigate}
      />

      {activeView === "backtesting" ? (
        <Suspense fallback={<div className="p-6 text-xs text-[#AAB7C4]">Loading Backtesting...</div>}>
          <BacktestPage />
        </Suspense>
      ) : activeView === "learning" ? (
        <Suspense fallback={<div className="p-6 text-xs text-[#AAB7C4]">Loading Learning Dashboard...</div>}>
          <LearningPage />
        </Suspense>
      ) : activeView === "paper" ? (
        <Suspense fallback={<div className="p-6 text-xs text-[#AAB7C4]">Loading Paper Trading Desk...</div>}>
          <PaperTradingPage />
        </Suspense>
      ) : (
      <div className="flex flex-1 flex-col lg:flex-row overflow-hidden">
        <WatchlistSidebar watchlist={activeWatchlist} liveQuotes={liveQuotes} />

        {/* Center Main Chart Workstation */}
        <main className="flex min-w-0 flex-1 flex-col gap-3 p-3 overflow-y-auto">
          {/* Symbol & Timeframe Bar */}
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-[#1E2B45] bg-[#111A2E] px-3.5 py-2.5">
            <div className="flex flex-wrap items-center gap-3">
              <div>
                <div className="flex items-center gap-2">
                  <h1 className="font-mono text-lg font-bold text-slate-100">{selectedSymbol}</h1>
                  <span className="text-xs text-[#AAB7C4]">
                    {selectedWatchlistItem?.name ?? "US Equity"}
                  </span>
                  {(barsResponse?.is_simulated ?? true) && (
                    <Badge variant="amber">SIMULATED</Badge>
                  )}
                </div>
              </div>
              {currentQuote && (
                <div className="flex items-baseline gap-2 font-mono">
                  <span className="text-base font-bold text-slate-100">
                    {formatPrice(currentQuote.last_price)}
                  </span>
                  <span
                    className={cn(
                      "text-xs font-semibold",
                      isUp ? "text-[#16C784]" : "text-[#EA3943]"
                    )}
                  >
                    {formatPct(currentQuote.change_pct)}
                  </span>
                </div>
              )}
            </div>

            {/* Timeframe Selector */}
            <div className="flex flex-wrap items-center gap-1" aria-label="Chart timeframes">
              {TIMEFRAMES.map((tf) => (
                <button
                  key={tf}
                  type="button"
                  onClick={() => setTimeframe(tf)}
                  className={cn(
                    "rounded px-2 py-1 font-mono text-xs font-medium transition-colors",
                    timeframe === tf
                      ? "bg-[#00D4AA] text-[#0B1220] font-bold"
                      : "bg-[#0B1220] text-[#AAB7C4] hover:text-slate-100"
                  )}
                >
                  {tf}
                </button>
              ))}
            </div>
          </div>

          {/* Indicator Overlay Toggles */}
          <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
            <span className="mr-1 font-semibold uppercase tracking-wider text-[#AAB7C4]">
              Overlays:
            </span>
            {(
              [
                ["ema9", "EMA 9"],
                ["ema21", "EMA 21"],
                ["ema50", "EMA 50"],
                ["ema200", "EMA 200"],
                ["bb", "Bollinger"],
                ["vwap", "VWAP"],
              ] as [keyof OverlayState, string][]
            ).map(([key, label]) => (
              <button
                key={key}
                type="button"
                onClick={() => toggleOverlay(key)}
                className={cn(
                  "rounded border px-2 py-0.5 font-mono transition-colors",
                  overlays[key]
                    ? "border-[#00D4AA]/60 bg-[#00D4AA]/15 text-[#00D4AA]"
                    : "border-[#1E2B45] bg-[#111A2E] text-[#AAB7C4] hover:text-slate-100"
                )}
              >
                {label}
              </button>
            ))}
          </div>

          {/* Candlestick + Volume Chart */}
          {barsLoading ? (
            <div className="flex h-[440px] items-center justify-center rounded-lg border border-[#1E2B45] bg-[#111A2E] text-sm text-[#AAB7C4]">
              Loading {selectedSymbol} ({timeframe}) market bars...
            </div>
          ) : (
            <CandlestickChart
              symbol={selectedSymbol}
              bars={barsResponse?.bars ?? []}
              indicators={indicatorsResponse?.series ?? []}
              detections={detections}
              overlays={overlays}
            />
          )}

          {/* Indicator Telemetry Strip */}
          <IndicatorStrip latest={indicatorsResponse?.latest} />
        </main>

        <RightAnalysisPanel
          symbol={selectedSymbol}
          signals={signals}
          detections={detections}
          latestIndicator={indicatorsResponse?.latest}
          rules={rules}
          onScan={() => scanMutation.mutate()}
          isScanning={scanMutation.isPending}
        />
      </div>
      )}
    </div>
  );
};
