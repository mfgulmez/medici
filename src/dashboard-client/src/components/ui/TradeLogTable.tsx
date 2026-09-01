import React, { useState } from 'react';

export interface TradeLogItem {
  trade_date?: string;
  settlement_date?: string;
  asset_code?: string;
  action?: string;
  reason?: string;
  quantity?: string | number;
  price?: string | number;
  execution_price?: string | number;
  commission?: string | number;
  stopaj?: string | number;
  pnl?: string | number | null;
  pnl_pct?: string | number | null;
}

export interface TradeLogTableProps {
  trades?: TradeLogItem[] | null;
}

export function TradeLogTable({ trades }: TradeLogTableProps) {
  const [page, setPage] = useState(0);
  const rowsPerPage = 15;

  if (!trades || trades.length === 0) {
    return <div className="p-4 text-center text-sm text-gray-400">İşlem geçmişi bulunamadı.</div>;
  }

  const totalPages = Math.ceil(trades.length / rowsPerPage);
  const currentTrades = trades.slice(page * rowsPerPage, (page + 1) * rowsPerPage);

  const formatQuantity = (qty?: string | number) => {
    const num = parseFloat(String(qty || 0));
    if (Number.isInteger(num)) {
      return num.toLocaleString('tr-TR');
    }
    return num.toLocaleString('tr-TR', { minimumFractionDigits: 2, maximumFractionDigits: 4 });
  };

  const getSettlementLag = (tradeDateStr?: string, settleDateStr?: string) => {
    if (!settleDateStr || !tradeDateStr || tradeDateStr === settleDateStr) {
      return 0;
    }
    try {
      const t = new Date(tradeDateStr);
      const s = new Date(settleDateStr);
      const diffTime = Math.abs(s.getTime() - t.getTime());
      return Math.round(diffTime / (1000 * 60 * 60 * 24));
    } catch {
      return 1;
    }
  };

  return (
    <div className="w-full">
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="text-text-secondary border-b border-white/5 bg-black/30 text-[11px] uppercase">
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
                const pnlVal = parseFloat(String(pnl));
                const pnlStr =
                  (pnlVal > 0 ? '+' : '') +
                  '₺' +
                  pnlVal.toLocaleString('tr-TR', {
                    minimumFractionDigits: 2,
                    maximumFractionDigits: 2,
                  });
                if (pnlPct !== null && pnlPct !== undefined) {
                  const pctVal = parseFloat(String(pnlPct));
                  const pctStr = (pctVal > 0 ? '+' : '') + pctVal.toFixed(2) + '%';
                  pnlDisplay = `${pnlStr} (${pctStr})`;
                } else {
                  pnlDisplay = pnlStr;
                }
              }

              const stopajVal = parseFloat(String(t.stopaj || 0));

              return (
                <tr
                  key={idx}
                  className="border-b border-white/5 transition-colors hover:bg-white/5"
                >
                  <td className="px-3 py-2 font-mono text-gray-300">{t.trade_date}</td>
                  <td className="px-3 py-2">
                    {lag === 0 || !t.settlement_date ? (
                      <span className="rounded border border-emerald-500/20 bg-emerald-500/10 px-1.5 py-0.5 font-mono text-[10px] text-emerald-400">
                        T+0
                      </span>
                    ) : (
                      <div className="flex items-center gap-1.5">
                        <span className="font-mono text-gray-300">{t.settlement_date}</span>
                        <span className="py-0.2 rounded bg-slate-700/60 px-1 font-mono text-[9px] text-slate-300">
                          T+{lag}
                        </span>
                      </div>
                    )}
                  </td>
                  <td className="px-3 py-2 font-bold tracking-wide text-white">{t.asset_code}</td>
                  <td className="px-3 py-2">
                    {isBuy ? (
                      <span className="font-semibold text-emerald-400">ALIM</span>
                    ) : t.reason === 'TRAILING_STOP' ? (
                      <div className="flex items-center gap-1.5">
                        <span className="font-semibold text-rose-400">SATIM</span>
                        <span className="rounded border border-amber-500/30 bg-amber-500/15 px-1.5 py-0.5 text-[10px] font-medium text-amber-300">
                          İzsüren Stop
                        </span>
                      </div>
                    ) : t.reason === 'HARD_STOP' ? (
                      <div className="flex items-center gap-1.5">
                        <span className="font-semibold text-rose-400">SATIM</span>
                        <span className="rounded border border-rose-500/30 bg-rose-500/15 px-1.5 py-0.5 text-[10px] font-medium text-rose-300">
                          ATR Stop
                        </span>
                      </div>
                    ) : (
                      <span className="font-semibold text-rose-400">SATIM</span>
                    )}
                  </td>
                  <td className="px-3 py-2 text-right font-mono">{formatQuantity(t.quantity)}</td>
                  <td className="px-3 py-2 text-right font-mono">
                    ₺{parseFloat(String(t.execution_price || t.price || 0)).toFixed(2)}
                  </td>
                  <td className="px-3 py-2 text-right font-mono text-gray-400">
                    ₺{parseFloat(String(t.commission || 0)).toFixed(2)}
                  </td>
                  <td className="px-3 py-2 text-right font-mono">
                    {stopajVal > 0 ? (
                      <span className="text-amber-400">₺{stopajVal.toFixed(2)}</span>
                    ) : (
                      <span className="text-gray-500" title="0% Hisse / Fon Stopaj Muafiyeti">
                        -
                      </span>
                    )}
                  </td>
                  <td
                    className={`px-3 py-2 text-right font-mono font-bold ${pnl !== null && pnl !== undefined ? (parseFloat(String(pnl)) > 0 ? 'text-emerald-400' : parseFloat(String(pnl)) < 0 ? 'text-rose-400' : 'text-gray-400') : 'text-gray-400'}`}
                  >
                    {pnlDisplay}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <div className="flex items-center justify-between border-t border-white/5 bg-black/20 p-3 text-xs">
        <button
          disabled={page === 0}
          onClick={() => setPage((p) => p - 1)}
          className="cursor-pointer rounded bg-white/5 px-3 py-1 text-white transition-colors hover:bg-white/10 disabled:opacity-50"
        >
          Önceki
        </button>
        <span className="text-gray-400">
          Sayfa {page + 1} / {totalPages}
        </span>
        <button
          disabled={page >= totalPages - 1}
          onClick={() => setPage((p) => p + 1)}
          className="cursor-pointer rounded bg-white/5 px-3 py-1 text-white transition-colors hover:bg-white/10 disabled:opacity-50"
        >
          Sonraki
        </button>
      </div>
    </div>
  );
}
