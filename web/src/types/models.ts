import { z } from "zod";

export const SplitEvaluationSchema = z.object({
  sample_size: z.number(),
  base_rate: z.number(),
  accuracy: z.number(),
  roc_auc: z.number(),
  brier_score: z.number(),
  log_loss: z.number(),
  ece: z.number(),
});

export const RegisteredModelSchema = z.object({
  id: z.number(),
  name: z.string(),
  version: z.string(),
  model_type: z.string(),
  artifact_uri: z.string(),
  status: z.string(),
  is_simulated: z.boolean(),
  symbols: z.array(z.string()),
  timeframe: z.string(),
  evaluations: z.record(z.string(), SplitEvaluationSchema),
  created_at: z.string(),
  disclaimer: z.string(),
});
export type RegisteredModel = z.infer<typeof RegisteredModelSchema>;

export const ModelDriverSchema = z.object({
  feature: z.string(),
  contribution: z.number(),
});

export const ModelScoreSchema = z.object({
  symbol: z.string(),
  timeframe: z.string(),
  model_id: z.number(),
  model_name: z.string(),
  model_version: z.string(),
  is_simulated: z.boolean(),
  source_code: z.string(),
  calibrated_probability: z.number(),
  raw_logit: z.number(),
  top_drivers: z.array(ModelDriverSchema),
  disclaimer: z.string(),
});
export type ModelScore = z.infer<typeof ModelScoreSchema>;

export const CitationSchema = z.object({
  title: z.string(),
  source_type: z.string(),
  uri: z.string(),
});

export const GroundedBriefSchema = z.object({
  log_id: z.number().optional(),
  symbol: z.string(),
  timeframe: z.string(),
  is_simulated: z.boolean(),
  source_code: z.string(),
  model_name: z.string(),
  prompt_hash: z.string(),
  summary: z.string(),
  bullish_factors: z.array(z.string()),
  bearish_risks: z.array(z.string()),
  ml_score: ModelScoreSchema.nullable().optional(),
  citations: z.array(CitationSchema),
  disclaimer: z.string(),
});
export type GroundedBrief = z.infer<typeof GroundedBriefSchema>;
