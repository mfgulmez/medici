import React, { useState } from 'react';
import { Card } from '../ui/Card';
import { Button } from '../ui/Button';
import { Skeleton } from '../ui/Skeleton';

export interface TradeItem {
  timestamp?: string;
  trade_date?: string;
  asset_code?: string;
  symbol?: string;
  action: string;
  quantity: string | number;
  price: string | number;
}

export interface TradeHistoryTableProps {
  trades?: TradeItem[] | null;
  isTradesLoading?: boolean;
}

export function TradeHistoryTable({ trades, isTradesLoading = false }: TradeHistoryTableProps) {
  const [showAll, setShowAll] = useState(false);
  const displayTrades = trades ? [...trades].reverse() : [];
  const paginatedTrades = showAll ? displayTrades : displayTrades.slice(0, 5);

  if (isTradesLoading) {
    return (
      <Card title="Trade History" className="min-h-[300px] md:col-span-3">
        <div className="space-y-4" aria-busy="true">
          <Skeleton variant="line" height="48px" />
          <Skeleton variant="line" height="48px" />
        </div>
      </Card>
    );
  }

  return (
    <Card title="Trade History" className="min-h-[300px] md:col-span-3">
      <div className="max-h-[400px] overflow-x-auto overflow-y-auto rounded-lg border border-white/5">
        <table className="w-full border-collapse text-left" role="table">
          <thead className="bg-card-bg sticky top-0 z-10 backdrop-blur-md">
            <tr className="border-b border-white/10">
              <th
                scope="col"
                className="text-text-secondary px-4 py-3 text-xs font-semibold tracking-widest uppercase"
              >
                Tarih
              </th>
              <th
                scope="col"
                className="text-text-secondary px-4 py-3 text-xs font-semibold tracking-widest uppercase"
              >
                Varlık
              </th>
              <th
                scope="col"
                className="text-text-secondary px-4 py-3 text-xs font-semibold tracking-widest uppercase"
              >
                İşlem
              </th>
              <th
                scope="col"
                className="text-text-secondary px-4 py-3 text-right text-xs font-semibold tracking-widest uppercase"
              >
                Miktar
              </th>
              <th
                scope="col"
                className="text-text-secondary px-4 py-3 text-right text-xs font-semibold tracking-widest uppercase"
              >
                Fiyat
              </th>
              <th
                scope="col"
                className="text-text-secondary px-4 py-3 text-right text-xs font-semibold tracking-widest uppercase"
              >
                Toplam (Hacim)
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/5">
            {paginatedTrades.length > 0 ? (
              paginatedTrades.map((t, i) => {
                const qtyNum = parseFloat(String(t.quantity || 0));
                const priceNum = parseFloat(String(t.price || 0));

                return (
                  <tr key={i} className="transition-colors hover:bg-white/5">
                    <td className="text-text-secondary px-4 py-2 text-xs">
                      {t.timestamp || t.trade_date
                        ? new Date(t.timestamp || t.trade_date || '').toLocaleString('tr-TR', {
                            day: '2-digit',
                            month: 'short',
                            year: 'numeric',
                            hour: '2-digit',
                            minute: '2-digit',
                          })
                        : '---'}
                    </td>
                    <td className="px-4 py-2 font-bold text-white">{t.asset_code || t.symbol}</td>
                    <td className="px-4 py-2">
                      <span
                        className={`rounded px-2 py-1 text-xs font-bold uppercase ${t.action === 'BUY' ? 'bg-success/10 text-success' : 'bg-danger/10 text-danger'}`}
                      >
                        {t.action}
                      </span>
                    </td>
                    <td className="px-4 py-2 text-right font-mono text-sm">
                      {qtyNum.toLocaleString('tr-TR')}
                    </td>
                    <td className="px-4 py-2 text-right font-mono text-sm">
                      {priceNum.toLocaleString('tr-TR', { minimumFractionDigits: 2 })}
                    </td>
                    <td className="px-4 py-2 text-right font-mono text-sm font-bold">
                      {(qtyNum * priceNum).toLocaleString('tr-TR', {
                        style: 'currency',
                        currency: 'TRY',
                      })}
                    </td>
                  </tr>
                );
              })
            ) : (
              <tr>
                <td colSpan={6} className="text-text-muted px-4 py-8 text-center">
                  İşlem geçmişi bulunmuyor.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
      {displayTrades.length > 5 && (
        <div className="flex justify-center border-t border-white/5 p-4">
          <Button variant="ghost" size="sm" onClick={() => setShowAll(!showAll)}>
            {showAll ? 'Daralt' : 'Tümünü Gör'}
          </Button>
        </div>
      )}
    </Card>
  );
}
