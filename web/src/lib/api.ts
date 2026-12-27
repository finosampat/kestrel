import {
  DetectedPattern,
  DetectedPatternSchema,
  MarketBarsResponse,
  MarketBarsResponseSchema,
  MarketIndicatorsResponse,
  MarketIndicatorsResponseSchema,
  MarketStatus,
  MarketStatusSchema,
  PatternRule,
  PatternRuleSchema,
  SymbolItem,
  SymbolItemSchema,
  Timeframe,
  TradingSignal,
  TradingSignalSchema,
  Watchlist,
  WatchlistSchema,
} from "@/types/market";
import {
  BacktestCreatePayload,
  BacktestRun,
  BacktestRunSchema,
  BacktestTrade,
  BacktestTradeSchema,
  StrategyItem,
  StrategySchema,
} from "@/types/backtest";
import { z } from "zod";

const API_BASE = import.meta.env.VITE_API_URL || "/api/v1";

async function apiFetch<T>(path: string, schema: z.ZodType<T>, init?: RequestInit): Promise<T> {
  const token = localStorage.getItem("kestrel_access_token");
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  };
  const resp = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: { ...headers, ...(init?.headers as Record<string, string> | undefined) },
  });
  if (!resp.ok) {
    const text = await resp.text();
    throw new Error(`API ${resp.status}: ${text || resp.statusText}`);
  }
  const json = await resp.json();
  return schema.parse(json);
}

export const kestrelApi = {
  getMarketStatus: (): Promise<MarketStatus> =>
    apiFetch("/market/status", MarketStatusSchema),

  getWatchlists: (): Promise<Watchlist[]> =>
    apiFetch("/watchlists", z.array(WatchlistSchema)),

  addSymbolToWatchlist: (watchlistId: number, ticker: string): Promise<Watchlist> =>
    apiFetch(`/watchlists/${watchlistId}/symbols`, WatchlistSchema, {
      method: "POST",
      body: JSON.stringify({ ticker }),
    }),

  removeSymbolFromWatchlist: (watchlistId: number, ticker: string): Promise<Watchlist> =>
    apiFetch(`/watchlists/${watchlistId}/symbols/${encodeURIComponent(ticker)}`, WatchlistSchema, {
      method: "DELETE",
    }),

  searchSymbols: (query: string): Promise<SymbolItem[]> =>
    apiFetch(`/symbols?q=${encodeURIComponent(query)}&limit=15`, z.array(SymbolItemSchema)),

  getBars: (symbol: string, timeframe: Timeframe, limit = 180): Promise<MarketBarsResponse> =>
    apiFetch(
      `/market/bars?symbol=${encodeURIComponent(symbol)}&timeframe=${timeframe}&limit=${limit}`,
      MarketBarsResponseSchema
    ),

  getIndicators: (
    symbol: string,
    timeframe: Timeframe,
    limit = 180
  ): Promise<MarketIndicatorsResponse> =>
    apiFetch(
      `/market/indicators?symbol=${encodeURIComponent(symbol)}&timeframe=${timeframe}&limit=${limit}`,
      MarketIndicatorsResponseSchema
    ),

  getDetections: (
    symbol: string,
    timeframe: Timeframe,
    direction = ""
  ): Promise<DetectedPattern[]> => {
    const dirParam = direction && direction !== "all" ? `&direction=${direction}` : "";
    return apiFetch(
      `/patterns/detections?symbol=${encodeURIComponent(symbol)}&timeframe=${timeframe}${dirParam}&limit=100`,
      z.array(DetectedPatternSchema)
    );
  },

  scanPatterns: (symbol: string, timeframe: Timeframe) =>
    apiFetch(
      `/patterns/scan?symbol=${encodeURIComponent(symbol)}&timeframe=${timeframe}`,
      z.object({
        symbol: z.string(),
        timeframe: z.string(),
        source_code: z.string(),
        is_simulated: z.boolean(),
        detections_count: z.number(),
        signals_count: z.number(),
        detections: z.array(DetectedPatternSchema),
      }),
      { method: "POST" }
    ),

  getPatternRules: (): Promise<PatternRule[]> =>
    apiFetch("/patterns/rules", z.array(PatternRuleSchema)),

  createRuleVersion: (ruleId: number, parameters: Record<string, unknown>, notes: string) =>
    apiFetch(
      `/patterns/rules/${ruleId}/versions`,
      PatternRuleSchema,
      {
        method: "POST",
        body: JSON.stringify({ parameters, notes }),
      }
    ),

  getSignals: (symbol: string, timeframe: Timeframe): Promise<TradingSignal[]> =>
    apiFetch(
      `/signals?symbol=${encodeURIComponent(symbol)}&timeframe=${timeframe}&limit=50`,
      z.array(TradingSignalSchema)
    ),

  getStrategies: (): Promise<StrategyItem[]> =>
    apiFetch("/strategies", z.array(StrategySchema)),

  getBacktests: (limit = 25): Promise<BacktestRun[]> =>
    apiFetch(`/backtests?limit=${limit}`, z.array(BacktestRunSchema)),

  getBacktestDetail: (runId: number): Promise<BacktestRun> =>
    apiFetch(`/backtests/${runId}`, BacktestRunSchema),

  getBacktestTrades: (runId: number, splitType = ""): Promise<BacktestTrade[]> => {
    const sp = splitType && splitType !== "all" ? `?split_type=${encodeURIComponent(splitType)}` : "";
    return apiFetch(`/backtests/${runId}/trades${sp}`, z.array(BacktestTradeSchema));
  },

  runBacktest: (payload: BacktestCreatePayload): Promise<BacktestRun> =>
    apiFetch("/backtests", BacktestRunSchema, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  loginDemo: async () => {
    const resp = await fetch(`${API_BASE}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        email: "demo@kestrel.ai",
        password: "kestrel-demo-2026",
      }),
    });
    if (!resp.ok) throw new Error("Demo login failed");
    const data = await resp.json();
    localStorage.setItem("kestrel_access_token", data.access_token);
    return data;
  },
};
