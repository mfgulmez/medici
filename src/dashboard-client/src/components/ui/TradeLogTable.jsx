import React, { useState } from 'react';

export function TradeLogTable({ trades }) {
  const [page, setPage] = useState(0);
  const rowsPerPage = 15;
  
  if (!trades || trades.length === 0) {
    return <div className="text-gray-400 text-sm p-4 text-center">İşlem geçmişi bulunamadı.</div>;
  }

  const totalPages = Math.ceil(trades.length / rowsPerPage);
  const currentTrades = trades.slice(page * rowsPerPage, (page + 1) * rowsPerPage);

  const formatQuantity = (qty) => {
    const num = parseFloat(qty || 0);
    if (Number.isInteger(num)) {
      return num.toLocaleString('tr-TR');
    }
    return num.toLocaleString('tr-TR', { minimumFractionDigits: 2, maximumFractionDigits: 4 });
  };

  const getSettlementLag = (tradeDateStr, settleDateStr) => {
    if (!settleDateStr || tradeDateStr === settleDateStr) {
      return 0;
    }
    try {
      const t = new Date(tradeDateStr);
      const s = new Date(settleDateStr);
      const diffTime = Math.abs(s - t);
      return Math.round(diffTime / (1000 * 60 * 60 * 24));
    } catch {
      return 1;
    }
  };

  return (
    <div className="w-full">
      <div className="overflow-x-auto">
        <table className="w-full text-xs text-left">
          <thead className="text-[11px] text-[var(--color-text-secondary)] uppercase bg-black/30 border-b border-white/5">
            <tr>
              <th className="px-3 py-2.5">İşlem Tarihi</th>
              <th className="px-3 py-2.5">Valör (Takas)</th>
              <th className="px-3 py-2.5">Varlık</th>
              <th className="px-3 py-2.5">İşlem / Tip</th>
              <th className="px-3 py-2.5 text-right">Adet</th>
              <th className="px-3 py-2.5 text-right">Fiyat</th>
              <th className="px-3 py-2.5 text-right">Komisyon</th>
              <th className="px-3 py-2.5 text-right">Stopaj</th>
              <th className="px-3 py-2.5 text-right">Net P&L</th>
            </tr>
          </thead>
          <tbody>
            {currentTrades.map((t, idx) => {
              const isBuy = t.action?.toUpperCase() === 'BUY';
              const pnl = t.pnl;
              const pnlPct = t.pnl_pct;
              const lag = getSettlementLag(t.trade_date, t.settlement_date);

              let pnlDisplay = '-';
              if (pnl !== null && pnl !== undefined) {
                const pnlVal = parseFloat(pnl);
                const pnlStr = (pnlVal > 0 ? '+' : '') + '₺' + pnlVal.toLocaleString('tr-TR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
                if (pnlPct !== null && pnlPct !== undefined) {
                  const pctVal = parseFloat(pnlPct);
                  const pctStr = (pctVal > 0 ? '+' : '') + pctVal.toFixed(2) + '%';
                  pnlDisplay = `${pnlStr} (${pctStr})`;
                } else {
                  pnlDisplay = pnlStr;
                }
              }

              const stopajVal = parseFloat(t.stopaj || 0);

              return (
                <tr key={idx} className="border-b border-white/5 hover:bg-white/5 transition-colors">
                  <td className="px-3 py-2 font-mono text-gray-300">{t.trade_date}</td>
                  <td className="px-3 py-2">
                    {lag === 0 || !t.settlement_date ? (
                      <span className="px-1.5 py-0.5 text-[10px] rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 font-mono">T+0</span>
                    ) : (
                      <div className="flex items-center gap-1.5">
                        <span className="font-mono text-gray-300">{t.settlement_date}</span>
                        <span className="px-1 py-0.2 text-[9px] rounded bg-slate-700/60 text-slate-300 font-mono">T+{lag}</span>
                      </div>
                    )}
                  </td>
                  <td className="px-3 py-2 font-bold text-white tracking-wide">{t.asset_code}</td>
                  <td className="px-3 py-2">
                    {isBuy ? (
                      <span className="font-semibold text-emerald-400">ALIM</span>
                    ) : t.reason === 'TRAILING_STOP' ? (
                      <div className="flex items-center gap-1.5">
                        <span className="font-semibold text-rose-400">SATIM</span>
                        <span className="text-[10px] px-1.5 py-0.5 rounded bg-amber-500/15 text-amber-300 border border-amber-500/30 font-medium">İzsüren Stop</span>
                      </div>
                    ) : t.reason === 'HARD_STOP' ? (
                      <div className="flex items-center gap-1.5">
                        <span className="font-semibold text-rose-400">SATIM</span>
                        <span className="text-[10px] px-1.5 py-0.5 rounded bg-rose-500/15 text-rose-300 border border-rose-500/30 font-medium">ATR Stop</span>
                      </div>
                    ) : (
                      <span className="font-semibold text-rose-400">SATIM</span>
                    )}
                  </td>
                  <td className="px-3 py-2 text-right font-mono">{formatQuantity(t.quantity)}</td>
                  <td className="px-3 py-2 text-right font-mono">₺{(parseFloat(t.execution_price || t.price || 0)).toFixed(2)}</td>
                  <td className="px-3 py-2 text-right font-mono text-gray-400">₺{(parseFloat(t.commission || 0)).toFixed(2)}</td>
                  <td className="px-3 py-2 text-right font-mono">
                    {stopajVal > 0 ? (
                      <span className="text-amber-400">₺{stopajVal.toFixed(2)}</span>
                    ) : (
                      <span className="text-gray-500" title="0% Hisse / Fon Stopaj Muafiyeti">-</span>
                    )}
                  </td>
                  <td className={`px-3 py-2 text-right font-mono font-bold ${pnl !== null && pnl !== undefined ? (parseFloat(pnl) > 0 ? 'text-emerald-400' : parseFloat(pnl) < 0 ? 'text-rose-400' : 'text-gray-400') : 'text-gray-400'}`}>
                    {pnlDisplay}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <div className="flex justify-between items-center p-3 border-t border-white/5 bg-black/20 text-xs">
        <button 
          disabled={page === 0} 
          onClick={() => setPage(p => p - 1)}
          className="px-3 py-1 bg-white/5 hover:bg-white/10 rounded disabled:opacity-50 text-white cursor-pointer transition-colors"
        >
          Önceki
        </button>
        <span className="text-gray-400">Sayfa {page + 1} / {totalPages}</span>
        <button 
          disabled={page >= totalPages - 1} 
          onClick={() => setPage(p => p + 1)}
          className="px-3 py-1 bg-white/5 hover:bg-white/10 rounded disabled:opacity-50 text-white cursor-pointer transition-colors"
        >
          Sonraki
        </button>
      </div>
    </div>
  );
}
