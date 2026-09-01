import React from 'react';
import { Card } from '../ui/Card';
import { TrendingUp, TrendingDown, Zap } from 'lucide-react';
import { Skeleton } from '../ui/Skeleton';
import type { Signal } from '../../types/signals';

export interface ActiveSignalsProps {
  signals?: Signal[] | null;
  isSignalsLoading?: boolean;
  onSignalClick?: (sig: Signal) => void;
}

export function ActiveSignals({
  signals,
  isSignalsLoading = false,
  onSignalClick,
}: ActiveSignalsProps) {
  if (isSignalsLoading) {
    return (
      <Card title="Active Signals" className="min-h-[200px] md:col-span-3">
        <div className="space-y-4" aria-busy="true">
          <Skeleton variant="card" height="48px" />
          <Skeleton variant="card" height="48px" />
        </div>
      </Card>
    );
  }

  const activeSignals = signals?.filter((s) => s.is_active !== false) || [];

  if (activeSignals.length === 0) {
    return (
      <Card title="Active Signals" className="min-h-[200px] md:col-span-3">
        <div className="text-text-muted flex flex-col items-center justify-center space-y-3 py-8">
          <Zap size={32} className="opacity-50" aria-hidden="true" />
          <span className="text-sm">Yeni sinyaller oluştuğunda burada görünecek.</span>
        </div>
      </Card>
    );
  }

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
    const hoverBorderClass = isBuy
      ? 'hover:border-success/40 hover:shadow-[0_0_15px_rgba(8,153,129,0.15)]'
      : 'hover:border-danger/40 hover:shadow-[0_0_15px_rgba(242,54,69,0.15)]';

    return (
      <div
        key={i}
        role="button"
        tabIndex={0}
        aria-label={`${sig.action} signal for ${sig.asset_code}`}
        className={`group focus-visible:ring-primary relative flex cursor-pointer flex-col justify-between overflow-hidden rounded-lg border border-white/5 bg-[rgba(255,255,255,0.02)] p-4 transition-all duration-300 focus-visible:ring-2 focus-visible:outline-none ${hoverBorderClass}`}
        onClick={() => onSignalClick?.(sig)}
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            onSignalClick?.(sig);
          }
        }}
      >
        <div
          className={`absolute top-0 bottom-0 left-0 w-1 opacity-50 transition-opacity duration-300 group-hover:opacity-100 ${isBuy ? 'bg-success' : 'bg-danger'}`}
        ></div>

        <div className="mb-3 flex items-start justify-between pl-1">
          <div>
            <div className="flex items-center gap-2">
              <span className="text-text-main text-lg font-bold tracking-tight transition-colors group-hover:text-white">
                {sig.asset_code || 'BİLİNMEYEN'}
              </span>
              {sig.confidence && (
                <span
                  className="text-text-muted flex items-center gap-1 rounded border border-white/10 bg-white/5 px-1.5 py-0.5 text-[10px]"
                  title="Güven Skoru"
                >
                  <Zap size={12} className="text-primary" aria-hidden="true" />%{sig.confidence}
                </span>
              )}
            </div>
            <div className="text-text-secondary mt-0.5 text-[10px] font-medium tracking-wider uppercase">
              {new Date(sig.created_at || Date.now()).toLocaleString('tr-TR')}
            </div>
          </div>

          <div
            className={`flex items-center gap-1 rounded-md border px-2.5 py-1 text-xs font-bold tracking-widest uppercase ${isBuy ? 'border-success/20 bg-success/10 text-success shadow-[0_0_10px_rgba(8,153,129,0.15)]' : 'border-danger/20 bg-danger/10 text-danger shadow-[0_0_10px_rgba(242,54,69,0.15)]'}`}
          >
            {isBuy ? (
              <TrendingUp size={14} aria-hidden="true" />
            ) : (
              <TrendingDown size={14} aria-hidden="true" />
            )}
            {sig.action}
          </div>
        </div>

        <div className="text-text-muted mb-4 line-clamp-3 pl-1 text-xs leading-relaxed">{msg}</div>

        <div className="mt-auto flex justify-end">
          <div className="text-text-secondary flex items-center gap-1.5 rounded-md border border-white/10 px-3 py-1.5 text-xs font-semibold transition-colors group-hover:bg-white/10 group-hover:text-white">
            <Zap size={14} aria-hidden="true" />
            Hızlı İşlem
          </div>
        </div>
      </div>
    );
  };

  return (
    <Card title="Active Signals" className="min-h-[200px] md:col-span-3">
      <div className="space-y-6">
        {rebalanceSigs.length > 0 && (
          <section aria-label="Portfolio Rebalancing Signals">
            <h4 className="text-danger mb-3 border-b border-white/10 pb-1 text-sm font-semibold">
              🚨 Portfolio Rebalancing
            </h4>
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
              {rebalanceSigs.map(renderSig)}
            </div>
          </section>
        )}
        {oppSigs.length > 0 && (
          <section aria-label="Market Opportunities Signals">
            <h4 className="text-primary mb-3 border-b border-white/10 pb-1 text-sm font-semibold">
              💡 Market Opportunities
            </h4>
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
              {oppSigs.map(renderSig)}
            </div>
          </section>
        )}
      </div>
    </Card>
  );
}
