import React from 'react';
import { Card } from '../ui/Card';
import { TrendingUp, TrendingDown, Zap } from 'lucide-react';
import { Skeleton } from '../ui/Skeleton';

export function ActiveSignals({ signals, isSignalsLoading, onSignalClick }) {
  if (isSignalsLoading) {
    return (
      <Card title="Active Signals" className="md:col-span-3 min-h-[200px]">
        <div className="space-y-4" aria-busy="true">
          <Skeleton variant="card" height="48px" />
          <Skeleton variant="card" height="48px" />
        </div>
      </Card>
    );
  }

  const activeSignals = signals?.filter(s => s.is_active !== false) || [];
  
  if (activeSignals.length === 0) {
    return (
      <Card title="Active Signals" className="md:col-span-3 min-h-[200px]">
        <div className="flex flex-col items-center justify-center py-8 text-[var(--color-text-muted)] space-y-3">
          <Zap size={32} className="opacity-50" aria-hidden="true" />
          <span className="text-sm">Yeni sinyaller oluştuğunda burada görünecek.</span>
        </div>
      </Card>
    );
  }

  const rebalanceSigs = activeSignals.filter(s => s.signal_type === 'REBALANCE' || (s.message && s.message.includes('Hedef:')));
  const oppSigs = activeSignals.filter(s => !rebalanceSigs.includes(s));
  
  const renderSig = (sig, i) => {
    let msg = sig.message || sig.signal_type;
    const match = msg.match(/(~₺?[0-9.,]+)/);
    if (match) {
      msg = <>{msg.split(match[1])[0]}<span className={`font-bold ${sig.action === 'BUY' ? 'text-[var(--color-success)]' : 'text-[var(--color-danger)]'}`}>{match[1]}</span>{msg.split(match[1])[1]}</>;
    }

    const isBuy = sig.action === 'BUY';
    const hoverBorderClass = isBuy ? 'hover:border-[var(--color-success)]/40 hover:shadow-[0_0_15px_rgba(8,153,129,0.15)]' : 'hover:border-[var(--color-danger)]/40 hover:shadow-[0_0_15px_rgba(242,54,69,0.15)]';

    return (
      <div 
        key={i} 
        role="button"
        tabIndex={0}
        aria-label={`${sig.action} signal for ${sig.asset_code || sig.asset}`}
        className={`p-4 bg-[rgba(255,255,255,0.02)] border border-white/5 rounded-lg flex flex-col justify-between transition-all duration-300 cursor-pointer group relative overflow-hidden focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)] ${hoverBorderClass}`} 
        onClick={() => onSignalClick(sig)}
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            onSignalClick(sig);
          }
        }}
      >
        <div className={`absolute left-0 top-0 bottom-0 w-1 opacity-50 transition-opacity duration-300 group-hover:opacity-100 ${isBuy ? 'bg-[var(--color-success)]' : 'bg-[var(--color-danger)]'}`}></div>
        
        <div className="flex justify-between items-start mb-3 pl-1">
          <div>
            <div className="flex items-center gap-2">
              <span className="font-bold text-lg tracking-tight text-[var(--color-text-main)] group-hover:text-white transition-colors">
                {sig.asset_code || sig.asset || 'BİLİNMEYEN'}
              </span>
              {sig.confidence && (
                <span className="px-1.5 py-0.5 rounded bg-white/5 text-[10px] text-[var(--color-text-muted)] border border-white/10 flex items-center gap-1" title="Güven Skoru">
                  <Zap size={12} className="text-[var(--color-primary)]" aria-hidden="true" />
                  %{sig.confidence}
                </span>
              )}
            </div>
            <div className="text-[10px] text-[var(--color-text-secondary)] font-medium uppercase tracking-wider mt-0.5">{new Date(sig.created_at || Date.now()).toLocaleString('tr-TR')}</div>
          </div>
          
          <div className={`flex items-center gap-1 px-2.5 py-1 rounded-md text-xs uppercase tracking-widest font-bold border ${isBuy ? 'bg-[var(--color-success)]/10 text-[var(--color-success)] border-[var(--color-success)]/20 shadow-[0_0_10px_rgba(8,153,129,0.15)]' : 'bg-[var(--color-danger)]/10 text-[var(--color-danger)] border-[var(--color-danger)]/20 shadow-[0_0_10px_rgba(242,54,69,0.15)]'}`}>
            {isBuy ? <TrendingUp size={14} aria-hidden="true" /> : <TrendingDown size={14} aria-hidden="true" />}
            {sig.action}
          </div>
        </div>
        
        <div className="text-xs text-[var(--color-text-muted)] leading-relaxed mb-4 pl-1 line-clamp-3">
          {msg}
        </div>
        
        <div className="flex justify-end mt-auto">
          <div className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold rounded-md border border-white/10 text-[var(--color-text-secondary)] group-hover:text-white group-hover:bg-white/10 transition-colors">
            <Zap size={14} aria-hidden="true" />
            Hızlı İşlem
          </div>
        </div>
      </div>
    );
  };

  return (
    <Card title="Active Signals" className="md:col-span-3 min-h-[200px]">
      <div className="space-y-6">
        {rebalanceSigs.length > 0 && (
          <section aria-label="Portfolio Rebalancing Signals">
            <h4 className="text-sm font-semibold text-[var(--color-danger)] mb-3 pb-1 border-b border-white/10">🚨 Portfolio Rebalancing</h4>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {rebalanceSigs.map(renderSig)}
            </div>
          </section>
        )}
        {oppSigs.length > 0 && (
          <section aria-label="Market Opportunities Signals">
            <h4 className="text-sm font-semibold text-[var(--color-primary)] mb-3 pb-1 border-b border-white/10">💡 Market Opportunities</h4>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {oppSigs.map(renderSig)}
            </div>
          </section>
        )}
      </div>
    </Card>
  );
}
