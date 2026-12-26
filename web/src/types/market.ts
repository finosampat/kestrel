import { z } from "zod";

export const TIMEFRAMES = ["1m", "5m", "15m", "1h", "4h", "1d", "1w"] as const;
export type Timeframe = (typeof TIMEFRAMES)[number];

export const QuoteSchema = z.object({
  ticker: z.string(),
  bid: z.number(),
  ask: z.number(),
  last_price: z.number(),
  prev_close: z.number(),
  change_pct: z.number(),
  volume: z.number(),
  quoted_at: z.string(),
  source_code: z.string(),
  is_simulated: z.boolean(),
});

export type Quote = z.infer<typeof QuoteSchema>;

export const CandleSchema = z.object({
  timestamp: z.string(),
  time: z.number(),
  open: z.number(),
  high: z.number(),
  low: z.number(),
  close: z.number(),
  volume: z.number(),
  vwap: z.number().nullable().optional(),
});

export type Candle = z.infer<typeof CandleSchema>;

export const MarketBarsResponseSchema = z.object({
  symbol: z.string(),
  timeframe: z.string(),
  source_code: z.string(),
  is_simulated: z.boolean(),
  count: z.number(),
  bars: z.array(CandleSchema),
});

export type MarketBarsResponse = z.infer<typeof MarketBarsResponseSchema>;

export const IndicatorPointSchema = z.object({
  timestamp: z.string(),
  time: z.number(),
  rsi_14: z.number().nullable().optional(),
  macd_line: z.number().nullable().optional(),
  macd_signal: z.number().nullable().optional(),
  macd_hist: z.number().nullable().optional(),
  volume_sma_20: z.number().nullable().optional(),
  relative_volume: z.number().nullable().optional(),
  vwap: z.number().nullable().optional(),
  ema_9: z.number().nullable().optional(),
  ema_21: z.number().nullable().optional(),
  ema_50: z.number().nullable().optional(),
  ema_200: z.number().nullable().optional(),
  atr_14: z.number().nullable().optional(),
  bb_upper: z.number().nullable().optional(),
  bb_middle: z.number().nullable().optional(),
  bb_lower: z.number().nullable().optional(),
  adx_14: z.number().nullable().optional(),
});

export type IndicatorPoint = z.infer<typeof IndicatorPointSchema>;

export const MarketIndicatorsResponseSchema = z.object({
  symbol: z.string(),
  timeframe: z.string(),
  source_code: z.string(),
  is_simulated: z.boolean(),
  latest: IndicatorPointSchema.nullable(),
  series: z.array(IndicatorPointSchema),
});

export type MarketIndicatorsResponse = z.infer<typeof MarketIndicatorsResponseSchema>;

export const MarketStatusSchema = z.object({
  provider_code: z.string(),
  provider_name: z.string(),
  provider_type: z.string(),
  is_simulated: z.boolean(),
  status: z.string(),
  latency_ms: z.number(),
  supported_timeframes: z.array(z.string()),
  seeded_tickers: z.array(z.string()),
  last_bar_at: z.string().nullable().optional(),
  error_message: z.string().nullable().optional(),
});

export type MarketStatus = z.infer<typeof MarketStatusSchema>;

export const WatchlistItemSchema = z.object({
  ticker: z.string(),
  name: z.string(),
  sector: z.string(),
  sort_order: z.number(),
  quote: QuoteSchema.nullable().optional(),
});

export const WatchlistSchema = z.object({
  id: z.number(),
  name: z.string(),
  is_default: z.boolean(),
  items: z.array(WatchlistItemSchema),
});

export type Watchlist = z.infer<typeof WatchlistSchema>;

export const SymbolItemSchema = z.object({
  id: z.number(),
  ticker: z.string(),
  name: z.string(),
  exchange: z.string(),
  sector: z.string(),
  sub_industry: z.string(),
  asset_class: z.string(),
  is_sp500: z.boolean(),
  is_seeded: z.boolean(),
});

export type SymbolItem = z.infer<typeof SymbolItemSchema>;

export const DetectedPatternSchema = z.object({
  id: z.number(),
  symbol: z.string(),
  pattern_slug: z.string(),
  pattern_name: z.string(),
  category: z.string(),
  direction: z.string(),
  timeframe: z.string(),
  candle_timestamp: z.string(),
  time: z.number(),
  confidence: z.number(),
  rule_version_id: z.number(),
  rule_version_number: z.number(),
  metrics: z.record(z.unknown()),
  is_simulated: z.boolean(),
  source_code: z.string(),
});

export type DetectedPattern = z.infer<typeof DetectedPatternSchema>;

export const TradingSignalSchema = z.object({
  id: z.number(),
  symbol: z.string(),
  timeframe: z.string(),
  signal_timestamp: z.string(),
  time: z.number(),
  direction: z.string(),
  status: z.string(),
  entry_price: z.number(),
  stop_loss: z.number(),
  target_price: z.number(),
  risk_reward: z.number(),
  confidence: z.number(),
  pattern_slug: z.string().nullable().optional(),
  pattern_name: z.string().nullable().optional(),
  rationale: z.record(z.unknown()),
  is_simulated: z.boolean(),
  source_code: z.string(),
});

export type TradingSignal = z.infer<typeof TradingSignalSchema>;

export const PatternRuleVersionSchema = z.object({
  id: z.number(),
  rule_id: z.number(),
  version_number: z.number(),
  parameters: z.record(z.unknown()),
  checksum: z.string(),
  notes: z.string(),
  is_immutable: z.boolean(),
  created_at: z.string(),
});

export const PatternRuleSchema = z.object({
  id: z.number(),
  pattern_id: z.number(),
  pattern_slug: z.string(),
  pattern_name: z.string(),
  direction: z.string(),
  category: z.string(),
  candle_count: z.number(),
  name: z.string(),
  is_enabled: z.boolean(),
  active_version_id: z.number().nullable(),
  active_version: PatternRuleVersionSchema.nullable().optional(),
  versions: z.array(PatternRuleVersionSchema),
});

export type PatternRule = z.infer<typeof PatternRuleSchema>;
