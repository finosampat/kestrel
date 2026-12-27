import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { TopBar } from "@/components/layout/TopBar";
import { IndicatorStrip } from "@/components/dashboard/IndicatorStrip";
import { WatchlistSidebar } from "@/components/dashboard/WatchlistSidebar";
import { RightAnalysisPanel } from "@/components/dashboard/RightAnalysisPanel";
import { BacktestPage } from "@/pages/BacktestPage";
import { LearningPage } from "@/pages/LearningPage";
import { PaperTradingPage } from "@/pages/PaperTradingPage";

describe("KESTREL Dashboard Components", () => {
  it("renders KESTREL wordmark, tagline, and SIMULATED DATA badge", () => {
    render(
      <TopBar
        status={{
          provider_code: "simulated_deterministic",
          provider_name: "KESTREL Deterministic Simulator",
          provider_type: "simulated",
          is_simulated: true,
          status: "healthy",
          latency_ms: 4,
          supported_timeframes: ["1m", "5m", "15m", "1h", "4h", "1d", "1w"],
          seeded_tickers: ["AAPL", "MSFT", "NVDA"],
        }}
        wsConnected={true}
      />
    );
    expect(screen.getByText("KESTREL")).toBeInTheDocument();
    expect(screen.getByText("See what others miss")).toBeInTheDocument();
    expect(screen.getByTestId("simulated-data-badge")).toHaveTextContent("SIMULATED DATA");
  });

  it("renders indicator telemetry values", () => {
    render(
      <IndicatorStrip
        latest={{
          timestamp: "2026-12-24T21:00:00Z",
          time: 1798146000,
          rsi_14: 58.4,
          macd_line: 1.25,
          macd_hist: 0.42,
          relative_volume: 1.45,
          vwap: 228.5,
          atr_14: 3.12,
          adx_14: 26.8,
        }}
      />
    );
    expect(screen.getByText("58.4")).toBeInTheDocument();
    expect(screen.getByText("1.45x")).toBeInTheDocument();
    expect(screen.getByText("$228.50")).toBeInTheDocument();
  });

  it("renders watchlist symbols and timeframe selector", () => {
    vi.stubGlobal("fetch", vi.fn());
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <WatchlistSidebar
          watchlist={{
            id: 1,
            name: "Core Tech 7",
            is_default: true,
            items: [
              {
                ticker: "AAPL",
                name: "Apple Inc.",
                sector: "Information Technology",
                sort_order: 0,
                quote: {
                  ticker: "AAPL",
                  bid: 228.4,
                  ask: 228.6,
                  last_price: 228.5,
                  prev_close: 225.0,
                  change_pct: 1.55,
                  volume: 42000000,
                  quoted_at: "2026-12-24T21:00:00Z",
                  source_code: "simulated_deterministic",
                  is_simulated: true,
                },
              },
            ],
          }}
          liveQuotes={{}}
        />
      </QueryClientProvider>
    );
    expect(screen.getByText("AAPL")).toBeInTheDocument();
    expect(screen.getByText("Core Tech 7")).toBeInTheDocument();
    expect(screen.getByText("1d")).toBeInTheDocument();
  });

  it("renders Phase 2 signals, detection history, and immutable pattern rules tabs", () => {
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <RightAnalysisPanel
          symbol="AAPL"
          signals={[
            {
              id: 1,
              symbol: "AAPL",
              timeframe: "1d",
              signal_timestamp: "2026-12-24T21:00:00Z",
              time: 1798146000,
              direction: "bullish",
              status: "active",
              entry_price: 228.5,
              stop_loss: 223.0,
              target_price: 239.5,
              risk_reward: 2.0,
              confidence: 0.78,
              pattern_slug: "hammer",
              pattern_name: "Hammer",
              rationale: {},
              is_simulated: true,
              source_code: "simulated_deterministic",
            },
          ]}
          detections={[
            {
              id: 10,
              symbol: "AAPL",
              pattern_slug: "hammer",
              pattern_name: "Hammer",
              category: "reversal",
              direction: "bullish",
              timeframe: "1d",
              candle_timestamp: "2026-12-24T21:00:00Z",
              time: 1798146000,
              confidence: 0.75,
              rule_version_id: 1,
              rule_version_number: 1,
              metrics: {},
              is_simulated: true,
              source_code: "simulated_deterministic",
            },
          ]}
          latestIndicator={{
            timestamp: "2026-12-24T21:00:00Z",
            time: 1798146000,
            ema_9: 227.1,
            ema_21: 225.4,
            rsi_14: 54.2,
          }}
          rules={[
            {
              id: 1,
              pattern_id: 1,
              pattern_slug: "hammer",
              pattern_name: "Hammer",
              direction: "bullish",
              category: "reversal",
              candle_count: 1,
              name: "Hammer Rule",
              is_enabled: true,
              active_version_id: 1,
              active_version: {
                id: 1,
                rule_id: 1,
                version_number: 1,
                parameters: { min_lower_wick_body_ratio: 2.0 },
                checksum: "abc123",
                notes: "v1",
                is_immutable: true,
                created_at: "2026-12-24T21:00:00Z",
              },
              versions: [],
            },
          ]}
          onScan={() => {}}
          isScanning={false}
        />
      </QueryClientProvider>
    );

    expect(screen.getByText("R:R 2.00")).toBeInTheDocument();
    expect(screen.getByText("BULLISH")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("tab", { name: /rules/i }));
    expect(screen.getByText("Immutable Pattern Rules (1)")).toBeInTheDocument();
    expect(screen.getByText("Hammer")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("tab", { name: /analysis/i }));
    expect(screen.getByText("Calibrated ML Score")).toBeInTheDocument();
    expect(screen.getByText("Grounded AI Brief")).toBeInTheDocument();
    expect(screen.getByText("NARRATIVE ONLY")).toBeInTheDocument();
  });

  it("renders Phase 3 Walk-Forward Backtesting view and TopBar navigation", () => {
    const onNav = vi.fn();
    render(<TopBar wsConnected={true} activeView="workstation" onNavigate={onNav} />);
    fireEvent.click(screen.getByRole("button", { name: /backtesting/i }));
    expect(onNav).toHaveBeenCalledWith("backtesting");

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <BacktestPage />
      </QueryClientProvider>
    );
    expect(screen.getByText("Walk-Forward Runner")).toBeInTheDocument();
    expect(screen.getByText(/does not guarantee future results/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /run walk-forward backtest/i })).toBeInTheDocument();
  });

  it("renders Phase 4 /learning heatmap, TanStack trade table, and proposal queue", () => {
    const onNav = vi.fn();
    render(<TopBar wsConnected={true} activeView="workstation" onNavigate={onNav} />);
    fireEvent.click(screen.getByRole("button", { name: /^learning$/i }));
    expect(onNav).toHaveBeenCalledWith("learning");

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <LearningPage />
      </QueryClientProvider>
    );
    expect(screen.getByText(/Conditional Performance Heatmap/i)).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: /Hypothetical Trade Table/i })).toBeInTheDocument();
    expect(screen.getByText(/Strategy Proposal Queue/i)).toBeInTheDocument();
    expect(screen.getByText(/do not guarantee future results/i)).toBeInTheDocument();
  });

  it("renders Phase 6 Paper Trading desk, order ticket, and audit trail", () => {
    const onNav = vi.fn();
    render(<TopBar wsConnected={true} activeView="workstation" onNavigate={onNav} />);
    fireEvent.click(screen.getByRole("button", { name: /^paper trading$/i }));
    expect(onNav).toHaveBeenCalledWith("paper");

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <PaperTradingPage />
      </QueryClientProvider>
    );
    expect(screen.getByText(/Paper Trading & Execution Desk/i)).toBeInTheDocument();
    expect(screen.getByText(/SIMULATED PAPER PORTFOLIO/i)).toBeInTheDocument();
    expect(screen.getByText(/Paper Order Ticket/i)).toBeInTheDocument();
    expect(screen.getByText(/Governance & Audit Trail/i)).toBeInTheDocument();
  });
});
