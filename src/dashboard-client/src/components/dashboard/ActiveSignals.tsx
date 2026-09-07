import React from 'react';
import { Card } from '../ui/Card';
import { TrendingUp, TrendingDown, Zap } from 'lucide-react';
import { Skeleton } from '../ui/Skeleton';
import { StateView } from '../ui/StateView';
import { Badge } from '../ui/Badge';
import type { Signal } from '../../types/signals';

export interface ActiveSignalsProps {
  signals?: Signal[] | null;
  isSignalsLoading?: boolean;
  isError?: boolean;
  error?: Error | string | null;
  onRetry?: () => void;
  onSignalClick?: (sig: Signal) => void;
}

export function ActiveSignals({
  signals,
  isSignalsLoading = false,
  isError = false,
  error = null,
  onRetry,
  onSignalClick,
}: ActiveSignalsProps) {
  const activeSignals = signals?.filter((s) => s.is_active !== false) || [];

  const rebalanceSigs = activeSignals.filter(
    (s) => s.signal_type === 'REBALANCE' || (s.message && s.message.includes('Hedef:'))
  );
  const oppSigs = activeSignals.filter((s) => !rebalanceSigs.includes(s));

  const renderSig = (sig: Signal, i: number) => {
    let msg: React.ReactNode = sig.message || sig.signal_type;
    const match = (sig.message || '').match(/(~₺?[0-9.,]+)/);
    if (match) {
      msg = (
        <>
          {(sig.message || '').split(match[1])[0]}
          <span className={`font-bold ${sig.action === 'BUY' ? 'text-success' : 'text-danger'}`}>
            {match[1]}
          </span>
          {(sig.message || '').split(match[1])[1]}
        </>
      );
    }

    const isBuy = sig.action === 'BUY';
    const hoverClass = isBuy
      ? 'hover:border-success-border hover:shadow-glow-success'
      : 'hover:border-danger-border hover:shadow-glow-danger';

    return (
      <div
        key={i}
        role="button"
        tabIndex={0}
        aria-label={`${sig.action} signal for ${sig.asset_code}`}
        className={`group border-border-card bg-surface-card hover:bg-surface-card-hover focus-visible:ring-primary relative flex cursor-pointer flex-col justify-between overflow-hidden rounded-xl border p-4 transition-all duration-300 focus-visible:ring-2 focus-visible:outline-none ${hoverClass}`}
        onClick={() => onSignalClick?.(sig)}
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            onSignalClick?.(sig);
          }
        }}
      >
        <div
          className={`absolute top-0 bottom-0 left-0 w-1 opacity-50 transition-opacity duration-300 group-hover:opacity-100 ${
            isBuy ? 'bg-success' : 'bg-danger'
          }`}
        />

        <div className="mb-3 flex items-start justify-between pl-1">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-heading text-text-main text-lg font-bold tracking-tight transition-colors group-hover:text-white">
                {sig.asset_code || 'BİLİNMEYEN'}
              </span>
              {sig.confidence && (
                <span
                  className="border-border-subtle bg-surface-subtle-hover text-2xs text-text-muted flex items-center gap-1 rounded border px-1.5 py-0.5"
                  title="Güven Skoru"
                >
                  <Zap size={11} className="text-primary" aria-hidden="true" />%{sig.confidence}
                </span>
              )}
              {sig.strategy_profile_id ? (
                <span
                  className="border-primary/30 bg-primary-muted text-2xs text-primary rounded border px-1.5 py-0.5 font-mono"
                  title={`Model: ${sig.strategy_profile_id}`}
                >
                  🛡️ {sig.strategy_profile_id.replace('strat_', '').slice(0, 10)}
                </span>
              ) : sig.signal_type === 'REBALANCE' ? (
                <span
                  className="border-warning/30 bg-warning-muted text-2xs text-warning rounded border px-1.5 py-0.5 font-mono"
                  title="Portföy hedef dağılım sapması"
                >
                  ⚖️ Hedef Dağılım
                </span>
              ) : null}
            </div>
            <div className="text-2xs text-text-secondary mt-0.5 font-medium tracking-wider uppercase">
              {new Date(sig.created_at || Date.now()).toLocaleString('tr-TR')}
            </div>
          </div>

          <Badge
            variant={isBuy ? 'success' : 'danger'}
            icon={
              isBuy ? (
                <TrendingUp size={13} aria-hidden="true" />
              ) : (
                <TrendingDown size={13} aria-hidden="true" />
              )
            }
          >
            {sig.action}
          </Badge>
        </div>

        <div className="text-text-muted mb-4 line-clamp-3 pl-1 text-xs leading-relaxed">{msg}</div>

        <div className="mt-auto flex justify-end">
          <div className="border-border-subtle bg-surface-subtle text-text-secondary group-hover:bg-surface-subtle-hover group-hover:text-text-main flex items-center gap-1.5 rounded-md border px-2.5 py-1 text-xs font-semibold transition-colors">
            <Zap size={13} aria-hidden="true" />
            Hızlı İşlem
          </div>
        </div>
      </div>
    );
  };

  return (
    <Card title="Active Signals" className="min-h-[200px] md:col-span-3">
      <StateView
        isLoading={isSignalsLoading}
        loadingSkeleton={
          <div className="space-y-4" aria-busy="true">
            <Skeleton variant="card" height="56px" />
            <Skeleton variant="card" height="56px" />
          </div>
        }
        isError={isError}
        error={error}
        onRetry={onRetry}
        isEmpty={!isSignalsLoading && !isError && activeSignals.length === 0}
        emptyTitle="Aktif Sinyal Yok"
        emptyMessage="Yeni teknik sinyaller oluştuğunda burada listelenecektir."
      >
        <div className="space-y-6">
          {rebalanceSigs.length > 0 && (
            <section aria-label="Portfolio Rebalancing Signals">
              <h4 className="border-border-subtle text-danger mb-3 border-b pb-1 text-xs font-semibold">
                🚨 Portfolio Rebalancing
              </h4>
              <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
                {rebalanceSigs.map(renderSig)}
              </div>
            </section>
          )}
          {oppSigs.length > 0 && (
            <section aria-label="Market Opportunities Signals">
              <h4 className="border-border-subtle text-primary mb-3 border-b pb-1 text-xs font-semibold">
                💡 Market Opportunities
              </h4>
              <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
                {oppSigs.map(renderSig)}
              </div>
            </section>
          )}
        </div>
      </StateView>
    </Card>
  );
}
