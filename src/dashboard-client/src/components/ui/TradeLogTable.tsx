import React, { useState } from 'react';
import { Skeleton } from './Skeleton';
import { StateView } from './StateView';
import { Button } from './Button';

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
  isLoading?: boolean;
}

export function TradeLogTable({ trades, isLoading = false }: TradeLogTableProps) {
  const [page, setPage] = useState(0);
  const rowsPerPage = 15;

  if (isLoading) {
    return (
      <div className="space-y-2 p-3">
        {Array.from({ length: 5 }).map((_, i) => (
          <Skeleton key={i} variant="table-row" className="h-9 w-full" />
        ))}
      </div>
    );
  }

  if (!trades || trades.length === 0) {
    return (
      <StateView
        isEmpty
        emptyTitle="İşlem Geçmişi Yok"
        emptyMessage="Bu strateji çalışması için kaydedilmiş işlem bulunamadı."
      >
        <div />
      </StateView>
    );
  }

  const totalPages = Math.max(1, Math.ceil(trades.length / rowsPerPage));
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
          <thead className="border-border-card bg-surface-subtle text-2xs text-text-secondary border-b font-bold uppercase">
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
                  className="border-border-subtle hover:bg-surface-subtle-hover border-b transition-colors"
                >
                  <td className="text-text-secondary px-3 py-2 font-mono">{t.trade_date}</td>
                  <td className="px-3 py-2">
                    {lag === 0 || !t.settlement_date ? (
                      <span className="border-success-border bg-success-muted text-2xs text-success rounded border px-1.5 py-0.5 font-mono font-semibold">
                        T+0
                      </span>
                    ) : (
                      <div className="flex items-center gap-1.5">
                        <span className="text-text-secondary font-mono">{t.settlement_date}</span>
                        <span className="bg-surface-subtle text-2xs text-text-muted rounded px-1 py-0.5 font-mono">
                          T+{lag}
                        </span>
                      </div>
                    )}
                  </td>
                  <td className="text-text-main px-3 py-2 font-bold tracking-wide">
                    {t.asset_code}
                  </td>
                  <td className="px-3 py-2">
                    {isBuy ? (
                      <span className="text-success font-semibold">ALIM</span>
                    ) : t.reason === 'TRAILING_STOP' ? (
                      <div className="flex items-center gap-1.5">
                        <span className="text-danger font-semibold">SATIM</span>
                        <span className="border-warning-border bg-warning-muted text-2xs text-warning rounded border px-1.5 py-0.5 font-medium">
                          İzsüren Stop
                        </span>
                      </div>
                    ) : t.reason === 'HARD_STOP' ? (
                      <div className="flex items-center gap-1.5">
                        <span className="text-danger font-semibold">SATIM</span>
                        <span className="border-danger-border bg-danger-muted text-2xs text-danger rounded border px-1.5 py-0.5 font-medium">
                          ATR Stop
                        </span>
                      </div>
                    ) : (
                      <span className="text-danger font-semibold">SATIM</span>
                    )}
                  </td>
                  <td className="px-3 py-2 text-right font-mono">{formatQuantity(t.quantity)}</td>
                  <td className="px-3 py-2 text-right font-mono">
                    ₺{parseFloat(String(t.execution_price || t.price || 0)).toFixed(2)}
                  </td>
                  <td className="text-text-muted px-3 py-2 text-right font-mono">
                    ₺{parseFloat(String(t.commission || 0)).toFixed(2)}
                  </td>
                  <td className="px-3 py-2 text-right font-mono">
                    {stopajVal > 0 ? (
                      <span className="text-warning">₺{stopajVal.toFixed(2)}</span>
                    ) : (
                      <span className="text-text-muted" title="0% Hisse / Fon Stopaj Muafiyeti">
                        -
                      </span>
                    )}
                  </td>
                  <td
                    className={`px-3 py-2 text-right font-mono font-bold ${
                      pnl !== null && pnl !== undefined
                        ? parseFloat(String(pnl)) > 0
                          ? 'text-success'
                          : parseFloat(String(pnl)) < 0
                            ? 'text-danger'
                            : 'text-text-muted'
                        : 'text-text-muted'
                    }`}
                  >
                    {pnlDisplay}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <div className="border-border-card bg-surface-subtle flex items-center justify-between border-t p-3 text-xs">
        <Button
          variant="secondary"
          size="sm"
          disabled={page === 0}
          onClick={() => setPage((p) => p - 1)}
        >
          Önceki
        </Button>
        <span className="text-text-muted">
          Sayfa {page + 1} / {totalPages}
        </span>
        <Button
          variant="secondary"
          size="sm"
          disabled={page >= totalPages - 1}
          onClick={() => setPage((p) => p + 1)}
        >
          Sonraki
        </Button>
      </div>
    </div>
  );
}
