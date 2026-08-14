import React from 'react';
import { useForm, Controller } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import AsyncCreatableSelect from 'react-select/async-creatable';
import { Button } from '../ui/Button';
import api from '../../services/api';

const backtestSchema = z.object({
  start_date: z.string().min(1, "Start date is required"),
  end_date: z.string().min(1, "End date is required"),
  initial_capital: z.number().min(1, "Initial capital must be greater than 0"),
  funds_to_trade: z.array(z.object({
    value: z.string(),
    label: z.string()
  })).min(1, "Select at least one fund"),
  use_kelly: z.boolean(),
  use_atr: z.boolean(),
  run_walk_forward: z.boolean(),
  run_monte_carlo: z.boolean(),
  accrue_cash_yield: z.boolean(),
  cash_yield_rate: z.number().min(0).max(1),
  inflation_annual_rate: z.number().min(0).max(1),
  method: z.string(),
  objective: z.string(),
  max_evals: z.number().min(1).max(500),
  rsi_oversold_range: z.string(),
  dip_buy_atr_range: z.string(),
  profit_take_atr_range: z.string()
}).refine(data => new Date(data.start_date) < new Date(data.end_date), {
  message: "Start date must be before end date",
  path: ["start_date"]
});

export function BacktestForm({ mode, onSubmit, isLoading }) {
  const { register, handleSubmit, control, watch, formState: { errors } } = useForm({
    resolver: zodResolver(backtestSchema),
    defaultValues: {
      start_date: '2023-01-01',
      end_date: new Date().toISOString().split('T')[0],
      initial_capital: 100000,
      funds_to_trade: [
        { value: 'MAC', label: 'MAC - Marmara Capital' },
        { value: 'TCD', label: 'TCD - Tacirler Portföy' }
      ],
      use_kelly: true,
      use_atr: true,
      run_walk_forward: false,
      run_monte_carlo: false,
      accrue_cash_yield: true,
      cash_yield_rate: 0.40,
      inflation_annual_rate: 0.50,
      method: 'grid',
      objective: 'sharpe',
      max_evals: 25,
      rsi_oversold_range: '20,25,30,35',
      dip_buy_atr_range: '1.5,2.0,2.5,3.0',
      profit_take_atr_range: '2.5,3.0,3.5,4.0'
    }
  });

  const loadOptions = async (inputValue) => {
    try {
      const results = await api.get(`/market/search?q=${inputValue}`);
      return results || [];
    } catch (err) {
      console.error("Search failed:", err);
      return [];
    }
  };

  const handleFormSubmit = (data) => {
    // Transform data for API
    const config = {
      ...data,
      funds_to_trade: data.funds_to_trade.map(f => f.value).filter(Boolean),
    };

    if (mode === 'optimize') {
      config.rsi_oversold_range = data.rsi_oversold_range.split(',').map(Number).filter(n => !isNaN(n));
      config.dip_buy_atr_range = data.dip_buy_atr_range.split(',').map(Number).filter(n => !isNaN(n));
      config.profit_take_atr_range = data.profit_take_atr_range.split(',').map(Number).filter(n => !isNaN(n));
      config.top_n = 5;
    }

    onSubmit(config);
  };

  const end_date = watch("end_date");
  const start_date = watch("start_date");

  return (
    <form onSubmit={handleSubmit(handleFormSubmit)} className="space-y-4">
      <div className="space-y-3">
        <div>
          <label htmlFor="start_date_input" className="block text-xs text-[var(--color-text-secondary)] uppercase tracking-wider mb-1">Start Date</label>
          <input id="start_date_input" 
            type="date" 
            max={end_date} 
            {...register("start_date")} 
            aria-invalid={!!errors.start_date}
            aria-describedby={errors.start_date ? "start_date_error" : undefined}
            className="w-full bg-black/20 border border-white/5 rounded-md px-3 py-2 text-sm text-[var(--color-text-main)] focus:outline-none focus:border-[var(--color-primary)]" 
          />
          {errors.start_date && <span id="start_date_error" role="alert" className="text-[var(--color-danger)] text-xs">{errors.start_date.message}</span>}
        </div>
        <div>
          <label htmlFor="end_date_input" className="block text-xs text-[var(--color-text-secondary)] uppercase tracking-wider mb-1">End Date</label>
          <input id="end_date_input" 
            type="date" 
            min={start_date} 
            {...register("end_date")} 
            aria-invalid={!!errors.end_date}
            aria-describedby={errors.end_date ? "end_date_error" : undefined}
            className="w-full bg-black/20 border border-white/5 rounded-md px-3 py-2 text-sm text-[var(--color-text-main)] focus:outline-none focus:border-[var(--color-primary)]" 
          />
          {errors.end_date && <span id="end_date_error" role="alert" className="text-[var(--color-danger)] text-xs">{errors.end_date.message}</span>}
        </div>
        <div>
          <label htmlFor="initial_capital_input" className="block text-xs text-[var(--color-text-secondary)] uppercase tracking-wider mb-1">Initial Capital (₺)</label>
          <input 
            id="initial_capital_input"
            type="number" 
            {...register("initial_capital", { valueAsNumber: true })} 
            aria-invalid={!!errors.initial_capital}
            aria-describedby={errors.initial_capital ? "initial_capital_error" : undefined}
            className="w-full bg-black/20 border border-white/5 rounded-md px-3 py-2 text-sm text-[var(--color-text-main)] focus:outline-none focus:border-[var(--color-primary)]" 
          />
          {errors.initial_capital && <span id="initial_capital_error" role="alert" className="text-[var(--color-danger)] text-xs">{errors.initial_capital.message}</span>}
        </div>
        <div>
          <label className="block text-xs text-[var(--color-text-secondary)] uppercase tracking-wider mb-1" htmlFor="funds_to_trade_input">Funds</label>
          <Controller
            name="funds_to_trade"
            control={control}
            render={({ field }) => (
              <AsyncCreatableSelect
                {...field}
                isMulti
                inputId="funds_to_trade_input"
                aria-invalid={!!errors.funds_to_trade}
                aria-describedby={errors.funds_to_trade ? "funds_to_trade_error" : undefined}
                cacheOptions
                defaultOptions={[
                  {
                    label: 'Commodities & FX',
                    options: [
                      { value: 'GLD', label: 'GLD - Gram Gold (TRY)' },
                      { value: 'USD', label: 'USD - US Dollar (TRY)' },
                      { value: 'EUR', label: 'EUR - Euro (TRY)' }
                    ]
                  },
                  {
                    label: 'BIST Equities (Popular)',
                    options: [
                      { value: 'THYAO', label: 'THYAO - Türk Hava Yolları' },
                      { value: 'TUPRS', label: 'TUPRS - Tüpraş' },
                      { value: 'GARAN', label: 'GARAN - Garanti BBVA' },
                      { value: 'FROTO', label: 'FROTO - Ford Otosan' },
                      { value: 'KCHOL', label: 'KCHOL - Koç Holding' }
                    ]
                  },
                  {
                    label: 'TEFAS Funds',
                    options: [
                      { value: 'MAC', label: 'MAC - Marmara Capital' },
                      { value: 'TCD', label: 'TCD - Tacirler Portföy' },
                      { value: 'TIE', label: 'TIE - İş Portföy' },
                      { value: 'YAS', label: 'YAS - Yapı Kredi Portföy' },
                      { value: 'IPB', label: 'IPB - İstanbul Portföy' },
                      { value: 'TIV', label: 'TIV - İş Portföy Para Piyasası' },
                      { value: 'TI3', label: 'TI3 - İş Portföy İş Bankası İştirakleri' }
                    ]
                  }
                ]}
                loadOptions={loadOptions}
                className="text-sm"
                classNamePrefix="select"
                placeholder="Type to search funds, stocks..."
                styles={{
                  control: (base) => ({
                    ...base,
                    backgroundColor: 'rgba(0,0,0,0.2)',
                    borderColor: 'rgba(255,255,255,0.05)',
                    color: 'var(--color-text-main)',
                  }),
                  menu: (base) => ({
                    ...base,
                    backgroundColor: 'var(--color-bg-color)',
                    color: 'var(--color-text-main)'
                  }),
                  option: (base, state) => ({
                    ...base,
                    backgroundColor: state.isFocused ? 'var(--color-primary)' : 'transparent',
                    color: state.isFocused ? '#fff' : 'var(--color-text-main)',
                    cursor: 'pointer'
                  }),
                  multiValue: (base) => ({
                    ...base,
                    backgroundColor: 'var(--color-primary)',
                  }),
                  multiValueLabel: (base) => ({
                    ...base,
                    color: '#fff',
                  }),
                  multiValueRemove: (base) => ({
                    ...base,
                    color: '#fff',
                    ':hover': {
                      backgroundColor: 'rgba(0,0,0,0.2)',
                      color: '#fff',
                    },
                  }),
                  input: (base) => ({
                    ...base,
                    color: 'var(--color-text-main)',
                  })
                }}
              />
            )}
          />
          {errors.funds_to_trade && <span id="funds_to_trade_error" role="alert" className="text-[var(--color-danger)] text-xs">{errors.funds_to_trade.message}</span>}
        </div>
        
        {mode === 'backtest' ? (
          <div className="pt-2 space-y-2 border-t border-white/5">
            <label htmlFor="use_kelly_input" className="flex items-center gap-2 text-sm text-[var(--color-text-main)] cursor-pointer">
              <input id="use_kelly_input" type="checkbox" {...register("use_kelly")} className="accent-[var(--color-primary)]" /> Use Kelly Criterion
            </label>
            <label htmlFor="use_atr_input" className="flex items-center gap-2 text-sm text-[var(--color-text-main)] cursor-pointer">
              <input id="use_atr_input" type="checkbox" {...register("use_atr")} className="accent-[var(--color-primary)]" /> Use ATR Risk Mgmt
            </label>
            <label htmlFor="run_walk_forward_input" className="flex items-center gap-2 text-sm text-[var(--color-text-main)] cursor-pointer">
              <input id="run_walk_forward_input" type="checkbox" {...register("run_walk_forward")} className="accent-[var(--color-primary)]" /> Walk Forward Opt.
            </label>
            <label htmlFor="run_monte_carlo_input" className="flex items-center gap-2 text-sm text-[var(--color-text-main)] cursor-pointer">
              <input id="run_monte_carlo_input" type="checkbox" {...register("run_monte_carlo")} className="accent-[var(--color-primary)]" /> Monte Carlo Sim.
            </label>
            <label htmlFor="accrue_cash_yield_input" className="flex items-center gap-2 text-sm text-[var(--color-text-main)] cursor-pointer">
              <input id="accrue_cash_yield_input" type="checkbox" {...register("accrue_cash_yield")} className="accent-[var(--color-primary)]" /> Accrue Cash Yield
            </label>
          </div>
        ) : (
          <div className="pt-2 space-y-3 border-t border-white/5">
            <div>
              <label htmlFor="method_input" className="block text-xs text-[var(--color-text-secondary)] uppercase tracking-wider mb-1">Search Method</label>
          <select id="method_input" {...register("method")} className="w-full bg-black/20 border border-white/5 rounded-md px-3 py-2 text-sm text-[var(--color-text-main)]">
                <option value="grid">Grid Search</option>
                <option value="random">Random Search</option>
                <option value="bayesian">Bayesian Optimization</option>
                <option value="walk_forward">Walk-Forward Optimization</option>
              </select>
            </div>
            <div>
              <label htmlFor="objective_input" className="block text-xs text-[var(--color-text-secondary)] uppercase tracking-wider mb-1">Objective</label>
          <select id="objective_input" {...register("objective")} className="w-full bg-black/20 border border-white/5 rounded-md px-3 py-2 text-sm text-[var(--color-text-main)]">
                <option value="sharpe">Sharpe Ratio</option>
                <option value="return">Total Return</option>
                <option value="sortino">Sortino Ratio</option>
                <option value="calmar">Calmar Ratio</option>
              </select>
            </div>
            <div>
              <label htmlFor="max_evals_input" className="block text-xs text-[var(--color-text-secondary)] uppercase tracking-wider mb-1">Max Evaluations</label>
              <input id="max_evals_input" aria-describedby="max_evals_error" type="number" {...register("max_evals", { valueAsNumber: true })} className="w-full bg-black/20 border border-white/5 rounded-md px-3 py-2 text-sm text-[var(--color-text-main)]" />
              {errors.max_evals && <span id="max_evals_error" role="alert" className="text-[var(--color-danger)] text-xs">{errors.max_evals.message}</span>}
            </div>
            <div className="flex flex-col">
              <label htmlFor="cash_yield_input" className="text-sm text-[var(--color-text-secondary)] mb-1">Cash Yield Rate (Annual)</label>
              <input id="cash_yield_input" type="number" step="0.01" {...register("cash_yield_rate", { valueAsNumber: true })} className="w-full bg-black/20 border border-white/5 rounded-md px-3 py-2 text-sm text-[var(--color-text-main)]" />
            </div>
            <div className="flex flex-col">
              <label htmlFor="inflation_rate_input" className="text-sm text-[var(--color-text-secondary)] mb-1">Inflation Rate (Annual)</label>
              <input id="inflation_rate_input" type="number" step="0.01" {...register("inflation_annual_rate", { valueAsNumber: true })} className="w-full bg-black/20 border border-white/5 rounded-md px-3 py-2 text-sm text-[var(--color-text-main)]" />
            </div>
            <div>
              <label htmlFor="rsi_oversold_range_input" className="block text-xs text-[var(--color-text-secondary)] uppercase tracking-wider mb-1">RSI Oversold Range</label>
          <input id="rsi_oversold_range_input" type="text" {...register("rsi_oversold_range")} placeholder="20,25,30" className="w-full bg-black/20 border border-white/5 rounded-md px-3 py-2 text-sm text-[var(--color-text-main)]" />
            </div>
            <div>
              <label htmlFor="dip_buy_atr_range_input" className="block text-xs text-[var(--color-text-secondary)] uppercase tracking-wider mb-1">Dip Buy ATR Range</label>
          <input id="dip_buy_atr_range_input" type="text" {...register("dip_buy_atr_range")} placeholder="1.5,2.0,2.5" className="w-full bg-black/20 border border-white/5 rounded-md px-3 py-2 text-sm text-[var(--color-text-main)]" />
            </div>
            <div>
              <label htmlFor="profit_take_atr_range_input" className="block text-xs text-[var(--color-text-secondary)] uppercase tracking-wider mb-1">Profit Take ATR Range</label>
          <input id="profit_take_atr_range_input" type="text" {...register("profit_take_atr_range")} placeholder="2.5,3.0,3.5" className="w-full bg-black/20 border border-white/5 rounded-md px-3 py-2 text-sm text-[var(--color-text-main)]" />
            </div>
          </div>
        )}
      </div>
      
      <Button type="submit" variant={mode === 'optimize' ? 'warning' : 'primary'} className="w-full" disabled={isLoading}>
        {isLoading ? 'Running...' : mode === 'optimize' ? 'Run Optimizer' : 'Run Backtest'}
      </Button>
    </form>
  );
}
