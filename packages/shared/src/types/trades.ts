import { z } from 'zod';

export const TradeRequestSchema = z.object({
  asset_code: z.string().min(1).max(20),
  asset_type: z.string().min(1).max(20),
  action: z.enum(['BUY', 'SELL']),
  quantity: z.string().refine((v) => Number(v) > 0, {
    message: 'Miktar pozitif bir sayı olmalıdır',
  }),
  price: z.string().refine((v) => Number(v) > 0, {
    message: 'Fiyat pozitif bir sayı olmalıdır',
  }),
  notes: z.string().max(500).default(''),
  timestamp: z.string().optional(),
});

export type TradeRequest = z.infer<typeof TradeRequestSchema>;

export const TradeLogItemSchema = z
  .object({
    id: z.string().optional(),
    trade_date: z.string(),
    settlement_date: z.string().optional(),
    symbol: z.string().optional(),
    asset_code: z.string().optional(),
    action: z.enum(['BUY', 'SELL']).or(z.string()),
    quantity: z.number().or(z.string()),
    price: z.number().or(z.string()),
    total_value: z.number().or(z.string()).optional(),
    stopaj: z.number().or(z.string()).optional(),
    commission: z.number().or(z.string()).optional(),
    reason: z.string().optional(),
  })
  .catchall(z.any());

export type TradeLogItem = z.infer<typeof TradeLogItemSchema>;
