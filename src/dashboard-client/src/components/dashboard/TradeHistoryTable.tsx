import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Card } from '../ui/Card';
import { Button } from '../ui/Button';
import { Skeleton } from '../ui/Skeleton';
import { StateView } from '../ui/StateView';
import { Badge } from '../ui/Badge';
import { formatDateSafe, formatAssetPrice } from '../../lib/formatters';

export interface TradeItem {
  timestamp?: string;
  trade_date?: string;
  date?: string;
  created_at?: string;
  asset_code?: string;
  symbol?: string;
  action: string;
  quantity: string | number;
  price: string | number;
  total_amount?: string | number;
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
  const { t, i18n } = useTranslation(['portfolio', 'common']);
  const [showAll, setShowAll] = useState(false);
  const displayTrades = trades ? [...trades].reverse() : [];
  const paginatedTrades = showAll ? displayTrades : displayTrades.slice(0, 5);

  return (
    <Card
      title={t('portfolio:history.title', 'İşlem Geçmişi')}
      className="min-h-[300px] md:col-span-3"
    >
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
        emptyTitle={t('portfolio:history.emptyTitle', 'İşlem Geçmişi Yok')}
        emptyMessage={t(
          'portfolio:history.emptyMessage',
          'Henüz gerçekleşmiş bir alım-satım işlemi bulunmamaktadır.'
        )}
      >
        {/* 1. Mobile View: Compact Trade Cards (sm:hidden) */}
        <div
          className="space-y-2.5 sm:hidden"
          role="list"
          aria-label={t('common:aria.tradeHistoryList', 'Gerçekleşen Emir Listesi')}
        >
          {paginatedTrades.map((tItem, i) => {
            const qtyNum = parseFloat(String(tItem.quantity || 0));
            const priceNum = parseFloat(String(tItem.price || 0));
            const isBuy = tItem.action?.toUpperCase() === 'BUY';
            const totalAmount = tItem.total_amount
              ? parseFloat(String(tItem.total_amount))
              : qtyNum * priceNum;

            return (
              <div
                key={`trade-card-${i}`}
                role="listitem"
                className="border-border-card bg-surface-subtle rounded-xl border p-3 shadow-sm transition-all"
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Badge variant={isBuy ? 'success' : 'danger'} size="sm">
                      {tItem.action}
                    </Badge>
                    <span className="text-text-main text-sm font-bold">
                      {tItem.asset_code || tItem.symbol}
                    </span>
                  </div>
                  <div className="text-text-main font-mono text-sm font-bold">
                    {formatAssetPrice(totalAmount, { includeSymbol: true })}
                  </div>
                </div>

                <div className="text-text-secondary mt-1.5 flex items-center justify-between text-xs">
                  <span className="font-mono">
                    {t('portfolio:history.unitsAt', {
                      qty: qtyNum.toLocaleString(i18n.language === 'en' ? 'en-US' : 'tr-TR'),
                      price: formatAssetPrice(priceNum, { includeSymbol: true }),
                      defaultValue: `${qtyNum.toLocaleString('tr-TR')} adet @ ${formatAssetPrice(priceNum, { includeSymbol: true })}`,
                    })}
                  </span>
                  <span className="text-2xs text-text-muted font-mono">
                    {formatDateSafe(
                      tItem.timestamp || tItem.trade_date || tItem.date || tItem.created_at,
                      {
                        day: '2-digit',
                        month: 'short',
                        hour: '2-digit',
                        minute: '2-digit',
                      }
                    )}
                  </span>
                </div>
              </div>
            );
          })}
        </div>

        {/* 2. Desktop View: Scrollable Table (hidden sm:block) */}
        <div className="border-border-subtle hidden max-h-[400px] overflow-x-auto overflow-y-auto overscroll-contain rounded-lg border sm:block">
          <table
            className="w-full border-collapse text-left"
            role="table"
            aria-label={t('common:aria.tradeHistoryList', 'Gerçekleşen Emir Listesi')}
          >
            <thead className="bg-surface-elevated/95 sticky top-0 z-10 backdrop-blur-md">
              <tr className="border-border-card border-b">
                <th
                  scope="col"
                  className="text-2xs text-text-secondary px-4 py-3 font-semibold tracking-widest uppercase"
                >
                  {t('portfolio:history.headers.date', 'Tarih')}
                </th>
                <th
                  scope="col"
                  className="text-2xs text-text-secondary px-4 py-3 font-semibold tracking-widest uppercase"
                >
                  {t('portfolio:history.headers.asset', 'Varlık')}
                </th>
                <th
                  scope="col"
                  className="text-2xs text-text-secondary px-4 py-3 font-semibold tracking-widest uppercase"
                >
                  {t('portfolio:history.headers.action', 'İşlem')}
                </th>
                <th
                  scope="col"
                  className="text-2xs text-text-secondary px-4 py-3 text-right font-semibold tracking-widest uppercase"
                >
                  {t('portfolio:history.headers.quantity', 'Miktar')}
                </th>
                <th
                  scope="col"
                  className="text-2xs text-text-secondary px-4 py-3 text-right font-semibold tracking-widest uppercase"
                >
                  {t('portfolio:history.headers.price', 'Fiyat')}
                </th>
                <th
                  scope="col"
                  className="text-2xs text-text-secondary px-4 py-3 text-right font-semibold tracking-widest uppercase"
                >
                  {t('portfolio:history.headers.total', 'Toplam (Hacim)')}
                </th>
              </tr>
            </thead>
            <tbody className="divide-border-subtle divide-y">
              {paginatedTrades.map((t, i) => {
                const qtyNum = parseFloat(String(t.quantity || 0));
                const priceNum = parseFloat(String(t.price || 0));
                const isBuy = t.action?.toUpperCase() === 'BUY';

                return (
                  <tr key={i} className="hover:bg-surface-subtle-hover transition-colors">
                    <td className="text-text-secondary px-4 py-2 font-mono text-xs">
                      {formatDateSafe(t.timestamp || t.trade_date || t.date || t.created_at, {
                        day: '2-digit',
                        month: 'short',
                        year: 'numeric',
                        hour: '2-digit',
                        minute: '2-digit',
                      })}
                    </td>
                    <td className="text-text-main px-4 py-2 font-bold">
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
                    <td className="text-text-secondary px-4 py-2 text-right font-mono text-sm">
                      {formatAssetPrice(priceNum, { includeSymbol: true })}
                    </td>
                    <td className="text-text-main px-4 py-2 text-right font-mono text-sm font-bold">
                      {formatAssetPrice(
                        t.total_amount ? parseFloat(String(t.total_amount)) : qtyNum * priceNum,
                        {
                          includeSymbol: true,
                        }
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        {displayTrades.length > 5 && (
          <div className="border-border-subtle flex justify-center border-t p-4">
            <Button variant="ghost" size="sm" onClick={() => setShowAll(!showAll)}>
              {showAll
                ? t('portfolio:history.showLess', 'Daralt')
                : t('portfolio:history.showAll', 'Tümünü Gör')}
            </Button>
          </div>
        )}
      </StateView>
    </Card>
  );
}
