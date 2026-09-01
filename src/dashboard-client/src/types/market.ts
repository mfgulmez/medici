import { z } from 'zod';

export const MarketResponseSchema = z
  .object({
    prices: z.record(z.string(), z.string().or(z.number())).optional(),
    policy_rate: z.string().or(z.number()).optional(),
    last_updated: z.string().optional(),
    currencies: z.record(z.string(), z.string().or(z.number())).optional(),
    gold: z.string().or(z.number()).optional(),
    funds: z.record(z.string(), z.any()).optional(),
    ipos: z.array(z.any()).optional(),
    bist: z.record(z.string(), z.any()).optional(),
  })
  .catchall(z.any());

export type MarketData = z.infer<typeof MarketResponseSchema>;

export const PriceHistoryPointSchema = z.object({
  date: z.string(),
  price: z.number(),
  volume: z.number().optional(),
});

export type PriceHistoryPoint = z.infer<typeof PriceHistoryPointSchema>;
