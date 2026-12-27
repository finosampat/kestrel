import { z } from "zod";

export const PaperAccountSchema = z.object({
  id: z.number(),
  name: z.string(),
  currency: z.string(),
  starting_cash: z.number(),
  cash_balance: z.number(),
  positions_value: z.number(),
  equity: z.number(),
  unrealized_pnl: z.number(),
  total_return_pct: z.number(),
  open_positions_count: z.number(),
  is_simulated: z.boolean(),
  disclaimer: z.string(),
});
export type PaperAccount = z.infer<typeof PaperAccountSchema>;

export const PaperPositionSchema = z.object({
  id: z.number(),
  account_id: z.number(),
  symbol: z.string(),
  name: z.string(),
  quantity: z.number(),
  avg_entry_price: z.number(),
  mark_price: z.number(),
  market_value: z.number(),
  unrealized_pnl: z.number(),
  unrealized_pnl_pct: z.number(),
  is_simulated: z.boolean(),
});
export type PaperPosition = z.infer<typeof PaperPositionSchema>;

export const PaperOrderSchema = z.object({
  id: z.number(),
  account_id: z.number(),
  symbol: z.string(),
  side: z.string(),
  order_type: z.string(),
  quantity: z.number(),
  limit_price: z.number().nullable(),
  status: z.string(),
  created_at: z.string(),
});
export type PaperOrder = z.infer<typeof PaperOrderSchema>;

export const SimulatedTradeSchema = z.object({
  id: z.number(),
  account_id: z.number().optional(),
  order_id: z.number().nullable(),
  symbol: z.string(),
  side: z.string(),
  quantity: z.number(),
  fill_price: z.number(),
  commission: z.number(),
  filled_at: z.string(),
});
export type SimulatedTrade = z.infer<typeof SimulatedTradeSchema>;

export const PaperOrderSubmitResponseSchema = z.object({
  order: PaperOrderSchema,
  trade: SimulatedTradeSchema.nullable(),
  account: PaperAccountSchema,
  is_simulated: z.boolean(),
  disclaimer: z.string(),
});

export const AuditLogItemSchema = z.object({
  id: z.number(),
  user_id: z.number().nullable(),
  action: z.string(),
  entity_type: z.string(),
  entity_id: z.string(),
  payload: z.record(z.string(), z.unknown()),
  created_at: z.string(),
});
export type AuditLogItem = z.infer<typeof AuditLogItemSchema>;
