import React, { useState } from 'react';

export function TradeLogTable({ trades }) {
  const [page, setPage] = useState(0);
  const rowsPerPage = 10;
  
  if (!trades || trades.length === 0) {
    return <div className="text-gray-400 text-sm p-4 text-center">İşlem geçmişi bulunamadı.</div>;
  }

  const totalPages = Math.ceil(trades.length / rowsPerPage);
  const currentTrades = trades.slice(page * rowsPerPage, (page + 1) * rowsPerPage);

  return (
    <div className="w-full">
      <div className="overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="text-xs text-[var(--color-text-secondary)] uppercase bg-black/20">
            <tr>
              <th className="px-4 py-2">Tarih</th>
              <th className="px-4 py-2">Varlık</th>
              <th className="px-4 py-2">İşlem</th>
              <th className="px-4 py-2 text-right">Adet</th>
              <th className="px-4 py-2 text-right">Fiyat</th>
              <th className="px-4 py-2 text-right">Komisyon</th>
              <th className="px-4 py-2 text-right">P&L</th>
            </tr>
          </thead>
          <tbody>
            {currentTrades.map((t, idx) => {
              const isBuy = t.action?.toUpperCase() === 'BUY';
              const pnl = t.pnl;
              const pnlPct = t.pnl_pct;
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

              return (
                <tr key={idx} className="border-b border-white/5 hover:bg-white/5">
                  <td className="px-4 py-2 text-gray-300">{t.trade_date}</td>
                  <td className="px-4 py-2 font-bold text-white">{t.asset_code}</td>
                  <td className={`px-4 py-2 font-bold ${isBuy ? 'text-green-500' : 'text-red-500'}`}>{t.action}</td>
                  <td className="px-4 py-2 text-right">{parseFloat(t.quantity).toFixed(2)}</td>
                  <td className="px-4 py-2 text-right">{(parseFloat(t.execution_price || t.price || 0)).toFixed(2)}</td>
                  <td className="px-4 py-2 text-right text-gray-400">{(parseFloat(t.commission || 0)).toFixed(2)}</td>
                  <td className={`px-4 py-2 text-right font-bold ${pnl > 0 ? 'text-green-500' : pnl < 0 ? 'text-red-500' : 'text-gray-400'}`}>
                    {pnlDisplay}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <div className="flex justify-between items-center p-4 border-t border-white/5 bg-black/10">
        <button 
          disabled={page === 0} 
          onClick={() => setPage(p => p - 1)}
          className="px-3 py-1 text-xs bg-white/5 hover:bg-white/10 rounded disabled:opacity-50 text-white cursor-pointer"
        >
          Önceki
        </button>
        <span className="text-xs text-gray-400">Sayfa {page + 1} / {totalPages}</span>
        <button 
          disabled={page >= totalPages - 1} 
          onClick={() => setPage(p => p + 1)}
          className="px-3 py-1 text-xs bg-white/5 hover:bg-white/10 rounded disabled:opacity-50 text-white cursor-pointer"
        >
          Sonraki
        </button>
      </div>
    </div>
  );
}
