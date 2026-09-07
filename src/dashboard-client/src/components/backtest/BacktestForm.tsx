import React from 'react';
import { useForm, Controller } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import AsyncCreatableSelect from 'react-select/async-creatable';
import { Button } from '../ui/Button';
import { tokenizedSelectStyles } from '../ui/Select';
import api from '../../services/api';
import { useMarketOverview } from '../../hooks/useDashboardData';

const backtestSchema = z
  .object({
    start_date: z.string().min(1, 'Start date is required'),
    end_date: z.string().min(1, 'End date is required'),
    initial_capital: z.number().min(1, 'Initial capital must be greater than 0'),
    funds_to_trade: z
      .array(
        z.object({
          value: z.string(),
          label: z.string(),
        })
      )
      .min(1, 'Select at least one fund'),
    use_kelly: z.boolean().default(true),
    use_atr: z.boolean().default(true),
    run_walk_forward: z.boolean().default(false),
    run_monte_carlo: z.boolean().default(false),
    accrue_cash_yield: z.boolean().default(false),
    risk_free_rate: z.preprocess(
      (val) =>
        val === '' || val === null || val === undefined || isNaN(Number(val)) ? 50.0 : Number(val),
      z.number().min(0).max(100)
    ),
    cash_yield_rate: z.preprocess(
      (val) =>
        val === '' || val === null || val === undefined || isNaN(Number(val)) ? 0.4 : Number(val),
      z.number().min(0).max(100)
    ),
    inflation_annual_rate: z.preprocess(
      (val) =>
        val === '' || val === null || val === undefined || isNaN(Number(val)) ? 0.5 : Number(val),
      z.number().min(0).max(100)
    ),
    enable_trend_filter: z.boolean().default(true),
    sma_short: z.number().min(5).max(100).optional().nullable(),
    sma_long: z.number().min(20).max(300).optional().nullable(),
    profit_take_ratio: z.number().min(0.1).max(1.0).default(0.5),
    enable_trailing_stop: z.boolean().default(true),
    trailing_stop_atr_multiplier: z.number().min(1.0).max(6.0).default(2.5),
    cooldown_days: z.number().min(0).max(30).default(3),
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
    profit_take_atr_range: z.string().default('2.5,3.0,3.5,4.0'),
    sma_short_range: z.string().default('20,50,100'),
    sma_long_range: z.string().default('100,150,200'),
    profit_take_ratio_range: z.string().default('0.25,0.50,0.75,1.0'),
    cooldown_days_range: z.string().default('1,3,5,10'),
    trailing_stop_atr_range: z.string().default('1.5,2.0,2.5,3.0'),
  })
  .refine((data) => new Date(data.start_date) < new Date(data.end_date), {
    message: 'Start date must be before end date',
    path: ['start_date'],
  })
  .refine(
    (data) =>
      !data.enable_trend_filter ||
      data.sma_short === null ||
      data.sma_short === undefined ||
      data.sma_long === null ||
      data.sma_long === undefined ||
      Number(data.sma_short) < Number(data.sma_long),
    {
      message: 'Hızlı SMA periyodu yavaş SMA periyodundan küçük olmalıdır.',
      path: ['sma_short'],
    }
  );

export interface BacktestFormProps {
  mode: 'backtest' | 'optimize' | 'compare' | string;
  onSubmit: (config: any) => void | Promise<void>;
  isLoading?: boolean;
  externalParams?: any;
  onProFeatureClick?: () => void;
}

export function BacktestForm({
  mode,
  onSubmit,
  isLoading = false,
  externalParams,
  onProFeatureClick: _onProFeatureClick,
}: BacktestFormProps) {
  const [showAdvanced, setShowAdvanced] = React.useState(false);
  const [isUniverseExpanded, setIsUniverseExpanded] = React.useState(false);
  const [universes, setUniverses] = React.useState<any[]>([]);
  const { data: marketData } = useMarketOverview();

  React.useEffect(() => {
    async function fetchUniverses() {
      try {
        const res = await api.get('/market/universes');
        if (Array.isArray(res)) {
          setUniverses(res);
        }
      } catch (err) {
        console.error('Failed to load universes:', err);
      }
    }
    fetchUniverses();
  }, []);

  const {
    register,
    handleSubmit,
    control,
    watch,
    setValue,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(backtestSchema),
    defaultValues: {
      label: '',
      start_date: '2023-01-01',
      end_date: new Date().toISOString().split('T')[0],
      initial_capital: 100000,
      funds_to_trade: [
        { value: 'MAC', label: 'MAC' },
        { value: 'TCD', label: 'TCD' },
      ],
      use_kelly: true,
      use_atr: true,
      run_walk_forward: false,
      run_monte_carlo: false,
      accrue_cash_yield: false,
      risk_free_rate: 50.0,
      cash_yield_rate: 0.4,
      inflation_annual_rate: 50.0,
      enable_trend_filter: true,
      sma_short: 50,
      sma_long: 200,
      profit_take_ratio: 0.5,
      enable_trailing_stop: true,
      trailing_stop_atr_multiplier: 2.5,
      cooldown_days: 3,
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
      profit_take_atr_range: '2.5,3.0,3.5,4.0',
      sma_short_range: '20,50,100',
      sma_long_range: '100,150,200',
      profit_take_ratio_range: '0.25,0.50,0.75,1.0',
      cooldown_days_range: '1,3,5,10',
      trailing_stop_atr_range: '1.5,2.0,2.5,3.0',
    },
  });

  // Auto-hydrate rates from live market API when available and no externalParams override
  React.useEffect(() => {
    if (marketData?.policy_rate && !externalParams) {
      const rawRate = Number(marketData.policy_rate);
      if (!isNaN(rawRate) && rawRate > 0) {
        const pctRate = rawRate <= 1.0 ? rawRate * 100 : rawRate;
        setValue('risk_free_rate', pctRate, { shouldValidate: true });
        setValue('cash_yield_rate', pctRate / 100, { shouldValidate: true });
      }
    }
  }, [marketData, externalParams, setValue]);

  const watchedFunds = watch('funds_to_trade') || [];

  const dynamicDefaultOptions = React.useMemo(() => {
    if (!universes || universes.length === 0) return [];
    return universes.map((u: any) => ({
      label: `${u.name} (${u.asset_count})`,
      options: (u.assets || []).map((sym: string) => ({ value: sym, label: sym })),
    }));
  }, [universes]);

  const handleSelectUniverse = (u: any) => {
    setValue(
      'funds_to_trade',
      (u.assets || []).map((sym: string) => ({ value: sym, label: sym })),
      { shouldValidate: true, shouldDirty: true }
    );
  };

  const handleLoadPlateauPreset = () => {
    setValue('rsi_oversold_range', '19,21,23', { shouldValidate: true, shouldDirty: true });
    setValue('dip_buy_atr_range', '2.30,2.45,2.55', { shouldValidate: true, shouldDirty: true });
    setValue('profit_take_atr_range', '4.10,4.35,4.60', {
      shouldValidate: true,
      shouldDirty: true,
    });
    setValue('sma_short_range', '85,95,100', { shouldValidate: true, shouldDirty: true });
    setValue('sma_long_range', '150,160,170', { shouldValidate: true, shouldDirty: true });
    setValue('profit_take_ratio_range', '0.75,0.85,0.95', {
      shouldValidate: true,
      shouldDirty: true,
    });
    setValue('cooldown_days_range', '2,3,4', { shouldValidate: true, shouldDirty: true });
    setValue('trailing_stop_atr_range', '2.10,2.35,2.50', {
      shouldValidate: true,
      shouldDirty: true,
    });
  };

  const handleLoadBistPreset = () => {
    setValue('rsi_oversold_range', '19,20,21', { shouldValidate: true, shouldDirty: true });
    setValue('dip_buy_atr_range', '2.35,2.42,2.50', { shouldValidate: true, shouldDirty: true });
    setValue('profit_take_atr_range', '4.20,4.35,4.50', {
      shouldValidate: true,
      shouldDirty: true,
    });
    setValue('sma_short_range', '85,90,95', { shouldValidate: true, shouldDirty: true });
    setValue('sma_long_range', '155,165,170', { shouldValidate: true, shouldDirty: true });
    setValue('profit_take_ratio_range', '0.75,0.80,0.85', {
      shouldValidate: true,
      shouldDirty: true,
    });
    setValue('cooldown_days_range', '2,3,4', { shouldValidate: true, shouldDirty: true });
    setValue('trailing_stop_atr_range', '2.15,2.25,2.35', {
      shouldValidate: true,
      shouldDirty: true,
    });
  };

  const handleLoadTefasPreset = () => {
    setValue('rsi_oversold_range', '18,19,20', { shouldValidate: true, shouldDirty: true });
    setValue('dip_buy_atr_range', '2.40,2.45,2.55', { shouldValidate: true, shouldDirty: true });
    setValue('profit_take_atr_range', '4.40,4.55,4.70', {
      shouldValidate: true,
      shouldDirty: true,
    });
    setValue('sma_short_range', '90,95,100', { shouldValidate: true, shouldDirty: true });
    setValue('sma_long_range', '150,160,165', { shouldValidate: true, shouldDirty: true });
    setValue('profit_take_ratio_range', '0.85,0.90,0.95', {
      shouldValidate: true,
      shouldDirty: true,
    });
    setValue('cooldown_days_range', '3,4,5', { shouldValidate: true, shouldDirty: true });
    setValue('trailing_stop_atr_range', '2.30,2.40,2.50', {
      shouldValidate: true,
      shouldDirty: true,
    });
  };

  const handleLoadDefensivePreset = () => {
    setValue('rsi_oversold_range', '21,22,23', { shouldValidate: true, shouldDirty: true });
    setValue('dip_buy_atr_range', '2.30,2.40,2.50', { shouldValidate: true, shouldDirty: true });
    setValue('profit_take_atr_range', '4.40,4.60,4.75', {
      shouldValidate: true,
      shouldDirty: true,
    });
    setValue('sma_short_range', '80,85,90', { shouldValidate: true, shouldDirty: true });
    setValue('sma_long_range', '155,165,170', { shouldValidate: true, shouldDirty: true });
    setValue('profit_take_ratio_range', '0.80,0.85,0.90', {
      shouldValidate: true,
      shouldDirty: true,
    });
    setValue('cooldown_days_range', '3,4,5', { shouldValidate: true, shouldDirty: true });
    setValue('trailing_stop_atr_range', '2.10,2.20,2.30', {
      shouldValidate: true,
      shouldDirty: true,
    });
  };

  const handleLoadMetalsPreset = () => {
    setValue('rsi_oversold_range', '20,21,22', { shouldValidate: true, shouldDirty: true });
    setValue('dip_buy_atr_range', '2.35,2.42,2.50', { shouldValidate: true, shouldDirty: true });
    setValue('profit_take_atr_range', '4.40,4.60,4.75', {
      shouldValidate: true,
      shouldDirty: true,
    });
    setValue('sma_short_range', '85,90,95', { shouldValidate: true, shouldDirty: true });
    setValue('sma_long_range', '145,150,155', { shouldValidate: true, shouldDirty: true });
    setValue('profit_take_ratio_range', '0.80,0.85,0.90', {
      shouldValidate: true,
      shouldDirty: true,
    });
    setValue('cooldown_days_range', '3,4,5', { shouldValidate: true, shouldDirty: true });
    setValue('trailing_stop_atr_range', '2.05,2.15,2.25', {
      shouldValidate: true,
      shouldDirty: true,
    });
  };

  // Hydrate form when externalParams (from optimizer candidate) are passed
  React.useEffect(() => {
    if (externalParams) {
      const roundTo2 = (v: any) =>
        v !== undefined && v !== null && !isNaN(Number(v)) ? Number(Number(v).toFixed(2)) : v;

      if (externalParams.rsi_oversold !== undefined) {
        setValue('rsi_oversold', Number(externalParams.rsi_oversold));
      }
      if (externalParams.dip_buy_atr_multiplier !== undefined) {
        setValue('dip_buy_atr_multiplier', roundTo2(externalParams.dip_buy_atr_multiplier));
      }
      if (externalParams.profit_take_atr_multiplier !== undefined) {
        setValue('profit_take_atr_multiplier', roundTo2(externalParams.profit_take_atr_multiplier));
      }
      if (externalParams.enable_trend_filter !== undefined) {
        setValue('enable_trend_filter', Boolean(externalParams.enable_trend_filter));
      }
      if (externalParams.profit_take_ratio !== undefined) {
        setValue('profit_take_ratio', roundTo2(externalParams.profit_take_ratio));
      }
      if (externalParams.cooldown_days !== undefined) {
        setValue('cooldown_days', Number(externalParams.cooldown_days));
      }
      if (externalParams.trailing_stop_atr_multiplier !== undefined) {
        setValue(
          'trailing_stop_atr_multiplier',
          roundTo2(externalParams.trailing_stop_atr_multiplier)
        );
      }
      if (externalParams.sma_long !== undefined) {
        setValue('sma_long', Math.round(Number(externalParams.sma_long)));
      }
      if (externalParams.sma_short !== undefined) {
        setValue('sma_short', Math.round(Number(externalParams.sma_short)));
      }
      if (externalParams.risk_free_rate !== undefined && externalParams.risk_free_rate !== null) {
        const rf = Number(externalParams.risk_free_rate);
        setValue('risk_free_rate', roundTo2(rf <= 1.0 ? rf * 100 : rf));
      }
      if (externalParams.source_optimization_id) {
        setValue('source_optimization_id', externalParams.source_optimization_id);
      }
      setShowAdvanced(true);
    }
  }, [externalParams, setValue]);

  const loadOptions = async (inputValue: string): Promise<any[]> => {
    try {
      const results: any = await api.get(`/market/search?q=${encodeURIComponent(inputValue)}`);
      return Array.isArray(results) ? results : [];
    } catch (err) {
      console.error('Search failed:', err);
      return [];
    }
  };

  const handleFormSubmit = (data: any) => {
    // Transform data for API
    let rfRate =
      data.risk_free_rate !== undefined &&
      data.risk_free_rate !== null &&
      !isNaN(Number(data.risk_free_rate))
        ? Number(data.risk_free_rate)
        : null;
    if (rfRate !== null && rfRate > 1.0) {
      rfRate = rfRate / 100.0;
    }

    // Cash yield rate inherits the unified risk_free_rate
    let cashRate = rfRate;

    let infRate =
      data.inflation_annual_rate !== undefined &&
      data.inflation_annual_rate !== null &&
      !isNaN(Number(data.inflation_annual_rate))
        ? Number(data.inflation_annual_rate)
        : 0.5;
    if (infRate > 1.0) {
      infRate = infRate / 100.0;
    }

    const config: any = {
      ...data,
      funds_to_trade: (data.funds_to_trade || []).map((f: any) => f.value).filter(Boolean),
      risk_free_rate: rfRate,
      cash_yield_rate: cashRate,
      inflation_annual_rate: infRate,
      use_dynamic_inflation: true,
    };

    if (mode === 'optimize') {
      config.rsi_oversold_range = (data.rsi_oversold_range || '')
        .split(',')
        .map(Number)
        .filter((n: number) => !isNaN(n));
      config.dip_buy_atr_range = (data.dip_buy_atr_range || '')
        .split(',')
        .map(Number)
        .filter((n: number) => !isNaN(n));
      config.profit_take_atr_range = (data.profit_take_atr_range || '')
        .split(',')
        .map(Number)
        .filter((n: number) => !isNaN(n));
      if (data.sma_short_range)
        config.sma_short_range = data.sma_short_range
          .split(',')
          .map(Number)
          .filter((n: number) => !isNaN(n));
      if (data.sma_long_range)
        config.sma_long_range = data.sma_long_range
          .split(',')
          .map(Number)
          .filter((n: number) => !isNaN(n));
      if (data.profit_take_ratio_range)
        config.profit_take_ratio_range = data.profit_take_ratio_range
          .split(',')
          .map(Number)
          .filter((n: number) => !isNaN(n));
      if (data.cooldown_days_range)
        config.cooldown_days_range = data.cooldown_days_range
          .split(',')
          .map(Number)
          .filter((n: number) => !isNaN(n));
      if (data.trailing_stop_atr_range)
        config.trailing_stop_atr_range = data.trailing_stop_atr_range
          .split(',')
          .map(Number)
          .filter((n: number) => !isNaN(n));
      config.top_n = 5;
    }

    onSubmit(config);
  };

  const end_date = watch('end_date');
  const start_date = watch('start_date');
  const current_method = watch('method');

  return (
    <form onSubmit={handleSubmit(handleFormSubmit)} className="space-y-4">
      <div className="space-y-3">
        <div>
          <label
            htmlFor="label_input"
            className="mb-1 block text-xs tracking-wider text-[var(--color-text-secondary)] uppercase"
          >
            Kayıt İsmi / Etiket (Opsiyonel)
          </label>
          <input
            id="label_input"
            type="text"
            placeholder={
              mode === 'optimize' ? 'Örn: 2024-Q1 Agresif Grid' : 'Örn: BIST-30 Kelly Modeli'
            }
            {...register('label')}
            className="w-full rounded-md border border-white/5 bg-black/20 px-3 py-2 text-sm text-[var(--color-text-main)] placeholder:text-gray-600 focus:border-[var(--color-primary)] focus:outline-none"
          />
        </div>
        <div>
          <label
            htmlFor="start_date_input"
            className="mb-1 block text-xs tracking-wider text-[var(--color-text-secondary)] uppercase"
          >
            Start Date
          </label>
          <input
            id="start_date_input"
            type="date"
            max={end_date}
            {...register('start_date')}
            aria-invalid={!!errors.start_date}
            aria-describedby={errors.start_date ? 'start_date_error' : undefined}
            className="w-full rounded-md border border-white/5 bg-black/20 px-3 py-2 text-sm text-[var(--color-text-main)] focus:border-[var(--color-primary)] focus:outline-none"
          />
          {errors.start_date && (
            <span id="start_date_error" role="alert" className="text-xs text-[var(--color-danger)]">
              {errors.start_date.message}
            </span>
          )}
        </div>
        <div>
          <label
            htmlFor="end_date_input"
            className="mb-1 block text-xs tracking-wider text-[var(--color-text-secondary)] uppercase"
          >
            End Date
          </label>
          <input
            id="end_date_input"
            type="date"
            min={start_date}
            {...register('end_date')}
            aria-invalid={!!errors.end_date}
            aria-describedby={errors.end_date ? 'end_date_error' : undefined}
            className="w-full rounded-md border border-white/5 bg-black/20 px-3 py-2 text-sm text-[var(--color-text-main)] focus:border-[var(--color-primary)] focus:outline-none"
          />
          {errors.end_date && (
            <span id="end_date_error" role="alert" className="text-xs text-[var(--color-danger)]">
              {errors.end_date.message}
            </span>
          )}
        </div>
        <div>
          <label
            htmlFor="initial_capital_input"
            className="mb-1 block text-xs tracking-wider text-[var(--color-text-secondary)] uppercase"
          >
            Initial Capital (₺)
          </label>
          <input
            id="initial_capital_input"
            type="number"
            {...register('initial_capital', { valueAsNumber: true })}
            aria-invalid={!!errors.initial_capital}
            aria-describedby={errors.initial_capital ? 'initial_capital_error' : undefined}
            className="w-full rounded-md border border-white/5 bg-black/20 px-3 py-2 text-sm text-[var(--color-text-main)] focus:border-[var(--color-primary)] focus:outline-none"
          />
          {errors.initial_capital && (
            <span
              id="initial_capital_error"
              role="alert"
              className="text-xs text-[var(--color-danger)]"
            >
              {errors.initial_capital.message}
            </span>
          )}
        </div>
        <div>
          <div className="mb-1.5 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <label
                className="block text-xs tracking-wider text-[var(--color-text-secondary)] uppercase"
                htmlFor="funds_to_trade_input"
              >
                Varlık Havuzu
              </label>
              {watchedFunds.length > 0 && (
                <span className="rounded border border-[var(--color-primary)]/30 bg-[var(--color-primary)]/20 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-[var(--color-primary)]">
                  {watchedFunds.length} seçili
                </span>
              )}
            </div>
            <div className="flex items-center gap-2">
              {watchedFunds.length > 4 && (
                <button
                  type="button"
                  onClick={() => setIsUniverseExpanded(!isUniverseExpanded)}
                  className="flex cursor-pointer items-center gap-0.5 text-[11px] font-medium text-[var(--color-primary)] hover:underline"
                >
                  {isUniverseExpanded ? '▲ Daralt' : '▼ Tümünü Gör'}
                </button>
              )}
              {watchedFunds.length > 0 && (
                <button
                  type="button"
                  onClick={() => setValue('funds_to_trade', [], { shouldValidate: true })}
                  className="ml-1 cursor-pointer text-[11px] text-[var(--color-danger)] hover:underline"
                >
                  Temizle
                </button>
              )}
            </div>
          </div>

          {universes.length > 0 && (
            <div className="mb-2.5 flex flex-wrap gap-1.5">
              {universes.map((u: any) => {
                const isSelected =
                  (u.assets || []).length === watchedFunds.length &&
                  (u.assets || []).every((sym: string) =>
                    watchedFunds.some((f: any) => f.value === sym)
                  );
                return (
                  <button
                    key={u.id}
                    type="button"
                    onClick={() => handleSelectUniverse(u)}
                    className={`flex cursor-pointer items-center gap-1 rounded border px-2 py-1 text-[11px] transition-colors ${
                      isSelected
                        ? 'border-[var(--color-primary)] bg-[var(--color-primary)] font-semibold text-white shadow-sm'
                        : 'border-white/10 bg-white/5 text-[var(--color-text-secondary)] hover:bg-white/10 hover:text-white'
                    }`}
                    title={u.description}
                  >
                    <span>🎯</span>
                    <span>{u.name}</span>
                    <span
                      className={`font-mono text-[10px] ${isSelected ? 'text-white/80' : 'text-gray-500'}`}
                    >
                      ({u.asset_count})
                    </span>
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
                aria-describedby={errors.funds_to_trade ? 'funds_to_trade_error' : undefined}
                cacheOptions
                defaultOptions={dynamicDefaultOptions}
                loadOptions={loadOptions}
                className="text-sm"
                classNamePrefix="select"
                placeholder="Varlık veya fon ara / ekle..."
                styles={{
                  ...tokenizedSelectStyles,
                  valueContainer: (base) => ({
                    ...base,
                    maxHeight: isUniverseExpanded ? '240px' : '76px',
                    overflowY: 'auto',
                    padding: '2px 4px',
                    display: 'flex',
                    flexWrap: 'wrap',
                    gap: '2px',
                  }),
                }}
              />
            )}
          />
          {errors.funds_to_trade && (
            <span
              id="funds_to_trade_error"
              role="alert"
              className="text-xs text-[var(--color-danger)]"
            >
              {errors.funds_to_trade.message}
            </span>
          )}
        </div>

        {mode === 'backtest' ? (
          <div className="space-y-3 border-t border-white/5 pt-2">
            <div className="space-y-2">
              <label
                htmlFor="use_kelly_input"
                className="flex cursor-pointer items-center gap-2 text-sm text-[var(--color-text-main)]"
              >
                <input
                  id="use_kelly_input"
                  type="checkbox"
                  {...register('use_kelly')}
                  className="accent-[var(--color-primary)]"
                />{' '}
                Use Kelly Criterion
              </label>
              <label
                htmlFor="use_atr_input"
                className="flex cursor-pointer items-center gap-2 text-sm text-[var(--color-text-main)]"
              >
                <input
                  id="use_atr_input"
                  type="checkbox"
                  {...register('use_atr')}
                  className="accent-[var(--color-primary)]"
                />{' '}
                Use ATR Risk Mgmt
              </label>
              <label
                htmlFor="run_walk_forward_input"
                className="flex cursor-pointer items-center justify-between text-sm text-[var(--color-text-main)]"
              >
                <span className="flex items-center gap-2">
                  <input
                    id="run_walk_forward_input"
                    type="checkbox"
                    {...register('run_walk_forward')}
                    className="accent-[var(--color-primary)]"
                  />{' '}
                  Walk Forward Opt.
                </span>
                <span className="rounded border border-[var(--color-primary)]/30 bg-[var(--color-primary)]/20 px-1.5 py-0.5 text-[10px] font-bold tracking-wider text-[var(--color-primary)] uppercase">
                  PRO
                </span>
              </label>
              <label
                htmlFor="run_monte_carlo_input"
                className="flex cursor-pointer items-center justify-between text-sm text-[var(--color-text-main)]"
              >
                <span className="flex items-center gap-2">
                  <input
                    id="run_monte_carlo_input"
                    type="checkbox"
                    {...register('run_monte_carlo')}
                    className="accent-[var(--color-primary)]"
                  />{' '}
                  Monte Carlo Sim.
                </span>
                <span className="rounded border border-[var(--color-primary)]/30 bg-[var(--color-primary)]/20 px-1.5 py-0.5 text-[10px] font-bold tracking-wider text-[var(--color-primary)] uppercase">
                  PRO
                </span>
              </label>
              <div className="space-y-1">
                <label
                  htmlFor="accrue_cash_yield_input"
                  className="flex cursor-pointer items-center gap-2 text-sm text-[var(--color-text-main)]"
                >
                  <input
                    id="accrue_cash_yield_input"
                    type="checkbox"
                    {...register('accrue_cash_yield')}
                    className="accent-[var(--color-primary)]"
                  />{' '}
                  Nakit Getiri Ekle (Repo / PPF Nemalandırma)
                </label>
                <p className="pl-5 text-[11px] text-[var(--color-text-secondary)]">
                  Boşta kalan nakdin gecelik repo veya para piyasası fonunda (PPF) nemalanmasını
                  simüle eder. Saf sinyal getirisini (Pure Alpha) ölçmek için kapalı tutunuz.
                </p>
              </div>

              <div className="pt-1">
                <div className="mb-1 flex items-center justify-between">
                  <label
                    htmlFor="risk_free_rate_input"
                    className="text-xs font-semibold text-[var(--color-text-secondary)]"
                  >
                    Risksiz Getiri Oranı / TCMB Faizi (% Yıllık)
                  </label>
                  {marketData?.policy_rate && (
                    <span className="font-mono text-[10px] text-[var(--color-primary)]">
                      ⚡ Canlı TCMB: %{Number(marketData.policy_rate).toFixed(1)}
                    </span>
                  )}
                </div>
                <input
                  id="risk_free_rate_input"
                  type="number"
                  step="any"
                  placeholder={marketData?.policy_rate ? String(marketData.policy_rate) : '50.0'}
                  {...register('risk_free_rate', { valueAsNumber: true })}
                  className="w-full rounded-md border border-white/5 bg-black/20 px-3 py-1.5 text-sm text-[var(--color-text-main)] focus:border-[var(--color-primary)] focus:outline-none"
                />
                <p className="mt-1 text-[10px] text-[var(--color-text-muted)]">
                  Sharpe ve Sortino oranları için baz alınan yıllık faiz eşiği (Boş bırakılırsa
                  canlı TCMB faizi kullanılır).
                </p>
              </div>

              <div className="pt-1">
                <div className="mb-1 flex items-center justify-between">
                  <label
                    htmlFor="inflation_rate_input"
                    className="text-xs font-semibold text-[var(--color-text-secondary)]"
                  >
                    Yıllık Enflasyon / TÜFE Oranı (%)
                  </label>
                  <span className="font-mono text-[10px] text-gray-400">
                    📊 EVDS TÜİK Serisi Aktif
                  </span>
                </div>
                <input
                  id="inflation_rate_input"
                  type="number"
                  step="any"
                  placeholder="50.0"
                  {...register('inflation_annual_rate', { valueAsNumber: true })}
                  className="w-full rounded-md border border-white/5 bg-black/20 px-3 py-1.5 text-sm text-[var(--color-text-main)] focus:border-[var(--color-primary)] focus:outline-none"
                />
                <p className="mt-1 text-[10px] text-[var(--color-text-muted)]">
                  Reel getiri hesaplamasında baz alınır (Veri mevcutsa tarihsel aylık EVDS TÜFE
                  endeksi önceliklidir).
                </p>
              </div>
            </div>

            {/* Advanced Strategy Parameters Accordion */}
            <div className="overflow-hidden rounded-md border border-white/5 bg-black/20">
              <button
                type="button"
                onClick={() => setShowAdvanced(!showAdvanced)}
                className="flex w-full items-center justify-between bg-white/5 px-3 py-2 text-xs font-semibold text-[var(--color-text-secondary)] transition-colors hover:text-white"
              >
                <span>⚙️ Gelişmiş Strateji Parametreleri</span>
                <span>{showAdvanced ? '▲' : '▼'}</span>
              </button>

              {showAdvanced && (
                <div className="space-y-3 border-t border-white/5 p-3">
                  {watch('source_optimization_id') && (
                    <div className="flex items-center justify-between rounded border border-[var(--color-warning)]/30 bg-[var(--color-warning)]/10 p-2 text-xs">
                      <span className="truncate font-medium text-[var(--color-warning)]">
                        ⚡ Optimizasyon: {watch('source_optimization_id')?.slice(0, 20)}...
                      </span>
                      <button
                        type="button"
                        onClick={() => setValue('source_optimization_id', null)}
                        className="ml-2 text-[10px] text-gray-400 underline hover:text-white"
                      >
                        Sıfırla
                      </button>
                    </div>
                  )}

                  <div className="space-y-2 border-b border-white/5 pb-2">
                    <label
                      htmlFor="enable_trend_filter_input"
                      className="flex cursor-pointer items-center gap-2 text-xs text-[var(--color-text-main)]"
                    >
                      <input
                        id="enable_trend_filter_input"
                        type="checkbox"
                        {...register('enable_trend_filter')}
                        className="accent-[var(--color-primary)]"
                      />
                      <span>Trend Filtresi (Fiyat ≥ SMA Trend Gating)</span>
                    </label>
                    <p className="pl-5 text-[10px] text-[var(--color-text-secondary)]">
                      Düşen bıçakları engeller. Fiyat hareketli ortalamanın altındayken dip alım
                      sinyallerini baskılar.
                    </p>
                    {watch('enable_trend_filter') && (
                      <div className="grid grid-cols-2 gap-2 pt-1 pl-5">
                        <div>
                          <label
                            htmlFor="sma_short_input"
                            className="mb-1 block text-[11px] text-[var(--color-text-secondary)]"
                          >
                            Hızlı SMA Periyot
                          </label>
                          <input
                            id="sma_short_input"
                            type="number"
                            placeholder="50"
                            {...register('sma_short', { valueAsNumber: true })}
                            className="w-full rounded border border-white/10 bg-black/30 px-2.5 py-1 text-xs text-[var(--color-text-main)] focus:border-[var(--color-primary)] focus:outline-none"
                          />
                          {errors.sma_short && (
                            <span className="mt-0.5 block text-[10px] text-[var(--color-danger)]">
                              {errors.sma_short.message}
                            </span>
                          )}
                        </div>
                        <div>
                          <label
                            htmlFor="sma_long_input"
                            className="mb-1 block text-[11px] text-[var(--color-text-secondary)]"
                          >
                            Yavaş SMA Periyot
                          </label>
                          <input
                            id="sma_long_input"
                            type="number"
                            placeholder="200"
                            {...register('sma_long', { valueAsNumber: true })}
                            className="w-full rounded border border-white/10 bg-black/30 px-2.5 py-1 text-xs text-[var(--color-text-main)] focus:border-[var(--color-primary)] focus:outline-none"
                          />
                          {errors.sma_long && (
                            <span className="mt-0.5 block text-[10px] text-[var(--color-danger)]">
                              {errors.sma_long.message}
                            </span>
                          )}
                        </div>
                      </div>
                    )}
                  </div>

                  <div className="space-y-2 border-b border-white/5 pb-2">
                    <label
                      htmlFor="enable_trailing_stop_input"
                      className="flex cursor-pointer items-center gap-2 text-xs text-[var(--color-text-main)]"
                    >
                      <input
                        id="enable_trailing_stop_input"
                        type="checkbox"
                        {...register('enable_trailing_stop')}
                        className="accent-[var(--color-primary)]"
                      />
                      <span>İzleyen Zarar Kes (Trailing Stop Loss)</span>
                    </label>
                    <p className="pl-5 text-[10px] text-[var(--color-text-secondary)]">
                      Kârı korumak için zirve fiyattan belirlenen ATR çarpanı kadar gerileyince
                      pozisyonu kapatır.
                    </p>
                    {watch('enable_trailing_stop') && (
                      <div className="pt-1 pl-5">
                        <label
                          htmlFor="trailing_stop_atr_input"
                          className="mb-1 block text-[11px] text-[var(--color-text-secondary)]"
                        >
                          İzleyen Stop ATR Çarpanı
                        </label>
                        <input
                          id="trailing_stop_atr_input"
                          type="number"
                          step="any"
                          placeholder="2.5"
                          {...register('trailing_stop_atr_multiplier', { valueAsNumber: true })}
                          className="w-full rounded border border-white/10 bg-black/30 px-2.5 py-1 text-xs text-[var(--color-text-main)] focus:border-[var(--color-primary)] focus:outline-none"
                        />
                      </div>
                    )}
                  </div>

                  <div>
                    <label
                      htmlFor="rsi_oversold_input"
                      className="mb-1 block text-xs text-[var(--color-text-secondary)]"
                    >
                      RSI Oversold (Alım Eşiği)
                    </label>
                    <input
                      id="rsi_oversold_input"
                      type="number"
                      placeholder="30"
                      {...register('rsi_oversold', { valueAsNumber: true })}
                      className="w-full rounded border border-white/10 bg-black/30 px-2.5 py-1.5 text-xs text-[var(--color-text-main)] focus:border-[var(--color-primary)] focus:outline-none"
                    />
                  </div>

                  <div>
                    <label
                      htmlFor="dip_buy_atr_input"
                      className="mb-1 block text-xs text-[var(--color-text-secondary)]"
                    >
                      Dip-Buy ATR Çarpanı
                    </label>
                    <input
                      id="dip_buy_atr_input"
                      type="number"
                      step="any"
                      placeholder="2.0"
                      {...register('dip_buy_atr_multiplier', { valueAsNumber: true })}
                      className="w-full rounded border border-white/10 bg-black/30 px-2.5 py-1.5 text-xs text-[var(--color-text-main)] focus:border-[var(--color-primary)] focus:outline-none"
                    />
                  </div>

                  <div>
                    <label
                      htmlFor="profit_take_atr_input"
                      className="mb-1 block text-xs text-[var(--color-text-secondary)]"
                    >
                      Kar Al ATR Çarpanı
                    </label>
                    <input
                      id="profit_take_atr_input"
                      type="number"
                      step="any"
                      placeholder="3.0"
                      {...register('profit_take_atr_multiplier', { valueAsNumber: true })}
                      className="w-full rounded border border-white/10 bg-black/30 px-2.5 py-1.5 text-xs text-[var(--color-text-main)] focus:border-[var(--color-primary)] focus:outline-none"
                    />
                  </div>

                  <div>
                    <label
                      htmlFor="profit_take_ratio_input"
                      className="mb-1 block text-xs text-[var(--color-text-secondary)]"
                    >
                      Kısmi Kar Alım Oranı (Payoff Scaling)
                    </label>
                    <input
                      id="profit_take_ratio_input"
                      type="number"
                      step="any"
                      min="0.10"
                      max="1.00"
                      placeholder="0.50"
                      {...register('profit_take_ratio', { valueAsNumber: true })}
                      className="w-full rounded border border-white/10 bg-black/30 px-2.5 py-1.5 text-xs text-[var(--color-text-main)] focus:border-[var(--color-primary)] focus:outline-none"
                    />
                    <p className="mt-0.5 text-[10px] text-[var(--color-text-secondary)]">
                      Örn: 0.50 = Pozisyonun %50'sini kapatır, kalanını trailing stop ile koşturur.
                    </p>
                  </div>

                  <div className="space-y-1">
                    <label
                      htmlFor="cooldown_days_input"
                      className="mb-1 block text-xs text-[var(--color-text-secondary)]"
                    >
                      İşlem Sonrası Bekleme (Gün)
                    </label>
                    <input
                      id="cooldown_days_input"
                      type="number"
                      placeholder="3"
                      {...register('cooldown_days', { valueAsNumber: true })}
                      className="w-full rounded border border-white/10 bg-black/30 px-2.5 py-1.5 text-xs text-[var(--color-text-main)] focus:border-[var(--color-primary)] focus:outline-none"
                    />
                  </div>
                </div>
              )}
            </div>
          </div>
        ) : (
          <div className="space-y-3 border-t border-white/5 pt-2">
            <div>
              <label
                htmlFor="optimization_type_input"
                className="mb-1 block text-xs tracking-wider text-[var(--color-text-secondary)] uppercase"
              >
                Optimizasyon Türü
              </label>
              <select
                id="optimization_type_input"
                {...register('optimization_type')}
                className="w-full rounded-md border border-white/5 bg-black/20 px-3 py-2 text-sm text-[var(--color-text-main)]"
              >
                <option value="strategy_params">
                  Strateji Sinyal Parametreleri (Grid/Bayesian)
                </option>
                <option value="portfolio_weights">
                  Portföy Ağırlık Optimizasyonu (Hierarchical Risk Parity - HRP)
                </option>
              </select>
            </div>
            {watch('optimization_type') !== 'portfolio_weights' && (
              <div>
                <div className="mb-1 flex items-center justify-between">
                  <label
                    htmlFor="method_input"
                    className="block text-xs tracking-wider text-[var(--color-text-secondary)] uppercase"
                  >
                    Search Method
                  </label>
                  {current_method === 'bayesian' && (
                    <span className="rounded border border-[var(--color-primary)]/30 bg-[var(--color-primary)]/20 px-1.5 py-0.5 text-[10px] font-bold tracking-wider text-[var(--color-primary)] uppercase">
                      PRO
                    </span>
                  )}
                </div>
                <select
                  id="method_input"
                  {...register('method')}
                  className="w-full rounded-md border border-white/5 bg-black/20 px-3 py-2 text-sm text-[var(--color-text-main)]"
                >
                  <option value="grid">Grid Search (Standart)</option>
                  <option value="random">Random Search</option>
                  <option value="bayesian">Bayesian Optimization (Optuna) [PRO]</option>
                  <option value="walk_forward">Walk-Forward Optimization</option>
                </select>
              </div>
            )}
            <div>
              <label
                htmlFor="objective_input"
                className="mb-1 block text-xs tracking-wider text-[var(--color-text-secondary)] uppercase"
              >
                Objective
              </label>
              <select
                id="objective_input"
                {...register('objective')}
                className="w-full rounded-md border border-white/5 bg-black/20 px-3 py-2 text-sm text-[var(--color-text-main)]"
              >
                <option value="sharpe">Sharpe Ratio</option>
                <option value="sortino">Sortino Ratio (Downside Deviation)</option>
                <option value="calmar">Calmar Ratio (CAGR / Max DD)</option>
                <option value="profit_factor">Profit Factor (Brüt Kar / Brüt Zarar)</option>
                <option value="pure_alpha">Pure Alpha (Saf Sinyal Getirisi %)</option>
                <option value="real_return">Reel Getiri (TÜFE Arındırılmış %)</option>
                <option value="real_cagr">Reel CAGR (% Yıllık Bileşik Reel Getiri)</option>
                <option value="return">Total Return (%)</option>
              </select>
            </div>

            <div>
              <label
                htmlFor="max_evals_input"
                className="mb-1 block text-xs tracking-wider text-[var(--color-text-secondary)] uppercase"
              >
                Max Evaluations
              </label>
              <input
                id="max_evals_input"
                aria-describedby="max_evals_error"
                type="number"
                {...register('max_evals', { valueAsNumber: true })}
                className="w-full rounded-md border border-white/5 bg-black/20 px-3 py-2 text-sm text-[var(--color-text-main)]"
              />
              {errors.max_evals && (
                <span
                  id="max_evals_error"
                  role="alert"
                  className="text-xs text-[var(--color-danger)]"
                >
                  {errors.max_evals.message}
                </span>
              )}
            </div>
            <div className="flex flex-col">
              <div className="mb-1 flex items-center justify-between">
                <label
                  htmlFor="opt_risk_free_rate_input"
                  className="text-sm text-[var(--color-text-secondary)]"
                >
                  Risksiz Faiz Oranı (% Yıllık)
                </label>
                {marketData?.policy_rate && (
                  <span className="font-mono text-[10px] text-[var(--color-primary)]">
                    ⚡ Canlı TCMB: %{Number(marketData.policy_rate).toFixed(1)}
                  </span>
                )}
              </div>
              <input
                id="opt_risk_free_rate_input"
                type="number"
                step="any"
                placeholder={marketData?.policy_rate ? String(marketData.policy_rate) : '50.0'}
                {...register('risk_free_rate', { valueAsNumber: true })}
                className="w-full rounded-md border border-white/5 bg-black/20 px-3 py-2 text-sm text-[var(--color-text-main)]"
              />
            </div>
            <div className="flex flex-col">
              <div className="mb-1 flex items-center justify-between">
                <label
                  htmlFor="inflation_rate_input"
                  className="text-sm text-[var(--color-text-secondary)]"
                >
                  Yıllık Enflasyon / TÜFE Oranı (%)
                </label>
                <span className="font-mono text-[10px] text-gray-400">
                  📊 EVDS TÜİK Serisi Aktif
                </span>
              </div>
              <input
                id="inflation_rate_input"
                type="number"
                step="any"
                placeholder="50.0"
                {...register('inflation_annual_rate', { valueAsNumber: true })}
                className="w-full rounded-md border border-white/5 bg-black/20 px-3 py-2 text-sm text-[var(--color-text-main)]"
              />
            </div>
            {watch('optimization_type') !== 'portfolio_weights' && (
              <div className="space-y-4 border-t border-white/5 pt-3">
                <div className="flex flex-col gap-2">
                  <span className="text-xs font-semibold tracking-wider text-[var(--color-text-secondary)] uppercase">
                    Parametre Tarama Aralıkları & Plato Önayarları
                  </span>
                  <div className="flex flex-wrap items-center gap-1.5">
                    <button
                      type="button"
                      onClick={handleLoadBistPreset}
                      className="rounded border border-blue-500/40 bg-blue-500/15 px-2 py-1 text-[11px] font-medium text-blue-400 transition hover:bg-blue-500/25"
                    >
                      🎯 BİST Hisse
                    </button>
                    <button
                      type="button"
                      onClick={handleLoadTefasPreset}
                      className="rounded border border-purple-500/40 bg-purple-500/15 px-2 py-1 text-[11px] font-medium text-purple-400 transition hover:bg-purple-500/25"
                    >
                      🎯 TEFAS Değişken
                    </button>
                    <button
                      type="button"
                      onClick={handleLoadDefensivePreset}
                      className="rounded border border-emerald-500/40 bg-emerald-500/15 px-2 py-1 text-[11px] font-medium text-emerald-400 transition hover:bg-emerald-500/25"
                    >
                      🎯 Defansif Makro
                    </button>
                    <button
                      type="button"
                      onClick={handleLoadMetalsPreset}
                      className="rounded border border-amber-500/40 bg-amber-500/15 px-2 py-1 text-[11px] font-medium text-amber-400 transition hover:bg-amber-500/25"
                    >
                      🎯 Kıymetli Madenler
                    </button>
                    <button
                      type="button"
                      onClick={handleLoadPlateauPreset}
                      className="rounded border border-[var(--color-primary)]/40 bg-[var(--color-primary)]/15 px-2 py-1 text-[11px] font-medium text-[var(--color-primary)] transition hover:bg-[var(--color-primary)]/25"
                    >
                      🎯 Genel Plato
                    </button>
                  </div>
                </div>

                {/* Trend & Timing Block */}
                <div className="rounded-md border border-white/5 bg-black/10 p-3">
                  <h5 className="mb-2 text-xs font-semibold text-gray-300">
                    📈 Trend & Zamanlama Aralıkları
                  </h5>
                  <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
                    <div>
                      <label
                        htmlFor="sma_short_range_input"
                        className="mb-1 block text-[11px] text-[var(--color-text-secondary)]"
                      >
                        Hızlı SMA Aralığı (sma_short_range)
                      </label>
                      <input
                        id="sma_short_range_input"
                        type="text"
                        {...register('sma_short_range')}
                        placeholder="20,50,100"
                        className="w-full rounded border border-white/10 bg-black/30 px-2.5 py-1.5 text-xs text-[var(--color-text-main)] focus:border-[var(--color-primary)] focus:outline-none"
                      />
                    </div>
                    <div>
                      <label
                        htmlFor="sma_long_range_input"
                        className="mb-1 block text-[11px] text-[var(--color-text-secondary)]"
                      >
                        Yavaş SMA Aralığı (sma_long_range)
                      </label>
                      <input
                        id="sma_long_range_input"
                        type="text"
                        {...register('sma_long_range')}
                        placeholder="100,150,200"
                        className="w-full rounded border border-white/10 bg-black/30 px-2.5 py-1.5 text-xs text-[var(--color-text-main)] focus:border-[var(--color-primary)] focus:outline-none"
                      />
                    </div>
                    <div className="sm:col-span-2">
                      <label
                        htmlFor="cooldown_days_range_input"
                        className="mb-1 block text-[11px] text-[var(--color-text-secondary)]"
                      >
                        İşlem Sonrası Bekleme Günleri (cooldown_days_range)
                      </label>
                      <input
                        id="cooldown_days_range_input"
                        type="text"
                        {...register('cooldown_days_range')}
                        placeholder="1,3,5,10"
                        className="w-full rounded border border-white/10 bg-black/30 px-2.5 py-1.5 text-xs text-[var(--color-text-main)] focus:border-[var(--color-primary)] focus:outline-none"
                      />
                    </div>
                  </div>
                </div>

                {/* Entry / Exit & Risk Block */}
                <div className="rounded-md border border-white/5 bg-black/10 p-3">
                  <h5 className="mb-2 text-xs font-semibold text-gray-300">
                    🎯 Giriş, Kâr Al & Risk Aralıkları
                  </h5>
                  <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
                    <div>
                      <label
                        htmlFor="rsi_oversold_range_input"
                        className="mb-1 block text-[11px] text-[var(--color-text-secondary)]"
                      >
                        RSI Alım Eşiği (rsi_oversold_range)
                      </label>
                      <input
                        id="rsi_oversold_range_input"
                        type="text"
                        {...register('rsi_oversold_range')}
                        placeholder="20,25,30,35"
                        className="w-full rounded border border-white/10 bg-black/30 px-2.5 py-1.5 text-xs text-[var(--color-text-main)] focus:border-[var(--color-primary)] focus:outline-none"
                      />
                    </div>
                    <div>
                      <label
                        htmlFor="dip_buy_atr_range_input"
                        className="mb-1 block text-[11px] text-[var(--color-text-secondary)]"
                      >
                        Dip Alım ATR Çarpanı (dip_buy_atr_range)
                      </label>
                      <input
                        id="dip_buy_atr_range_input"
                        type="text"
                        {...register('dip_buy_atr_range')}
                        placeholder="1.5,2.0,2.5,3.0"
                        className="w-full rounded border border-white/10 bg-black/30 px-2.5 py-1.5 text-xs text-[var(--color-text-main)] focus:border-[var(--color-primary)] focus:outline-none"
                      />
                    </div>
                    <div>
                      <label
                        htmlFor="profit_take_atr_range_input"
                        className="mb-1 block text-[11px] text-[var(--color-text-secondary)]"
                      >
                        Kâr Al ATR Çarpanı (profit_take_atr_range)
                      </label>
                      <input
                        id="profit_take_atr_range_input"
                        type="text"
                        {...register('profit_take_atr_range')}
                        placeholder="2.5,3.0,3.5,4.0"
                        className="w-full rounded border border-white/10 bg-black/30 px-2.5 py-1.5 text-xs text-[var(--color-text-main)] focus:border-[var(--color-primary)] focus:outline-none"
                      />
                    </div>
                    <div>
                      <label
                        htmlFor="profit_take_ratio_range_input"
                        className="mb-1 block text-[11px] text-[var(--color-text-secondary)]"
                      >
                        Kısmi Kâr Oranı (profit_take_ratio_range)
                      </label>
                      <input
                        id="profit_take_ratio_range_input"
                        type="text"
                        {...register('profit_take_ratio_range')}
                        placeholder="0.25,0.50,0.75,1.0"
                        className="w-full rounded border border-white/10 bg-black/30 px-2.5 py-1.5 text-xs text-[var(--color-text-main)] focus:border-[var(--color-primary)] focus:outline-none"
                      />
                    </div>
                    <div className="sm:col-span-2">
                      <label
                        htmlFor="trailing_stop_atr_range_input"
                        className="mb-1 block text-[11px] text-[var(--color-text-secondary)]"
                      >
                        İzleyen Stop ATR Çarpanı (trailing_stop_atr_range)
                      </label>
                      <input
                        id="trailing_stop_atr_range_input"
                        type="text"
                        {...register('trailing_stop_atr_range')}
                        placeholder="1.5,2.0,2.5,3.0"
                        className="w-full rounded border border-white/10 bg-black/30 px-2.5 py-1.5 text-xs text-[var(--color-text-main)] focus:border-[var(--color-primary)] focus:outline-none"
                      />
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}
      </div>

      <Button
        type="submit"
        variant={mode === 'optimize' ? 'warning' : 'primary'}
        className="w-full"
        disabled={isLoading}
      >
        {isLoading ? 'Running...' : mode === 'optimize' ? 'Run Optimizer' : 'Run Backtest'}
      </Button>
    </form>
  );
}
