import { z } from "zod";

export const StrategyVersionSchema = z.object({
  id: z.number(),
  strategy_id: z.number(),
  version_number: z.number(),
  parameters: z.record(z.unknown()),
  is_immutable: z.boolean(),
  rule_count: z.number(),
  created_at: z.string(),
});

export const StrategySchema = z.object({
  id: z.number(),
  slug: z.string(),
  name: z.string(),
  description: z.string(),
  status: z.string(),
  versions: z.array(StrategyVersionSchema),
});

export const SplitReportSchema = z.object({
  split_type: z.string(),
  start_at: z.string(),
  end_at: z.string(),
  bar_count: z.number(),
  total_trades: z.number(),
  winning_trades: z.number(),
  losing_trades: z.number(),
  win_rate: z.number(),
  initial_capital: z.number(),
  ending_equity: z.number(),
  net_pnl: z.number(),
  total_return_pct: z.number(),
  profit_factor: z.number(),
  expectancy_pct: z.number(),
  avg_win_pct: z.number(),
  avg_loss_pct: z.number(),
  max_drawdown_pct: z.number(),
  sharpe_ratio: z.number(),
  avg_hold_bars: z.number(),
});

export const EquityPointSchema = z.object({
  split_type: z.string(),
  timestamp: z.string(),
  time: z.number(),
  equity: z.number(),
  drawdown_pct: z.number(),
});

export const BacktestRunSchema = z.object({
  id: z.number(),
  strategy_version_id: z.number(),
  split_type: z.string(),
  status: z.string(),
  start_at: z.string(),
  end_at: z.string(),
  created_at: z.string(),
  is_simulated: z.boolean(),
  source_code: z.string(),
  symbols: z.array(z.string()),
  timeframe: z.string(),
  config: z.record(z.unknown()),
  splits: z.record(SplitReportSchema),
  total_trades: z.number(),
  oos_return_pct: z.number(),
  oos_win_rate: z.number(),
  oos_max_drawdown_pct: z.number(),
  disclaimer: z.string(),
  equity_curve: z.array(EquityPointSchema).optional(),
});

export const BacktestTradeSchema = z.object({
  ticker: z.string(),
  split_type: z.string(),
  direction: z.string(),
  pattern_slug: z.string().optional(),
  pattern_name: z.string().optional(),
  entry_at: z.string(),
  exit_at: z.string().nullable().optional(),
  entry_price: z.number(),
  exit_price: z.number().nullable().optional(),
  stop_loss: z.number().optional(),
  target_price: z.number().optional(),
  shares: z.number().optional(),
  pnl: z.number(),
  return_pct: z.number(),
  hold_bars: z.number().optional(),
  exit_reason: z.string().optional(),
  confidence: z.number().optional(),
  is_simulated: z.boolean(),
});

export type StrategyItem = z.infer<typeof StrategySchema>;
export type SplitReport = z.infer<typeof SplitReportSchema>;
export type EquityPoint = z.infer<typeof EquityPointSchema>;
export type BacktestRun = z.infer<typeof BacktestRunSchema>;
export type BacktestTrade = z.infer<typeof BacktestTradeSchema>;

export interface BacktestCreatePayload {
  strategy_version_id?: number;
  symbols: string[];
  timeframe: string;
  limit: number;
  split_type: "walk_forward" | "train" | "validation" | "out_of_sample";
  initial_capital: number;
  position_size_pct: number;
  slippage_bps: number;
  commission_bps: number;
  stop_atr_mult: number;
  target_atr_mult: number;
  max_hold_bars: number;
  min_confidence: number;
  train_ratio: number;
  validation_ratio: number;
  oos_ratio: number;
  require_trend_alignment?: boolean;
  min_adx?: number;
  min_rvol?: number;
  use_rsi_filter?: boolean;
  allowed_regimes?: string[] | null;
  breakeven_r?: number;
  trailing_stop_atr_mult?: number;
}
