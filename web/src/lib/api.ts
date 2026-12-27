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
import {
  HypotheticalTrade,
  HypotheticalTradeSchema,
  LearningHeatmapResponse,
  LearningHeatmapSchema,
  ProposalApproveResponseSchema,
  StrategyProposal,
  StrategyProposalSchema,
} from "@/types/learning";
import {
  GroundedBrief,
  GroundedBriefSchema,
  ModelScore,
  ModelScoreSchema,
  RegisteredModel,
  RegisteredModelSchema,
} from "@/types/models";
import {
  AuditLogItem,
  AuditLogItemSchema,
  PaperAccount,
  PaperAccountSchema,
  PaperOrder,
  PaperOrderSchema,
  PaperOrderSubmitResponseSchema,
  PaperPosition,
  PaperPositionSchema,
  SimulatedTrade,
  SimulatedTradeSchema,
} from "@/types/paper";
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

  getLearningHeatmap: (
    splitType = "out_of_sample",
    runId?: number
  ): Promise<LearningHeatmapResponse> => {
    const runParam = runId !== undefined ? `&run_id=${runId}` : "";
    return apiFetch(
      `/learning/heatmap?split_type=${encodeURIComponent(splitType)}${runParam}`,
      LearningHeatmapSchema
    );
  },

  getHypotheticalTrades: (params: {
    splitType?: string;
    runId?: number;
    regime?: string;
    patternSlug?: string;
  }): Promise<HypotheticalTrade[]> => {
    const qs = new URLSearchParams();
    if (params.splitType) qs.set("split_type", params.splitType);
    if (params.runId !== undefined) qs.set("run_id", String(params.runId));
    if (params.regime) qs.set("regime", params.regime);
    if (params.patternSlug) qs.set("pattern_slug", params.patternSlug);
    return apiFetch(
      `/learning/hypothetical-trades?${qs.toString()}`,
      z.array(HypotheticalTradeSchema)
    );
  },

  getStrategyProposals: (statusFilter = "all"): Promise<StrategyProposal[]> => {
    const qs = statusFilter && statusFilter !== "all" ? `?status=${encodeURIComponent(statusFilter)}` : "";
    return apiFetch(`/strategies/proposals${qs}`, z.array(StrategyProposalSchema));
  },

  generateStrategyProposals: (runId?: number): Promise<StrategyProposal[]> => {
    const qs = runId !== undefined ? `?run_id=${runId}` : "";
    return apiFetch(`/strategies/proposals/generate${qs}`, z.array(StrategyProposalSchema), {
      method: "POST",
    });
  },

  approveStrategyProposal: (proposalId: number) =>
    apiFetch(
      `/strategies/proposals/${proposalId}/approve`,
      ProposalApproveResponseSchema,
      { method: "POST" }
    ),

  rejectStrategyProposal: (proposalId: number, reason = "Rejected during review"): Promise<StrategyProposal> =>
    apiFetch(`/strategies/proposals/${proposalId}/reject`, StrategyProposalSchema, {
      method: "POST",
      body: JSON.stringify({ reason }),
    }),

  getModels: (): Promise<RegisteredModel[]> =>
    apiFetch("/models", z.array(RegisteredModelSchema)),

  trainModel: (payload: {
    symbols?: string[];
    timeframe?: string;
    limit?: number;
    horizon_bars?: number;
  } = {}): Promise<RegisteredModel> =>
    apiFetch("/models/train", RegisteredModelSchema, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getModelScore: (symbol: string, timeframe = "1d"): Promise<ModelScore> =>
    apiFetch(
      `/models/score?symbol=${encodeURIComponent(symbol)}&timeframe=${encodeURIComponent(timeframe)}`,
      ModelScoreSchema
    ),

  explainAnalysis: (symbol: string, timeframe = "1d", question = ""): Promise<GroundedBrief> =>
    apiFetch("/analysis/explain", GroundedBriefSchema, {
      method: "POST",
      body: JSON.stringify({ symbol, timeframe, question }),
    }),

  getPaperAccounts: (): Promise<PaperAccount[]> =>
    apiFetch("/paper/accounts", z.array(PaperAccountSchema)),

  getPaperPositions: (accountId?: number): Promise<PaperPosition[]> => {
    const qs = accountId !== undefined ? `?account_id=${accountId}` : "";
    return apiFetch(`/paper/positions${qs}`, z.array(PaperPositionSchema));
  },

  getPaperOrders: (accountId?: number): Promise<PaperOrder[]> => {
    const qs = accountId !== undefined ? `?account_id=${accountId}` : "";
    return apiFetch(`/paper/orders${qs}`, z.array(PaperOrderSchema));
  },

  getPaperTrades: (accountId?: number): Promise<SimulatedTrade[]> => {
    const qs = accountId !== undefined ? `?account_id=${accountId}` : "";
    return apiFetch(`/paper/trades${qs}`, z.array(SimulatedTradeSchema));
  },

  submitPaperOrder: (payload: {
    symbol: string;
    side: "buy" | "sell";
    order_type?: "market" | "limit";
    quantity: number;
    limit_price?: number;
    account_id?: number;
  }) =>
    apiFetch("/paper/orders", PaperOrderSubmitResponseSchema, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  resetPaperAccount: (accountId: number): Promise<PaperAccount> =>
    apiFetch(`/paper/accounts/${accountId}/reset`, PaperAccountSchema, {
      method: "POST",
    }),

  getAuditLogs: (limit = 25): Promise<AuditLogItem[]> =>
    apiFetch(`/audit/logs?limit=${limit}`, z.array(AuditLogItemSchema)),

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
