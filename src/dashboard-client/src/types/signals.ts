import { z } from 'zod';

export const SignalSchema = z.object({
  id: z.string(),
  signal_type: z.string(),
  asset_code: z.string(),
  action: z.enum(['BUY', 'SELL', 'HOLD']).or(z.string()),
  confidence: z.number().min(0).max(100),
  message: z.string(),
  created_at: z.string(),
  is_active: z.boolean(),
  details: z.record(z.string(), z.any()).nullable().optional(),
});

export type Signal = z.infer<typeof SignalSchema>;

export const SignalListResponseSchema = z.array(SignalSchema);
export type SignalListResponse = z.infer<typeof SignalListResponseSchema>;
