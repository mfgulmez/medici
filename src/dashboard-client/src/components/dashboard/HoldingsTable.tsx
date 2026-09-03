import React, { useState } from 'react';
import { Card } from '../ui/Card';
import { Button } from '../ui/Button';
import { Skeleton } from '../ui/Skeleton';
import { StateView } from '../ui/StateView';
import type { Holding, PortfolioData } from '../../types/portfolio';

export interface HoldingsTableProps {
  portfolio?: PortfolioData | null;
  isPortfolioLoading?: boolean;
  isError?: boolean;
  error?: Error | string | null;
  onRetry?: () => void;
  onAssetClick?: (assetCode: string, isBistOrIpo: boolean, assetType: string) => void;
}

export function HoldingsTable({
  portfolio,
  isPortfolioLoading = false,
  isError = false,
  error = null,
  onRetry,
  onAssetClick,
}: HoldingsTableProps) {
  const [showAll, setShowAll] = useState(false);

  const allHoldings = portfolio?.holdings?.filter((h: Holding) => h.asset_code !== 'TAKAS') || [];
  const displayHoldings = showAll ? allHoldings : allHoldings.slice(0, 5);

  return (
    <Card title="Current Holdings" className="min-h-[300px] md:col-span-3">
      <StateView
        isLoading={isPortfolioLoading}
        loadingSkeleton={
          <div className="space-y-4" aria-busy="true">
            <Skeleton variant="line" height="48px" />
            <Skeleton variant="line" height="48px" />
            <Skeleton variant="line" height="48px" />
          </div>
        }
        isError={isError}
        error={error}
        onRetry={onRetry}
        isEmpty={!isPortfolioLoading && !isError && allHoldings.length === 0}
        emptyTitle="Portföyde Varlık Yok"
        emptyMessage="Portföyünüzde henüz açık bir pozisyon bulunmamaktadır."
      >
        <div className="overflow-x-auto rounded-lg border border-border-subtle">
          <table className="w-full border-collapse text-left" role="table">
            <thead>
              <tr className="border-b border-border-card bg-surface-subtle">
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
                  Tür
                </th>
                <th
                  scope="col"
                  className="px-4 py-3 text-right text-2xs font-semibold tracking-widest text-text-secondary uppercase"
                >
                  Adet
                </th>
                <th
                  scope="col"
                  className="px-4 py-3 text-right text-2xs font-semibold tracking-widest text-text-secondary uppercase"
                >
                  Maliyet
                </th>
                <th
                  scope="col"
                  className="px-4 py-3 text-right text-2xs font-semibold tracking-widest text-text-secondary uppercase"
                >
                  Güncel Fiyat
                </th>
                <th
                  scope="col"
                  className="px-4 py-3 text-right text-2xs font-semibold tracking-widest text-text-secondary uppercase"
                >
                  Toplam Değer
                </th>
                <th
                  scope="col"
                  className="px-4 py-3 text-right text-2xs font-semibold tracking-widest text-text-secondary uppercase"
                >
                  Kâr/Zarar
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border-subtle">
              {displayHoldings.map((h: Holding, i: number) => {
                const isBistOrIpo = h.asset_type === 'IPO' || h.asset_code.length > 3;
                const pnlNum = parseFloat(String(h.pnl || '0'));
                const pnlPctNum = parseFloat(String(h.pnl_pct || '0'));

                return (
                  <tr
                    key={i}
                    role="row"
                    tabIndex={0}
                    className="cursor-pointer border-b border-border-subtle transition-colors hover:bg-surface-subtle-hover focus-visible:bg-surface-subtle-hover focus-visible:outline-none"
                    onClick={() => onAssetClick?.(h.asset_code, isBistOrIpo, h.asset_type)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' || e.key === ' ') {
                        e.preventDefault();
                        onAssetClick?.(h.asset_code, isBistOrIpo, h.asset_type);
                      }
                    }}
                  >
                    <td className="px-4 py-3 font-bold text-text-main">
                      {h.asset_code}
                      {h.buy_valor_days !== undefined &&
                        h.sell_valor_days !== undefined &&
                        h.asset_type !== 'GOLD' &&
                        h.asset_type !== 'CURRENCY' &&
                        !isBistOrIpo && (
                          <span className="ml-2 shrink-0 rounded border border-primary/30 bg-primary-muted px-1.5 py-0.5 text-2xs font-bold text-primary">
                            T+{h.buy_valor_days}/T+{h.sell_valor_days}
                          </span>
                        )}
                    </td>
                    <td className="px-4 py-3 text-2xs font-medium tracking-wider text-text-secondary uppercase">
                      {h.asset_type}
                    </td>
                    <td className="px-4 py-3 text-right font-mono text-sm">
                      {parseFloat(String(h.quantity || '0')).toLocaleString('tr-TR')}
                    </td>
                    <td className="px-4 py-3 text-right font-mono text-sm text-text-secondary">
                      {parseFloat(String(h.cost_basis || '0')).toLocaleString('tr-TR', {
                        minimumFractionDigits: 4,
                      })}
                    </td>
                    <td className="px-4 py-3 text-right font-mono text-sm font-medium tracking-tight">
                      {parseFloat(String(h.current_price || '0')).toLocaleString('tr-TR', {
                        minimumFractionDigits: 4,
                      })}
                    </td>
                    <td className="px-4 py-3 text-right font-mono text-sm font-bold tracking-tight">
                      {parseFloat(String(h.current_value || '0')).toLocaleString('tr-TR', {
                        style: 'currency',
                        currency: 'TRY',
                      })}
                    </td>
                    <td
                      className={`px-4 py-3 text-right font-mono font-bold tracking-tight ${
                        pnlNum > 0 ? 'text-success' : pnlNum < 0 ? 'text-danger' : 'text-text-muted'
                      }`}
                    >
                      {pnlNum > 0 ? '+' : ''}
                      {pnlNum.toLocaleString('tr-TR', {
                        style: 'currency',
                        currency: 'TRY',
                      })}
                      <div className="mt-0.5 text-2xs font-medium opacity-80">
                        ({pnlPctNum > 0 ? '+' : ''}
                        {pnlPctNum.toFixed(2)}%)
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        {allHoldings.length > 5 && (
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
