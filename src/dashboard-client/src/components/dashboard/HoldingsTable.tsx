import React, { useState } from 'react';
import { Card } from '../ui/Card';
import { Button } from '../ui/Button';
import { Skeleton } from '../ui/Skeleton';
import type { Holding, PortfolioData } from '../../types/portfolio';

export interface HoldingsTableProps {
  portfolio?: PortfolioData | null;
  isPortfolioLoading?: boolean;
  onAssetClick?: (assetCode: string, isBistOrIpo: boolean, assetType: string) => void;
}

export function HoldingsTable({
  portfolio,
  isPortfolioLoading = false,
  onAssetClick,
}: HoldingsTableProps) {
  const [showAll, setShowAll] = useState(false);

  if (isPortfolioLoading) {
    return (
      <Card title="Current Holdings" className="min-h-[300px] md:col-span-3">
        <div className="space-y-4" aria-busy="true">
          <Skeleton variant="line" height="48px" />
          <Skeleton variant="line" height="48px" />
          <Skeleton variant="line" height="48px" />
        </div>
      </Card>
    );
  }

  const allHoldings = portfolio?.holdings?.filter((h: Holding) => h.asset_code !== 'TAKAS') || [];
  const displayHoldings = showAll ? allHoldings : allHoldings.slice(0, 5);

  return (
    <Card title="Current Holdings" className="min-h-[300px] md:col-span-3">
      <div className="overflow-x-auto rounded-lg border border-white/5">
        <table className="w-full border-collapse text-left" role="table">
          <thead>
            <tr className="border-b border-white/10 bg-black/20">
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
                Tür
              </th>
              <th
                scope="col"
                className="text-text-secondary px-4 py-3 text-right text-xs font-semibold tracking-widest uppercase"
              >
                Adet
              </th>
              <th
                scope="col"
                className="text-text-secondary px-4 py-3 text-right text-xs font-semibold tracking-widest uppercase"
              >
                Maliyet
              </th>
              <th
                scope="col"
                className="text-text-secondary px-4 py-3 text-right text-xs font-semibold tracking-widest uppercase"
              >
                Güncel Fiyat
              </th>
              <th
                scope="col"
                className="text-text-secondary px-4 py-3 text-right text-xs font-semibold tracking-widest uppercase"
              >
                Toplam Değer
              </th>
              <th
                scope="col"
                className="text-text-secondary px-4 py-3 text-right text-xs font-semibold tracking-widest uppercase"
              >
                Kâr/Zarar
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/5">
            {displayHoldings.length > 0 ? (
              displayHoldings.map((h: Holding, i: number) => {
                const isBistOrIpo = h.asset_type === 'IPO' || h.asset_code.length > 3;
                const pnlNum = parseFloat(String(h.pnl || '0'));
                const pnlPctNum = parseFloat(String(h.pnl_pct || '0'));

                return (
                  <tr
                    key={i}
                    role="row"
                    tabIndex={0}
                    className="cursor-pointer border-b border-white/5 transition-colors hover:bg-white/5 focus-visible:bg-white/10 focus-visible:outline-none"
                    onClick={() => onAssetClick?.(h.asset_code, isBistOrIpo, h.asset_type)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' || e.key === ' ') {
                        e.preventDefault();
                        onAssetClick?.(h.asset_code, isBistOrIpo, h.asset_type);
                      }
                    }}
                  >
                    <td className="text-text-main px-4 py-3 font-bold">
                      {h.asset_code}
                      {h.buy_valor_days !== undefined &&
                        h.sell_valor_days !== undefined &&
                        h.asset_type !== 'GOLD' &&
                        h.asset_type !== 'CURRENCY' &&
                        !isBistOrIpo && (
                          <span className="bg-primary/20 text-primary ml-2 shrink-0 rounded px-1.5 py-0.5 text-[10px] font-bold">
                            T+{h.buy_valor_days}/T+{h.sell_valor_days}
                          </span>
                        )}
                    </td>
                    <td className="text-text-secondary px-4 py-3 text-xs font-medium tracking-wider uppercase">
                      {h.asset_type}
                    </td>
                    <td className="px-4 py-3 text-right font-mono text-sm">
                      {parseFloat(String(h.quantity || '0')).toLocaleString('tr-TR')}
                    </td>
                    <td className="text-text-secondary px-4 py-3 text-right font-mono text-sm">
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
                      className={`px-4 py-3 text-right font-mono font-bold tracking-tight ${pnlNum > 0 ? 'text-success' : pnlNum < 0 ? 'text-danger' : ''}`}
                    >
                      {pnlNum > 0 ? '+' : ''}
                      {pnlNum.toLocaleString('tr-TR', {
                        style: 'currency',
                        currency: 'TRY',
                      })}
                      <div className="mt-0.5 text-[10px] font-medium opacity-80">
                        ({pnlPctNum > 0 ? '+' : ''}
                        {pnlPctNum.toFixed(2)}%)
                      </div>
                    </td>
                  </tr>
                );
              })
            ) : (
              <tr>
                <td colSpan={7} className="text-text-muted px-4 py-8 text-center">
                  Portföyünüzde henüz bir varlık bulunmuyor.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
      {allHoldings.length > 5 && (
        <div className="flex justify-center border-t border-white/5 p-4">
          <Button variant="ghost" size="sm" onClick={() => setShowAll(!showAll)}>
            {showAll ? 'Daralt' : 'Tümünü Gör'}
          </Button>
        </div>
      )}
    </Card>
  );
}
