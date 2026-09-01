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
        <div className="h-10 animate-pulse rounded bg-white/5"></div>
        <div className="h-10 animate-pulse rounded bg-white/5"></div>
      </div>
    );
  }

  if (!history || history.length === 0) {
    return (
      <div className="py-4 text-center text-sm text-[var(--color-text-muted)]">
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
          const title =
            h.label || (runDate ? new Date(runDate).toLocaleDateString() : 'Optimizasyon');

          return (
            <div
              key={h.id || i}
              className={`group relative cursor-pointer rounded-md border p-2.5 text-sm transition-colors ${
                isSelected
                  ? 'border-[var(--color-warning)]/50 bg-[var(--color-warning)]/15'
                  : 'border-white/5 bg-black/20 hover:border-white/20'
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
                    className="w-full rounded border border-yellow-500/50 bg-black/50 px-2 py-0.5 text-xs text-white focus:ring-1 focus:ring-yellow-400 focus:outline-none"
                  />
                  <button
                    type="button"
                    title="Kaydet"
                    aria-label="Kaydet"
                    className="rounded bg-green-500/20 p-1 text-green-400 hover:bg-green-500/30"
                    onClick={(e) => handleSaveRename(e, h.id)}
                  >
                    <Check className="h-3.5 w-3.5" />
                  </button>
                  <button
                    type="button"
                    title="İptal"
                    aria-label="İptal"
                    className="rounded bg-white/10 p-1 text-gray-400 hover:bg-white/20"
                    onClick={handleCancelRename}
                  >
                    <X className="h-3.5 w-3.5" />
                  </button>
                </div>
              ) : (
                <div className="mb-1 flex items-center justify-between">
                  <span
                    className="mr-1 flex items-center gap-1.5 truncate text-xs font-bold text-[var(--color-text-main)]"
                    title={title}
                  >
                    <span className="flex-shrink-0 rounded bg-[var(--color-warning)]/20 px-1 py-0.5 font-mono text-[10px] text-[var(--color-warning)] uppercase">
                      {method.slice(0, 4)}
                    </span>
                    <span className="truncate">{title}</span>
                  </span>
                  <div className="flex flex-shrink-0 items-center gap-1.5">
                    <span className="text-xs font-bold text-[var(--color-warning)]">
                      {h.objective === 'return'
                        ? `%${bestScore.toFixed(1)}`
                        : `SR ${bestScore.toFixed(2)}`}
                    </span>
                    {onRename && (
                      <button
                        type="button"
                        aria-label="Optimizasyon kaydını yeniden adlandır"
                        title="Yeniden adlandır"
                        className="rounded p-0.5 text-gray-400 opacity-0 transition-opacity group-hover:opacity-100 hover:bg-white/10 hover:text-blue-400"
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
                        className="rounded p-0.5 text-gray-500 opacity-0 transition-opacity group-hover:opacity-100 hover:bg-white/10 hover:text-red-400"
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
              <div className="flex items-center justify-between text-[10px] text-[var(--color-text-muted)]">
                <span>
                  {combinations} kombinasyon{' '}
                  {h.label && runDate ? `• ${new Date(runDate).toLocaleDateString()}` : ''}
                </span>
                {isSig !== undefined && (
                  <span className={isSig ? 'text-[var(--color-success)]' : 'text-gray-400'}>
                    {isSig ? '🟢 Anlamlı' : '🟡 Olasılık'}
                  </span>
                )}
              </div>
            </div>
          );
        }

        const totalReturn = h.metrics?.total_return_pct ?? h.total_return_pct;
        const startDate = h.config?.start_date || h.start_date;
        const funds =
          h.config?.funds_to_trade?.join(', ') || (h.id ? h.id.split('_')[2] : 'Unknown');
        const title = h.label || (runDate ? new Date(runDate).toLocaleDateString() : 'Backtest');

        return (
          <div
            key={h.id || i}
            className={`group relative cursor-pointer rounded-md border p-2 text-sm transition-colors ${isSelected ? 'border-[var(--color-primary)]/40 bg-[var(--color-primary)]/10' : 'border-white/5 bg-black/20 hover:border-white/20'}`}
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
                  className="w-full rounded border border-blue-500/50 bg-black/50 px-2 py-0.5 text-xs text-white focus:ring-1 focus:ring-blue-400 focus:outline-none"
                />
                <button
                  type="button"
                  title="Kaydet"
                  aria-label="Kaydet"
                  className="rounded bg-green-500/20 p-1 text-green-400 hover:bg-green-500/30"
                  onClick={(e) => handleSaveRename(e, h.id)}
                >
                  <Check className="h-3.5 w-3.5" />
                </button>
                <button
                  type="button"
                  title="İptal"
                  aria-label="İptal"
                  className="rounded bg-white/10 p-1 text-gray-400 hover:bg-white/20"
                  onClick={handleCancelRename}
                >
                  <X className="h-3.5 w-3.5" />
                </button>
              </div>
            ) : (
              <div className="mb-1 flex items-center justify-between">
                <span
                  className="mr-1 truncate text-xs font-bold text-[var(--color-text-main)]"
                  title={title}
                >
                  {title}
                </span>
                <div className="flex flex-shrink-0 items-center gap-1.5">
                  <span
                    className={`text-xs font-bold ${totalReturn > 0 ? 'text-[var(--color-success)]' : 'text-[var(--color-danger)]'}`}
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
                      className="rounded p-0.5 text-gray-400 opacity-0 transition-opacity group-hover:opacity-100 hover:bg-white/10 hover:text-blue-400"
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
                      className="rounded p-0.5 text-gray-500 opacity-0 transition-opacity group-hover:opacity-100 hover:bg-white/10 hover:text-red-400"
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
            <div className="line-clamp-1 text-[10px] text-[var(--color-text-muted)]">
              {funds} | {h.label && runDate ? new Date(runDate).toLocaleDateString() : startDate}
            </div>
          </div>
        );
      })}
    </div>
  );
}
