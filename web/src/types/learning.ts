import { z } from "zod";

export const ConditionalCellSchema = z.object({
  pattern_slug: z.string(),
  pattern_name: z.string(),
  regime_bucket: z.string(),
  regime_label: z.string(),
  sample_size: z.number(),
  win_rate: z.number(),
  expectancy: z.number(),
  profit_factor: z.number(),
});

export const LearningHeatmapSchema = z.object({
  run_id: z.number().nullable(),
  is_simulated: z.boolean(),
  source_code: z.string(),
  symbols: z.array(z.string()),
  timeframe: z.string(),
  split_type: z.string(),
  kpis: z.object({
    sample_size: z.number(),
    win_rate: z.number(),
    expectancy_r: z.number(),
    profit_factor: z.number(),
  }),
  regimes: z.array(z.object({ bucket: z.string(), label: z.string() })),
  patterns: z.array(z.object({ slug: z.string(), name: z.string() })),
  cells: z.array(ConditionalCellSchema),
  disclaimer: z.string(),
});

export const HypotheticalTradeSchema = z.object({
  ticker: z.string(),
  split_type: z.string(),
  direction: z.string(),
  pattern_slug: z.string().optional(),
  pattern_name: z.string().optional(),
  regime_bucket: z.string().optional(),
  regime_label: z.string().optional(),
  entry_at: z.string(),
  exit_at: z.string().nullable().optional(),
  entry_price: z.number(),
  exit_price: z.number().nullable().optional(),
  pnl: z.number(),
  return_pct: z.number(),
  r_multiple: z.number().optional(),
  exit_reason: z.string().optional(),
  is_simulated: z.boolean(),
});

export const StrategyProposalSchema = z.object({
  id: z.number(),
  strategy_id: z.number(),
  title: z.string(),
  status: z.string(),
  proposed_diff: z.record(z.unknown()),
  evidence_summary: z.record(z.unknown()),
  created_at: z.string(),
  updated_at: z.string(),
});

export const ProposalApproveResponseSchema = z.object({
  proposal: StrategyProposalSchema,
  new_strategy_version: z.record(z.unknown()).nullable(),
});

export type ConditionalCell = z.infer<typeof ConditionalCellSchema>;
export type LearningHeatmapResponse = z.infer<typeof LearningHeatmapSchema>;
export type HypotheticalTrade = z.infer<typeof HypotheticalTradeSchema>;
export type StrategyProposal = z.infer<typeof StrategyProposalSchema>;
