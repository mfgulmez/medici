import React from 'react';
import { Search, PieChart, FlaskConical, CheckCircle2, Loader2, AlertCircle } from 'lucide-react';
import { cn } from '../../lib/utils';

export interface ToolExecutionCardProps {
  toolName: string;
  args?: Record<string, any>;
  state?: 'running' | 'completed' | 'error';
  className?: string;
}

interface ToolConfig {
  icon: React.ElementType;
  runningTitle: string;
  completedTitle: string;
  getDescription: (args?: Record<string, any>) => string;
}

const TOOL_CONFIGS: Record<string, ToolConfig> = {
  get_stock_analysis: {
    icon: Search,
    runningTitle: 'Teknik Analiz Motoru Çalışıyor...',
    completedTitle: 'Teknik Analiz Tamamlandı',
    getDescription: (args) =>
      args?.ticker
        ? `${args.ticker} göstergeleri (RSI, ATR, SMA) ve trend taranıyor`
        : 'Hisse senedi teknik göstergeleri ve trend taranıyor',
  },
  get_portfolio_allocation: {
    icon: PieChart,
    runningTitle: 'Portföy Varlık Dağılımı Hesaplanıyor...',
    completedTitle: 'Portföy Dağılımı Hesaplandı',
    getDescription: () => 'Mevcut pozisyonlar, ağırlıklar ve nakit dengesi analiz ediliyor',
  },
  run_quick_backtest: {
    icon: FlaskConical,
    runningTitle: 'Hızlı Backtest Simülasyonu Çalıştırılıyor...',
    completedTitle: 'Backtest Simülasyonu Tamamlandı',
    getDescription: (args) =>
      args?.ticker
        ? `${args.ticker} için ${args.days || 30} günlük Kelly & ATR simülasyonu`
        : 'Strateji simülasyonu hesaplanıyor',
  },
};

export function ToolExecutionCard({
  toolName,
  args,
  state = 'running',
  className,
}: ToolExecutionCardProps) {
  const config = TOOL_CONFIGS[toolName] || {
    icon: Search,
    runningTitle: `${toolName} Çalıştırılıyor...`,
    completedTitle: `${toolName} Tamamlandı`,
    getDescription: (a) => (a ? JSON.stringify(a) : 'Araç yürütülüyor'),
  };

  const IconComponent = config.icon;
  const isRunning = state === 'running';
  const isError = state === 'error';

  return (
    <div
      role="status"
      aria-live="polite"
      className={cn(
        'border-border-card bg-surface-subtle my-2 rounded-xl border p-3 shadow-sm transition-all',
        isRunning && 'border-primary/40 bg-primary-muted/20 ring-primary/20 ring-1',
        isError && 'border-danger-border bg-danger-muted/20',
        className
      )}
      data-testid="tool-execution-card"
      data-tool-name={toolName}
      data-tool-state={state}
    >
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div
            className={cn(
              'flex h-8 w-8 items-center justify-center rounded-lg border transition-colors',
              isRunning
                ? 'border-primary/40 bg-primary-muted text-primary'
                : isError
                  ? 'border-danger-border bg-danger-muted text-danger'
                  : 'border-success-border bg-success-muted text-success'
            )}
          >
            <IconComponent className={cn('h-4 w-4', isRunning && 'animate-pulse')} />
          </div>

          <div>
            <div className="text-text-main flex items-center gap-1.5 text-xs font-semibold">
              <span>{isRunning ? config.runningTitle : config.completedTitle}</span>
            </div>
            <p className="text-2xs text-text-muted mt-0.5">{config.getDescription(args)}</p>
          </div>
        </div>

        <div className="shrink-0">
          {isRunning && <Loader2 className="text-primary h-4 w-4 animate-spin" />}
          {state === 'completed' && <CheckCircle2 className="text-success h-4 w-4" />}
          {isError && <AlertCircle className="text-danger h-4 w-4" />}
        </div>
      </div>
    </div>
  );
}
