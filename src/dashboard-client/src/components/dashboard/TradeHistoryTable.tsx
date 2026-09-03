import React, { useState } from 'react';
import { Card } from '../ui/Card';
import { Button } from '../ui/Button';
import { Skeleton } from '../ui/Skeleton';
import { StateView } from '../ui/StateView';
import { Badge } from '../ui/Badge';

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
  isError?: boolean;
  error?: Error | string | null;
  onRetry?: () => void;
}

export function TradeHistoryTable({
  trades,
  isTradesLoading = false,
  isError = false,
  error = null,
  onRetry,
}: TradeHistoryTableProps) {
  const [showAll, setShowAll] = useState(false);
  const displayTrades = trades ? [...trades].reverse() : [];
  const paginatedTrades = showAll ? displayTrades : displayTrades.slice(0, 5);

  return (
    <Card title="Trade History" className="min-h-[300px] md:col-span-3">
      <StateView
        isLoading={isTradesLoading}
        loadingSkeleton={
          <div className="space-y-3" aria-busy="true">
            <Skeleton variant="line" height="40px" />
            <Skeleton variant="line" height="40px" />
          </div>
        }
        isError={isError}
        error={error}
        onRetry={onRetry}
        isEmpty={!isTradesLoading && !isError && displayTrades.length === 0}
        emptyTitle="İşlem Geçmişi Yok"
        emptyMessage="Henüz gerçekleşmiş bir alım-satım işlemi bulunmamaktadır."
      >
        <div className="max-h-[400px] overflow-x-auto overflow-y-auto overscroll-contain rounded-lg border border-border-subtle">
          <table className="w-full border-collapse text-left" role="table">
            <thead className="sticky top-0 z-10 bg-surface-elevated/95 backdrop-blur-md">
              <tr className="border-b border-border-card">
                <th
                  scope="col"
                  className="px-4 py-3 text-2xs font-semibold tracking-widest text-text-secondary uppercase"
                >
                  Tarih
                </th>
                <th
                  scope="col"
                  className="px-4 py-3 text-2xs font-semibold tracking-widest text-text-secondary uppercase"
                >
                  Varlık
                </th>
                <th
                  scope="col"
                  className="px-4 py-3 text-2xs font-semibold tracking-widest text-text-secondary uppercase"
                >
                  İşlem
                </th>
                <th
                  scope="col"
                  className="px-4 py-3 text-right text-2xs font-semibold tracking-widest text-text-secondary uppercase"
                >
                  Miktar
                </th>
                <th
                  scope="col"
                  className="px-4 py-3 text-right text-2xs font-semibold tracking-widest text-text-secondary uppercase"
                >
                  Fiyat
                </th>
                <th
                  scope="col"
                  className="px-4 py-3 text-right text-2xs font-semibold tracking-widest text-text-secondary uppercase"
                >
                  Toplam (Hacim)
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border-subtle">
              {paginatedTrades.map((t, i) => {
                const qtyNum = parseFloat(String(t.quantity || 0));
                const priceNum = parseFloat(String(t.price || 0));
                const isBuy = t.action?.toUpperCase() === 'BUY';

                return (
                  <tr key={i} className="transition-colors hover:bg-surface-subtle-hover">
                    <td className="px-4 py-2 text-xs text-text-secondary font-mono">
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
                    <td className="px-4 py-2 font-bold text-text-main">
                      {t.asset_code || t.symbol}
                    </td>
                    <td className="px-4 py-2">
                      <Badge variant={isBuy ? 'success' : 'danger'} size="sm">
                        {t.action}
                      </Badge>
                    </td>
                    <td className="px-4 py-2 text-right font-mono text-sm">
                      {qtyNum.toLocaleString('tr-TR')}
                    </td>
                    <td className="px-4 py-2 text-right font-mono text-sm">
                      {priceNum.toLocaleString('tr-TR', { minimumFractionDigits: 2 })}
                    </td>
                    <td className="px-4 py-2 text-right font-mono text-sm font-bold text-text-main">
                      {(qtyNum * priceNum).toLocaleString('tr-TR', {
                        style: 'currency',
                        currency: 'TRY',
                      })}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        {displayTrades.length > 5 && (
          <div className="flex justify-center border-t border-border-subtle p-4">
            <Button variant="ghost" size="sm" onClick={() => setShowAll(!showAll)}>
              {showAll ? 'Daralt' : 'Tümünü Gör'}
            </Button>
          </div>
        )}
      </StateView>
    </Card>
  );
}
