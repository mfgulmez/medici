import React, { useState, useRef, useEffect } from 'react';
import { Trash2, Pencil, Check, X } from 'lucide-react';

export function BacktestHistoryList({ 
  history, 
  isLoading, 
  mode, 
  selectedHistoryId, 
  compareIds, 
  onSelect, 
  onToggleCompare, 
  onDelete,
  onRename 
}) {
  const [editingId, setEditingId] = useState(null);
  const [editValue, setEditValue] = useState('');
  const inputRef = useRef(null);

  useEffect(() => {
    if (editingId && inputRef.current) {
      inputRef.current.focus();
      inputRef.current.select();
    }
  }, [editingId]);

  const handleStartRename = (e, item, currentTitle) => {
    e.stopPropagation();
    setEditingId(item.id);
    setEditValue(item.label || currentTitle || '');
  };

  const handleSaveRename = async (e, id) => {
    if (e) e.stopPropagation();
    if (onRename) {
      await onRename(id, editValue.trim());
    }
    setEditingId(null);
  };

  const handleCancelRename = (e) => {
    if (e) e.stopPropagation();
    setEditingId(null);
    setEditValue('');
  };

  if (isLoading) {
    return (
      <div className="space-y-2">
         <div className="h-10 bg-white/5 rounded animate-pulse"></div>
         <div className="h-10 bg-white/5 rounded animate-pulse"></div>
      </div>
    );
  }

  if (!history || history.length === 0) {
    return (
      <div className="text-sm text-[var(--color-text-muted)] text-center py-4">
        {mode === 'optimize' ? 'Kayıtlı optimizasyon çalışması yok.' : 'Kayıtlı geçmiş test bulunamadı.'}
      </div>
    );
  }

  return (
    <div className="space-y-2 pr-1">
      {history.map((h, i) => {
        const isSelected = mode === 'compare' ? compareIds.includes(h.id) : selectedHistoryId === h.id;
        const runDate = h.run_date || h.saved_at;
        const isEditing = editingId === h.id;

        if (mode === 'optimize') {
          const method = h.method || 'grid';
          const bestScore = h.best_score ?? 0;
          const combinations = h.total_combinations_tested || 0;
          const isSig = h.is_statistically_significant;
          const title = h.label || (runDate ? new Date(runDate).toLocaleDateString() : 'Optimizasyon');

          return (
            <div
              key={h.id || i}
              className={`group p-2.5 rounded-md border text-sm cursor-pointer transition-colors relative ${
                isSelected
                  ? 'bg-[var(--color-warning)]/15 border-[var(--color-warning)]/50'
                  : 'bg-black/20 border-white/5 hover:border-white/20'
              }`}
              onClick={() => {
                if (!isEditing) onSelect(h.id);
              }}
            >
              {isEditing ? (
                <div className="flex items-center gap-1 mb-1" onClick={(e) => e.stopPropagation()}>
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
                    className="w-full bg-black/50 border border-yellow-500/50 rounded px-2 py-0.5 text-xs text-white focus:outline-none focus:ring-1 focus:ring-yellow-400"
                  />
                  <button
                    type="button"
                    title="Kaydet"
                    aria-label="Kaydet"
                    className="p-1 rounded bg-green-500/20 text-green-400 hover:bg-green-500/30"
                    onClick={(e) => handleSaveRename(e, h.id)}
                  >
                    <Check className="w-3.5 h-3.5" />
                  </button>
                  <button
                    type="button"
                    title="İptal"
                    aria-label="İptal"
                    className="p-1 rounded bg-white/10 text-gray-400 hover:bg-white/20"
                    onClick={handleCancelRename}
                  >
                    <X className="w-3.5 h-3.5" />
                  </button>
                </div>
              ) : (
                <div className="flex justify-between items-center mb-1">
                  <span className="font-bold text-[var(--color-text-main)] text-xs flex items-center gap-1.5 truncate mr-1" title={title}>
                    <span className="text-[10px] uppercase px-1 py-0.5 rounded bg-[var(--color-warning)]/20 text-[var(--color-warning)] font-mono flex-shrink-0">
                      {method.slice(0, 4)}
                    </span>
                    <span className="truncate">{title}</span>
                  </span>
                  <div className="flex items-center gap-1.5 flex-shrink-0">
                    <span className="text-xs font-bold text-[var(--color-warning)]">
                      {h.objective === 'return' ? `%${bestScore.toFixed(1)}` : `SR ${bestScore.toFixed(2)}`}
                    </span>
                    {onRename && (
                      <button
                        type="button"
                        aria-label="Optimizasyon kaydını yeniden adlandır"
                        title="Yeniden adlandır"
                        className="opacity-0 group-hover:opacity-100 hover:text-blue-400 text-gray-400 transition-opacity p-0.5 rounded hover:bg-white/10"
                        onClick={(e) => handleStartRename(e, h, title)}
                      >
                        <Pencil className="w-3.5 h-3.5" />
                      </button>
                    )}
                    {onDelete && (
                      <button
                        type="button"
                        aria-label="Optimizasyon kaydını sil"
                        title="Kaydı sil"
                        className="opacity-0 group-hover:opacity-100 hover:text-red-400 text-gray-500 transition-opacity p-0.5 rounded hover:bg-white/10"
                        onClick={(e) => {
                          e.stopPropagation();
                          onDelete(h.id);
                        }}
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    )}
                  </div>
                </div>
              )}
              <div className="flex justify-between items-center text-[10px] text-[var(--color-text-muted)]">
                <span>{combinations} kombinasyon {h.label && runDate ? `• ${new Date(runDate).toLocaleDateString()}` : ''}</span>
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
        const funds = h.config?.funds_to_trade?.join(', ') || (h.id ? h.id.split('_')[2] : 'Unknown');
        const title = h.label || (runDate ? new Date(runDate).toLocaleDateString() : 'Backtest');

        return (
          <div 
            key={h.id || i} 
            className={`group p-2 rounded-md border text-sm cursor-pointer transition-colors relative ${isSelected ? 'bg-[var(--color-primary)]/10 border-[var(--color-primary)]/40' : 'bg-black/20 border-white/5 hover:border-white/20'}`}
            onClick={() => {
              if (isEditing) return;
              if (mode === 'compare') onToggleCompare(h.id);
              else onSelect(h.id);
            }}
          >
            {isEditing ? (
              <div className="flex items-center gap-1 mb-1" onClick={(e) => e.stopPropagation()}>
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
                  className="w-full bg-black/50 border border-blue-500/50 rounded px-2 py-0.5 text-xs text-white focus:outline-none focus:ring-1 focus:ring-blue-400"
                />
                <button
                  type="button"
                  title="Kaydet"
                  aria-label="Kaydet"
                  className="p-1 rounded bg-green-500/20 text-green-400 hover:bg-green-500/30"
                  onClick={(e) => handleSaveRename(e, h.id)}
                >
                  <Check className="w-3.5 h-3.5" />
                </button>
                <button
                  type="button"
                  title="İptal"
                  aria-label="İptal"
                  className="p-1 rounded bg-white/10 text-gray-400 hover:bg-white/20"
                  onClick={handleCancelRename}
                >
                  <X className="w-3.5 h-3.5" />
                </button>
              </div>
            ) : (
              <div className="flex justify-between items-center mb-1">
                <span className="font-bold text-[var(--color-text-main)] text-xs truncate mr-1" title={title}>
                  {title}
                </span>
                <div className="flex items-center gap-1.5 flex-shrink-0">
                  <span className={`text-xs font-bold ${totalReturn > 0 ? 'text-[var(--color-success)]' : 'text-[var(--color-danger)]'}`}>
                    {totalReturn !== undefined && totalReturn !== null ? `${totalReturn.toFixed(2)}%` : '---'}
                  </span>
                  {onRename && (
                    <button
                      type="button"
                      aria-label="Backtest kaydını yeniden adlandır"
                      title="Yeniden adlandır"
                      className="opacity-0 group-hover:opacity-100 hover:text-blue-400 text-gray-400 transition-opacity p-0.5 rounded hover:bg-white/10"
                      onClick={(e) => handleStartRename(e, h, title)}
                    >
                      <Pencil className="w-3.5 h-3.5" />
                    </button>
                  )}
                  {onDelete && (
                    <button
                      type="button"
                      aria-label="Backtest kaydını sil"
                      title="Kaydı sil"
                      className="opacity-0 group-hover:opacity-100 hover:text-red-400 text-gray-500 transition-opacity p-0.5 rounded hover:bg-white/10"
                      onClick={(e) => {
                        e.stopPropagation();
                        onDelete(h.id);
                      }}
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  )}
                </div>
              </div>
            )}
            <div className="text-[10px] text-[var(--color-text-muted)] line-clamp-1">
              {funds} | {h.label && runDate ? new Date(runDate).toLocaleDateString() : startDate}
            </div>
          </div>
        );
      })}
    </div>
  );
}


