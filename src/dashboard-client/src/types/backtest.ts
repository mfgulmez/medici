import { z } from 'zod';
import { TradeLogItemSchema } from './trades';

export const BacktestRequestSchema = z.object({
  start_date: z.string(),
  end_date: z.string(),
  initial_capital: z.number().positive().default(100000),
  symbols: z.array(z.string()).min(1),
  strategy: z.string().default('default'),
  accrue_cash_yield: z.boolean().default(false),
  parameters: z.record(z.string(), z.any()).default({}),
});

export type BacktestRequest = z.infer<typeof BacktestRequestSchema>;

export const BacktestResultSchema = z
  .object({
    total_return: z.number().optional(),
    total_return_pct: z.number().optional(),
    annualized_return_pct: z.number().optional(),
    pure_trading_return_pct: z.number().optional(),
    cash_yield_return_pct: z.number().optional(),
    sharpe_ratio: z.number().optional(),
    pure_trading_sharpe: z.number().optional(),
    max_drawdown_pct: z.number().optional(),
    win_rate_pct: z.number().optional(),
    total_trades: z.number().optional(),
    total_stopaj_paid: z.number().optional(),
    total_commissions_paid: z.number().optional(),
    tax_drag_pct: z.number().optional(),
    equity_curve: z.array(z.object({ date: z.string(), equity: z.number() })).optional(),
    trade_log: z.array(TradeLogItemSchema).optional(),
    monthly_returns: z.record(z.string(), z.record(z.string(), z.number())).optional(),
  })
  .catchall(z.any());

export type BacktestResult = z.infer<typeof BacktestResultSchema>;
