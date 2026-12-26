import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { TopBar } from "@/components/layout/TopBar";
import { IndicatorStrip } from "@/components/dashboard/IndicatorStrip";
import { WatchlistSidebar } from "@/components/dashboard/WatchlistSidebar";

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
});
