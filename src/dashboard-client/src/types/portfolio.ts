import { z } from 'zod';

export const HoldingItemSchema = z
  .object({
    asset_code: z.string(),
    asset_type: z.string(),
    quantity: z.string().or(z.number()),
    cost_basis: z.string().or(z.number()),
    current_price: z.string().or(z.number()),
    current_value: z.string().or(z.number()),
    pnl: z.string().or(z.number()),
    pnl_pct: z.number().or(z.string()),
    weight: z.number().optional(),
    net_pnl: z.string().default('0'),
    net_pnl_pct: z.number().default(0.0),
    buy_valor_days: z.number().optional(),
    sell_valor_days: z.number().optional(),
    stopaj_rate: z.number().optional(),
  })
  .catchall(z.any());

export type HoldingItem = z.infer<typeof HoldingItemSchema>;
export type Holding = HoldingItem;

export const PendingSettlementSchema = z
  .object({
    asset_code: z.string().optional(),
    amount: z.string().optional(),
    settlement_date: z.string().optional(),
    valor_date: z.string().optional(),
  })
  .catchall(z.any());

export type PendingSettlement = z.infer<typeof PendingSettlementSchema>;

export const PortfolioResponseSchema = z.object({
  total_value: z.string(),
  total_cost: z.string(),
  total_return: z.string(),
  total_return_pct: z.number(),
  holdings: z.array(HoldingItemSchema),
  allocation: z.record(z.string(), z.number()),
  cash_balance: z.string().default('0'),
  pending_cash: z.string().default('0'),
  pending_settlements: z.array(PendingSettlementSchema).default([]),
});

export type PortfolioData = z.infer<typeof PortfolioResponseSchema>;
