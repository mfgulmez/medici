import React, { useState, useRef, useEffect } from 'react';
import { Trash2, Pencil, Check, X } from 'lucide-react';

export interface BacktestHistoryListProps {
  history?: any[] | null;
  isLoading?: boolean;
  mode?: string;
  selectedHistoryId?: string | number | null;
  compareIds?: Array<string | number>;
  onSelect: (id: string | number) => void;
  onToggleCompare?: (id: string | number) => void;
  onDelete?: (id: string | number) => void;
  onRename?: (id: string | number, newLabel: string) => Promise<void> | void;
}

function formatDateTime(dateStr?: string | null): string {
  if (!dateStr) return '';
  const d = new Date(dateStr);
  if (isNaN(d.getTime())) return String(dateStr);
  const pad = (n: number) => String(n).padStart(2, '0');
  const day = pad(d.getDate());
  const month = pad(d.getMonth() + 1);
  const year = d.getFullYear();
  const hours = pad(d.getHours());
  const minutes = pad(d.getMinutes());
  return `${day}.${month}.${year} ${hours}:${minutes}`;
}

function resolveFunds(h: any): string {
  if (h.funds) {
    return Array.isArray(h.funds) ? h.funds.join(', ') : String(h.funds);
  }
  if (h.config?.funds_to_trade && h.config.funds_to_trade.length > 0) {
    return h.config.funds_to_trade.join(', ');
  }
  if (h.config?.benchmark_tickers && h.config.benchmark_tickers.length > 0) {
    return h.config.benchmark_tickers.join(', ');
  }
  if (h.id && typeof h.id === 'string') {
    const parts = h.id.split('_');
    if (parts.length >= 4 && parts[0] === 'bt') {
      return parts[3];
    }
    if (parts.length >= 3) {
      return parts[2];
    }
  }
  return 'mixed';
}

export function BacktestHistoryList({
  history,
  isLoading,
  mode,
  selectedHistoryId,
  compareIds = [],
  onSelect,
  onToggleCompare,
  onDelete,
  onRename,
}: BacktestHistoryListProps) {
  const [editingId, setEditingId] = useState<string | number | null>(null);
  const [editValue, setEditValue] = useState('');
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (editingId && inputRef.current) {
      inputRef.current.focus();
      inputRef.current.select();
    }
  }, [editingId]);

  const handleStartRename = (e: React.MouseEvent, item: any, currentTitle?: string) => {
    e.stopPropagation();
    setEditingId(item.id);
    setEditValue(item.label || currentTitle || '');
  };

  const handleSaveRename = async (e: React.SyntheticEvent | null, id: string | number) => {
    if (e) e.stopPropagation();
    if (onRename) {
      await onRename(id, editValue.trim());
    }
    setEditingId(null);
  };

  const handleCancelRename = (e?: React.SyntheticEvent) => {
    if (e) e.stopPropagation();
    setEditingId(null);
    setEditValue('');
  };

  if (isLoading) {
    return (
      <div className="space-y-2">
        <div className="h-10 animate-pulse rounded bg-surface-subtle"></div>
        <div className="h-10 animate-pulse rounded bg-surface-subtle"></div>
      </div>
    );
  }

  if (!history || history.length === 0) {
    return (
      <div className="py-4 text-center text-xs text-text-muted">
        {mode === 'optimize'
          ? 'Kayıtlı optimizasyon çalışması yok.'
          : 'Kayıtlı geçmiş test bulunamadı.'}
      </div>
    );
  }

  return (
    <div className="space-y-2 pr-1">
      {history.map((h, i) => {
        const isSelected =
          mode === 'compare' ? compareIds.includes(h.id) : selectedHistoryId === h.id;
        const runDate = h.run_date || h.saved_at;
        const isEditing = editingId === h.id;

        if (mode === 'optimize') {
          const method = h.method || 'grid';
          const bestScore = h.best_score ?? 0;
          const combinations = h.total_combinations_tested || 0;
          const isSig = h.is_statistically_significant;
          const title = h.label || formatDateTime(runDate) || 'Optimizasyon';

          return (
            <div
              key={h.id || i}
              className={`group relative cursor-pointer rounded-xl border p-2.5 text-xs transition-colors ${
                isSelected
                  ? 'border-warning-border bg-warning-subtle'
                  : 'border-border-card bg-surface-card hover:border-border-card-hover hover:bg-surface-card-hover'
              }`}
              onClick={() => {
                if (!isEditing) onSelect(h.id);
              }}
            >
              {isEditing ? (
                <div className="mb-1 flex items-center gap-1" onClick={(e) => e.stopPropagation()}>
                  <input
                    ref={inputRef}
                    type="text"
                    value={editValue}
                    onChange={(e) => setEditValue(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter') handleSaveRename(e, h.id);
                      if (e.key === 'Escape') handleCancelRename(e);
                    }}
                    placeholder="İsim girin..."
                    className="w-full rounded-md border border-warning-border bg-surface-input px-2 py-0.5 text-xs text-text-main focus:ring-1 focus:ring-warning focus:outline-none"
                  />
                  <button
                    type="button"
                    title="Kaydet"
                    aria-label="Kaydet"
                    className="rounded bg-success-muted p-1 text-success hover:bg-success/20 cursor-pointer"
                    onClick={(e) => handleSaveRename(e, h.id)}
                  >
                    <Check className="h-3.5 w-3.5" />
                  </button>
                  <button
                    type="button"
                    title="İptal"
                    aria-label="İptal"
                    className="rounded bg-surface-subtle p-1 text-text-muted hover:bg-surface-subtle-hover cursor-pointer"
                    onClick={handleCancelRename}
                  >
                    <X className="h-3.5 w-3.5" />
                  </button>
                </div>
              ) : (
                <div className="mb-1 flex items-center justify-between">
                  <span
                    className="mr-1 flex items-center gap-1.5 truncate text-xs font-bold text-text-main"
                    title={title}
                  >
                    <span className="shrink-0 rounded bg-warning-muted px-1.5 py-0.5 font-mono text-2xs text-warning uppercase">
                      {method.slice(0, 4)}
                    </span>
                    <span className="truncate">{title}</span>
                  </span>
                  <div className="flex shrink-0 items-center gap-1.5">
                    <span className="text-xs font-bold text-warning font-mono">
                      {h.objective === 'return'
                        ? `%${bestScore.toFixed(1)}`
                        : `SR ${bestScore.toFixed(2)}`}
                    </span>
                    {onRename && (
                      <button
                        type="button"
                        aria-label="Optimizasyon kaydını yeniden adlandır"
                        title="Yeniden adlandır"
                        className="cursor-pointer rounded p-0.5 text-text-muted opacity-60 transition-opacity group-hover:opacity-100 hover:text-primary"
                        onClick={(e) => handleStartRename(e, h, title)}
                      >
                        <Pencil className="h-3.5 w-3.5" />
                      </button>
                    )}
                    {onDelete && (
                      <button
                        type="button"
                        aria-label="Optimizasyon kaydını sil"
                        title="Kaydı sil"
                        className="cursor-pointer rounded p-0.5 text-text-muted opacity-60 transition-opacity group-hover:opacity-100 hover:text-danger"
                        onClick={(e) => {
                          e.stopPropagation();
                          onDelete(h.id);
                        }}
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    )}
                  </div>
                </div>
              )}
              <div className="flex items-center justify-between text-2xs text-text-muted">
                <span>
                  {combinations} kombinasyon{' '}
                  {h.plateau_breadth !== undefined && h.plateau_breadth !== null
                    ? `• 🏔️ %${(Number(h.plateau_breadth) * 100).toFixed(0)}`
                    : ''}
                  {h.label && runDate ? `• ${formatDateTime(runDate)}` : ''}
                </span>
                {isSig !== undefined && (
                  <span className={isSig ? 'text-success' : 'text-text-muted'}>
                    {isSig ? '🟢 Anlamlı' : '🟡 Olasılık'}
                  </span>
                )}
              </div>
            </div>
          );
        }

        const totalReturn = h.metrics?.total_return_pct ?? h.total_return_pct;
        const startDate = h.config?.start_date || h.start_date;
        const endDate = h.config?.end_date || h.end_date;
        const funds = resolveFunds(h);
        const title = h.label || formatDateTime(runDate) || 'Backtest';
        const dateRange = startDate ? (endDate ? `${startDate} - ${endDate}` : startDate) : '';

        return (
          <div
            key={h.id || i}
            className={`group relative cursor-pointer rounded-xl border p-2.5 text-xs transition-colors ${
              isSelected
                ? 'border-primary/40 bg-primary-muted'
                : 'border-border-card bg-surface-card hover:border-border-card-hover hover:bg-surface-card-hover'
            }`}
            onClick={() => {
              if (isEditing) return;
              if (mode === 'compare') onToggleCompare?.(h.id);
              else onSelect(h.id);
            }}
          >
            {isEditing ? (
              <div className="mb-1 flex items-center gap-1" onClick={(e) => e.stopPropagation()}>
                <input
                  ref={inputRef}
                  type="text"
                  value={editValue}
                  onChange={(e) => setEditValue(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') handleSaveRename(e, h.id);
                    if (e.key === 'Escape') handleCancelRename(e);
                  }}
                  placeholder="İsim girin..."
                  className="w-full rounded-md border border-primary/50 bg-surface-input px-2 py-0.5 text-xs text-text-main focus:ring-1 focus:ring-primary focus:outline-none"
                />
                <button
                  type="button"
                  title="Kaydet"
                  aria-label="Kaydet"
                  className="rounded bg-success-muted p-1 text-success hover:bg-success/20 cursor-pointer"
                  onClick={(e) => handleSaveRename(e, h.id)}
                >
                  <Check className="h-3.5 w-3.5" />
                </button>
                <button
                  type="button"
                  title="İptal"
                  aria-label="İptal"
                  className="rounded bg-surface-subtle p-1 text-text-muted hover:bg-surface-subtle-hover cursor-pointer"
                  onClick={handleCancelRename}
                >
                  <X className="h-3.5 w-3.5" />
                </button>
              </div>
            ) : (
              <div className="mb-1 flex items-center justify-between">
                <span className="mr-1 truncate text-xs font-bold text-text-main" title={title}>
                  {title}
                </span>
                <div className="flex shrink-0 items-center gap-1.5">
                  <span
                    className={`font-mono text-xs font-bold ${
                      totalReturn > 0 ? 'text-success' : 'text-danger'
                    }`}
                  >
                    {totalReturn !== undefined && totalReturn !== null
                      ? `${totalReturn.toFixed(2)}%`
                      : '---'}
                  </span>
                  {onRename && (
                    <button
                      type="button"
                      aria-label="Backtest kaydını yeniden adlandır"
                      title="Yeniden adlandır"
                      className="cursor-pointer rounded p-0.5 text-text-muted opacity-60 transition-opacity group-hover:opacity-100 hover:text-primary"
                      onClick={(e) => handleStartRename(e, h, title)}
                    >
                      <Pencil className="h-3.5 w-3.5" />
                    </button>
                  )}
                  {onDelete && (
                    <button
                      type="button"
                      aria-label="Backtest kaydını sil"
                      title="Kaydı sil"
                      className="cursor-pointer rounded p-0.5 text-text-muted opacity-60 transition-opacity group-hover:opacity-100 hover:text-danger"
                      onClick={(e) => {
                        e.stopPropagation();
                        onDelete(h.id);
                      }}
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  )}
                </div>
              </div>
            )}
            <div className="line-clamp-1 text-2xs text-text-muted">
              {funds} {dateRange ? `| ${dateRange}` : ''}
            </div>
          </div>
        );
      })}
    </div>
  );
}
