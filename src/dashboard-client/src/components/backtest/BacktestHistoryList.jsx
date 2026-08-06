import React from 'react';

export function BacktestHistoryList({ history, isLoading, mode, selectedHistoryId, compareIds, onSelect, onToggleCompare }) {
  if (isLoading) {
    return (
      <div className="space-y-2">
         <div className="h-10 bg-white/5 rounded animate-pulse"></div>
         <div className="h-10 bg-white/5 rounded animate-pulse"></div>
      </div>
    );
  }

  if (!history || history.length === 0) {
    return <div className="text-sm text-[var(--color-text-muted)] text-center py-4">No past backtests found.</div>;
  }

  return (
    <div className="space-y-2 pr-1">
      {history.map((h, i) => {
        const isSelected = mode === 'compare' ? compareIds.includes(h.id) : selectedHistoryId === h.id;
        const runDate = h.run_date || h.saved_at;
        const totalReturn = h.metrics?.total_return_pct ?? h.total_return_pct;
        const startDate = h.config?.start_date || h.start_date;
        const funds = h.config?.funds_to_trade?.join(', ') || (h.id ? h.id.split('_')[2] : 'Unknown');
        
        return (
          <div 
            key={i} 
            className={`p-2 rounded-md border text-sm cursor-pointer transition-colors ${isSelected ? 'bg-[var(--color-primary)]/10 border-[var(--color-primary)]/40' : 'bg-black/20 border-white/5 hover:border-white/20'}`}
            onClick={() => {
              if (mode === 'compare') onToggleCompare(h.id);
              else onSelect(h.id);
            }}
          >
            <div className="flex justify-between items-center mb-1">
              <span className="font-bold text-[var(--color-text-main)] text-xs">
                {runDate ? new Date(runDate).toLocaleDateString() : 'Unknown Date'}
              </span>
              <span className={`text-xs font-bold ${totalReturn > 0 ? 'text-[var(--color-success)]' : 'text-[var(--color-danger)]'}`}>
                {totalReturn !== undefined && totalReturn !== null ? `${totalReturn.toFixed(2)}%` : '---'}
              </span>
            </div>
            <div className="text-[10px] text-[var(--color-text-muted)] line-clamp-1">
              {funds} | {startDate}
            </div>
          </div>
        );
      })}
    </div>
  );
}
