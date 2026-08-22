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
  use_kelly: z.boolean().default(true),
  use_atr: z.boolean().default(true),
  run_walk_forward: z.boolean().default(false),
  run_monte_carlo: z.boolean().default(false),
  accrue_cash_yield: z.boolean().default(false),
  cash_yield_rate: z.preprocess(
    (val) => (val === '' || val === null || val === undefined || isNaN(Number(val)) ? 0.40 : Number(val)),
    z.number().min(0).max(1)
  ),
  inflation_annual_rate: z.preprocess(
    (val) => (val === '' || val === null || val === undefined || isNaN(Number(val)) ? 0.50 : Number(val)),
    z.number().min(0).max(1)
  ),
  rsi_oversold: z.number().min(5).max(50).optional().nullable(),
  dip_buy_atr_multiplier: z.number().min(0.5).max(10).optional().nullable(),
  profit_take_atr_multiplier: z.number().min(0.5).max(10).optional().nullable(),
  source_optimization_id: z.string().optional().nullable(),
  label: z.string().max(50).optional().nullable(),
  optimization_type: z.string().default('strategy_params'),
  method: z.string().default('grid'),
  objective: z.string().default('sharpe'),
  max_evals: z.number().min(1).max(500).default(25),
  rsi_oversold_range: z.string().default('20,25,30,35'),
  dip_buy_atr_range: z.string().default('1.5,2.0,2.5,3.0'),
  profit_take_atr_range: z.string().default('2.5,3.0,3.5,4.0')
}).refine(data => new Date(data.start_date) < new Date(data.end_date), {
  message: "Start date must be before end date",
  path: ["start_date"]
});

export function BacktestForm({ mode, onSubmit, isLoading, externalParams, onProFeatureClick: _onProFeatureClick }) {
  const [showAdvanced, setShowAdvanced] = React.useState(false);
  const [isUniverseExpanded, setIsUniverseExpanded] = React.useState(false);
  const [universes, setUniverses] = React.useState([]);

  React.useEffect(() => {
    async function fetchUniverses() {
      try {
        const res = await api.get('/market/universes');
        if (Array.isArray(res)) {
          setUniverses(res);
        }
      } catch (err) {
        console.error("Failed to load universes:", err);
      }
    }
    fetchUniverses();
  }, []);

  const { register, handleSubmit, control, watch, setValue, formState: { errors } } = useForm({
    resolver: zodResolver(backtestSchema),
    defaultValues: {
      label: '',
      start_date: '2023-01-01',
      end_date: new Date().toISOString().split('T')[0],
      initial_capital: 100000,
      funds_to_trade: [
        { value: 'MAC', label: 'MAC' },
        { value: 'TCD', label: 'TCD' }
      ],
      use_kelly: true,
      use_atr: true,
      run_walk_forward: false,
      run_monte_carlo: false,
      accrue_cash_yield: false,
      cash_yield_rate: 0.40,
      inflation_annual_rate: 0.50,
      rsi_oversold: 30,
      dip_buy_atr_multiplier: 2.0,
      profit_take_atr_multiplier: 3.0,
      source_optimization_id: null,
      optimization_type: 'strategy_params',
      method: 'grid',
      objective: 'sharpe',
      max_evals: 25,
      rsi_oversold_range: '20,25,30,35',
      dip_buy_atr_range: '1.5,2.0,2.5,3.0',
      profit_take_atr_range: '2.5,3.0,3.5,4.0'
    }
  });

  const watchedFunds = watch("funds_to_trade") || [];

  const dynamicDefaultOptions = React.useMemo(() => {
    if (!universes || universes.length === 0) return [];
    return universes.map((u) => ({
      label: `${u.name} (${u.asset_count})`,
      options: u.assets.map((sym) => ({ value: sym, label: sym }))
    }));
  }, [universes]);

  const handleSelectUniverse = (u) => {
    setValue(
      'funds_to_trade',
      u.assets.map(sym => ({ value: sym, label: sym })),
      { shouldValidate: true, shouldDirty: true }
    );
  };



  // Hydrate form when externalParams (from optimizer candidate) are passed
  React.useEffect(() => {
    if (externalParams) {
      if (externalParams.rsi_oversold !== undefined) {
        setValue('rsi_oversold', Number(externalParams.rsi_oversold));
      }
      if (externalParams.dip_buy_atr_multiplier !== undefined) {
        setValue('dip_buy_atr_multiplier', Number(externalParams.dip_buy_atr_multiplier));
      }
      if (externalParams.profit_take_atr_multiplier !== undefined) {
        setValue('profit_take_atr_multiplier', Number(externalParams.profit_take_atr_multiplier));
      }
      if (externalParams.source_optimization_id) {
        setValue('source_optimization_id', externalParams.source_optimization_id);
      }
      setShowAdvanced(true);
    }
  }, [externalParams, setValue]);

  const loadOptions = async (inputValue) => {
    try {
      const results = await api.get(`/market/search?q=${encodeURIComponent(inputValue)}`);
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
      cash_yield_rate: data.cash_yield_rate !== undefined && data.cash_yield_rate !== null && !isNaN(Number(data.cash_yield_rate)) ? Number(data.cash_yield_rate) : 0.40,
      inflation_annual_rate: data.inflation_annual_rate !== undefined && data.inflation_annual_rate !== null && !isNaN(Number(data.inflation_annual_rate)) ? Number(data.inflation_annual_rate) : 0.50,
      use_dynamic_inflation: true,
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
  const current_method = watch("method");

  return (
    <form onSubmit={handleSubmit(handleFormSubmit)} className="space-y-4">
      <div className="space-y-3">
        <div>
          <label htmlFor="label_input" className="block text-xs text-[var(--color-text-secondary)] uppercase tracking-wider mb-1">
            Kayıt İsmi / Etiket (Opsiyonel)
          </label>
          <input
            id="label_input"
            type="text"
            placeholder={mode === 'optimize' ? "Örn: 2024-Q1 Agresif Grid" : "Örn: BIST-30 Kelly Modeli"}
            {...register("label")}
            className="w-full bg-black/20 border border-white/5 rounded-md px-3 py-2 text-sm text-[var(--color-text-main)] focus:outline-none focus:border-[var(--color-primary)] placeholder:text-gray-600"
          />
        </div>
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
          <div className="flex justify-between items-center mb-1.5">
            <div className="flex items-center gap-2">
              <label className="block text-xs text-[var(--color-text-secondary)] uppercase tracking-wider" htmlFor="funds_to_trade_input">
                Varlık Havuzu
              </label>
              {watchedFunds.length > 0 && (
                <span className="text-[10px] bg-[var(--color-primary)]/20 text-[var(--color-primary)] border border-[var(--color-primary)]/30 px-1.5 py-0.5 rounded font-mono font-semibold">
                  {watchedFunds.length} seçili
                </span>
              )}
            </div>
            <div className="flex items-center gap-2">
              {watchedFunds.length > 4 && (
                <button
                  type="button"
                  onClick={() => setIsUniverseExpanded(!isUniverseExpanded)}
                  className="text-[11px] text-[var(--color-primary)] hover:underline flex items-center gap-0.5 cursor-pointer font-medium"
                >
                  {isUniverseExpanded ? '▲ Daralt' : '▼ Tümünü Gör'}
                </button>
              )}
              {watchedFunds.length > 0 && (
                <button
                  type="button"
                  onClick={() => setValue('funds_to_trade', [], { shouldValidate: true })}
                  className="text-[11px] text-[var(--color-danger)] hover:underline cursor-pointer ml-1"
                >
                  Temizle
                </button>
              )}
            </div>
          </div>

          {universes.length > 0 && (
            <div className="flex flex-wrap gap-1.5 mb-2.5">
              {universes.map((u) => {
                const isSelected =
                  u.assets.length === watchedFunds.length &&
                  u.assets.every(sym => watchedFunds.some(f => f.value === sym));
                return (
                  <button
                    key={u.id}
                    type="button"
                    onClick={() => handleSelectUniverse(u)}
                    className={`text-[11px] px-2 py-1 rounded transition-colors flex items-center gap-1 cursor-pointer border ${
                      isSelected
                        ? 'bg-[var(--color-primary)] text-white border-[var(--color-primary)] font-semibold shadow-sm'
                        : 'bg-white/5 hover:bg-white/10 text-[var(--color-text-secondary)] hover:text-white border-white/10'
                    }`}
                    title={u.description}
                  >
                    <span>🎯</span>
                    <span>{u.name}</span>
                    <span className={`text-[10px] font-mono ${isSelected ? 'text-white/80' : 'text-gray-500'}`}>({u.asset_count})</span>
                  </button>
                );
              })}
            </div>
          )}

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
                defaultOptions={dynamicDefaultOptions}
                loadOptions={loadOptions}
                className="text-sm"
                classNamePrefix="select"
                placeholder="Varlık veya fon ara / ekle..."
                styles={{
                  control: (base) => ({
                    ...base,
                    backgroundColor: 'rgba(0,0,0,0.25)',
                    borderColor: 'rgba(255,255,255,0.08)',
                    minHeight: '38px',
                    borderRadius: '6px',
                    color: 'var(--color-text-main)',
                  }),
                  valueContainer: (base) => ({
                    ...base,
                    maxHeight: isUniverseExpanded ? '240px' : '76px',
                    overflowY: 'auto',
                    padding: '2px 4px',
                    display: 'flex',
                    flexWrap: 'wrap',
                    gap: '2px',
                  }),
                  menu: (base) => ({
                    ...base,
                    backgroundColor: 'var(--color-bg-color)',
                    borderColor: 'rgba(255,255,255,0.1)',
                    color: 'var(--color-text-main)',
                    zIndex: 50,
                  }),
                  groupHeading: (base) => ({
                    ...base,
                    color: 'var(--color-text-secondary)',
                    fontSize: '11px',
                    fontWeight: '700',
                    textTransform: 'uppercase',
                    letterSpacing: '0.05em',
                  }),
                  option: (base, state) => ({
                    ...base,
                    backgroundColor: state.isFocused ? 'var(--color-primary)' : 'transparent',
                    color: state.isFocused ? '#fff' : 'var(--color-text-main)',
                    cursor: 'pointer',
                    fontSize: '13px',
                  }),
                  multiValue: (base) => ({
                    ...base,
                    backgroundColor: 'rgba(59, 130, 246, 0.25)',
                    border: '1px solid rgba(59, 130, 246, 0.4)',
                    borderRadius: '4px',
                    margin: '1px',
                  }),
                  multiValueLabel: (base) => ({
                    ...base,
                    color: '#fff',
                    fontSize: '11px',
                    fontWeight: '600',
                    padding: '1px 5px',
                  }),
                  multiValueRemove: (base) => ({
                    ...base,
                    color: 'rgba(255,255,255,0.7)',
                    cursor: 'pointer',
                    ':hover': {
                      backgroundColor: 'rgba(239, 68, 68, 0.5)',
                      color: '#fff',
                    },
                  }),
                  input: (base) => ({
                    ...base,
                    color: 'var(--color-text-main)',
                  }),
                }}
              />
            )}
          />
          {errors.funds_to_trade && <span id="funds_to_trade_error" role="alert" className="text-[var(--color-danger)] text-xs">{errors.funds_to_trade.message}</span>}
        </div>

        
        {mode === 'backtest' ? (
          <div className="pt-2 space-y-3 border-t border-white/5">
            <div className="space-y-2">
              <label htmlFor="use_kelly_input" className="flex items-center gap-2 text-sm text-[var(--color-text-main)] cursor-pointer">
                <input id="use_kelly_input" type="checkbox" {...register("use_kelly")} className="accent-[var(--color-primary)]" /> Use Kelly Criterion
              </label>
              <label htmlFor="use_atr_input" className="flex items-center gap-2 text-sm text-[var(--color-text-main)] cursor-pointer">
                <input id="use_atr_input" type="checkbox" {...register("use_atr")} className="accent-[var(--color-primary)]" /> Use ATR Risk Mgmt
              </label>
              <label htmlFor="run_walk_forward_input" className="flex items-center justify-between text-sm text-[var(--color-text-main)] cursor-pointer">
                <span className="flex items-center gap-2">
                  <input id="run_walk_forward_input" type="checkbox" {...register("run_walk_forward")} className="accent-[var(--color-primary)]" /> Walk Forward Opt.
                </span>
                <span className="text-[10px] uppercase font-bold tracking-wider px-1.5 py-0.5 rounded bg-[var(--color-primary)]/20 text-[var(--color-primary)] border border-[var(--color-primary)]/30">PRO</span>
              </label>
              <label htmlFor="run_monte_carlo_input" className="flex items-center justify-between text-sm text-[var(--color-text-main)] cursor-pointer">
                <span className="flex items-center gap-2">
                  <input id="run_monte_carlo_input" type="checkbox" {...register("run_monte_carlo")} className="accent-[var(--color-primary)]" /> Monte Carlo Sim.
                </span>
                <span className="text-[10px] uppercase font-bold tracking-wider px-1.5 py-0.5 rounded bg-[var(--color-primary)]/20 text-[var(--color-primary)] border border-[var(--color-primary)]/30">PRO</span>
              </label>
              <div className="space-y-1">
                <label htmlFor="accrue_cash_yield_input" className="flex items-center gap-2 text-sm text-[var(--color-text-main)] cursor-pointer">
                  <input id="accrue_cash_yield_input" type="checkbox" {...register("accrue_cash_yield")} className="accent-[var(--color-primary)]" /> Nakit Getiri Ekle (Repo / PPF Nemalandırma)
                </label>
                <p className="text-[11px] text-[var(--color-text-secondary)] pl-5">
                  Boşta kalan nakdin gecelik repo veya para piyasası fonunda (PPF) nemalanmasını simüle eder. Saf sinyal getirisini (Pure Alpha) ölçmek için kapalı tutunuz.
                </p>
              </div>
            </div>

            {/* Advanced Strategy Parameters Accordion */}
            <div className="border border-white/5 rounded-md overflow-hidden bg-black/20">
              <button
                type="button"
                onClick={() => setShowAdvanced(!showAdvanced)}
                className="w-full px-3 py-2 text-xs font-semibold text-[var(--color-text-secondary)] hover:text-white flex justify-between items-center transition-colors bg-white/5"
              >
                <span>⚙️ Gelişmiş Strateji Parametreleri</span>
                <span>{showAdvanced ? '▲' : '▼'}</span>
              </button>

              {showAdvanced && (
                <div className="p-3 space-y-3 border-t border-white/5">
                  {watch("source_optimization_id") && (
                    <div className="p-2 rounded bg-[var(--color-warning)]/10 border border-[var(--color-warning)]/30 text-xs flex justify-between items-center">
                      <span className="text-[var(--color-warning)] font-medium truncate">
                        ⚡ Optimizasyon: {watch("source_optimization_id").slice(0, 20)}...
                      </span>
                      <button
                        type="button"
                        onClick={() => setValue("source_optimization_id", null)}
                        className="text-[10px] text-gray-400 hover:text-white ml-2 underline"
                      >
                        Sıfırla
                      </button>
                    </div>
                  )}

                  <div>
                    <label htmlFor="rsi_oversold_input" className="block text-xs text-[var(--color-text-secondary)] mb-1">RSI Oversold (Alım Eşiği)</label>
                    <input
                      id="rsi_oversold_input"
                      type="number"
                      placeholder="30"
                      {...register("rsi_oversold", { valueAsNumber: true })}
                      className="w-full bg-black/30 border border-white/10 rounded px-2.5 py-1.5 text-xs text-[var(--color-text-main)] focus:outline-none focus:border-[var(--color-primary)]"
                    />
                  </div>

                  <div>
                    <label htmlFor="dip_buy_atr_input" className="block text-xs text-[var(--color-text-secondary)] mb-1">Dip-Buy ATR Çarpanı</label>
                    <input
                      id="dip_buy_atr_input"
                      type="number"
                      step="0.1"
                      placeholder="2.0"
                      {...register("dip_buy_atr_multiplier", { valueAsNumber: true })}
                      className="w-full bg-black/30 border border-white/10 rounded px-2.5 py-1.5 text-xs text-[var(--color-text-main)] focus:outline-none focus:border-[var(--color-primary)]"
                    />
                  </div>

                  <div>
                    <label htmlFor="profit_take_atr_input" className="block text-xs text-[var(--color-text-secondary)] mb-1">Kar Al ATR Çarpanı</label>
                    <input
                      id="profit_take_atr_input"
                      type="number"
                      step="0.1"
                      placeholder="3.0"
                      {...register("profit_take_atr_multiplier", { valueAsNumber: true })}
                      className="w-full bg-black/30 border border-white/10 rounded px-2.5 py-1.5 text-xs text-[var(--color-text-main)] focus:outline-none focus:border-[var(--color-primary)]"
                    />
                  </div>
                </div>
              )}
            </div>
          </div>
        ) : (
          <div className="pt-2 space-y-3 border-t border-white/5">
            <div>
              <label htmlFor="optimization_type_input" className="block text-xs text-[var(--color-text-secondary)] uppercase tracking-wider mb-1">
                Optimizasyon Türü
              </label>
              <select
                id="optimization_type_input"
                {...register("optimization_type")}
                className="w-full bg-black/20 border border-white/5 rounded-md px-3 py-2 text-sm text-[var(--color-text-main)]"
              >
                <option value="strategy_params">Strateji Sinyal Parametreleri (Grid/Bayesian)</option>
                <option value="portfolio_weights">Portföy Ağırlık Optimizasyonu (Hierarchical Risk Parity - HRP)</option>
              </select>
            </div>
            {watch("optimization_type") !== "portfolio_weights" && (
              <div>
                <div className="flex justify-between items-center mb-1">
                  <label htmlFor="method_input" className="block text-xs text-[var(--color-text-secondary)] uppercase tracking-wider">Search Method</label>
                  {current_method === 'bayesian' && (
                    <span className="text-[10px] uppercase font-bold tracking-wider px-1.5 py-0.5 rounded bg-[var(--color-primary)]/20 text-[var(--color-primary)] border border-[var(--color-primary)]/30">PRO</span>
                  )}
                </div>
                <select id="method_input" {...register("method")} className="w-full bg-black/20 border border-white/5 rounded-md px-3 py-2 text-sm text-[var(--color-text-main)]">
                  <option value="grid">Grid Search (Standart)</option>
                  <option value="random">Random Search</option>
                  <option value="bayesian">Bayesian Optimization (Optuna) [PRO]</option>
                  <option value="walk_forward">Walk-Forward Optimization</option>
                </select>
              </div>
            )}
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
            {watch("optimization_type") !== "portfolio_weights" && (
              <>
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
              </>
            )}
          </div>
        )}

      </div>
      
      <Button type="submit" variant={mode === 'optimize' ? 'warning' : 'primary'} className="w-full" disabled={isLoading}>
        {isLoading ? 'Running...' : mode === 'optimize' ? 'Run Optimizer' : 'Run Backtest'}
      </Button>
    </form>
  );
}
