import React, { useState } from 'react';
import { Card } from '../ui/Card';
import { Button } from '../ui/Button';
import { Skeleton } from '../ui/Skeleton';

export function HoldingsTable({ portfolio, isPortfolioLoading, onAssetClick }) {
  const [showAll, setShowAll] = useState(false);
  if (isPortfolioLoading) {
    return (
      <Card title="Current Holdings" className="md:col-span-3 min-h-[300px]">
        <div className="space-y-4" aria-busy="true">
          <Skeleton variant="line" height="48px" />
          <Skeleton variant="line" height="48px" />
          <Skeleton variant="line" height="48px" />
        </div>
      </Card>
    );
  }

  const allHoldings = portfolio?.holdings?.filter(h => h.asset_code !== 'TAKAS') || [];
  const displayHoldings = showAll ? allHoldings : allHoldings.slice(0, 5);

  return (
    <Card title="Current Holdings" className="md:col-span-3 min-h-[300px]">
      <div className="overflow-x-auto rounded-lg border border-white/5">
        <table className="w-full text-left border-collapse" role="table">
          <thead>
            <tr className="border-b border-white/10 bg-black/20">
              <th scope="col" className="px-4 py-3 text-xs tracking-widest text-[var(--color-text-secondary)] font-semibold uppercase">Varlık</th>
              <th scope="col" className="px-4 py-3 text-xs tracking-widest text-[var(--color-text-secondary)] font-semibold uppercase">Tür</th>
              <th scope="col" className="px-4 py-3 text-xs tracking-widest text-[var(--color-text-secondary)] font-semibold uppercase text-right">Adet</th>
              <th scope="col" className="px-4 py-3 text-xs tracking-widest text-[var(--color-text-secondary)] font-semibold uppercase text-right">Maliyet</th>
              <th scope="col" className="px-4 py-3 text-xs tracking-widest text-[var(--color-text-secondary)] font-semibold uppercase text-right">Güncel Fiyat</th>
              <th scope="col" className="px-4 py-3 text-xs tracking-widest text-[var(--color-text-secondary)] font-semibold uppercase text-right">Toplam Değer</th>
              <th scope="col" className="px-4 py-3 text-xs tracking-widest text-[var(--color-text-secondary)] font-semibold uppercase text-right">Kâr/Zarar</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/5">
            {displayHoldings.length > 0 ? (
              displayHoldings.map((h, i) => {
                const isBistOrIpo = h.asset_type === 'IPO' || h.asset_code.length > 3;
                return (
                  <tr 
                    key={i} 
                    role="row"
                    tabIndex={0}
                    className="border-b border-white/5 hover:bg-white/5 transition-colors cursor-pointer focus-visible:outline-none focus-visible:bg-white/10" 
                    onClick={() => onAssetClick(h.asset_code, isBistOrIpo, h.asset_type)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' || e.key === ' ') {
                        e.preventDefault();
                        onAssetClick(h.asset_code, isBistOrIpo, h.asset_type);
                      }
                    }}
                  >
                    <td className="py-3 px-4 font-bold text-[var(--color-text-main)]">
                      {h.asset_code}
                      {h.buy_valor_days !== undefined && h.sell_valor_days !== undefined && h.asset_type !== 'GOLD' && h.asset_type !== 'CURRENCY' && !isBistOrIpo && (
                        <span className="text-[10px] px-1.5 py-0.5 rounded font-bold bg-[var(--color-primary)]/20 text-[var(--color-primary)] shrink-0 ml-2">T+{h.buy_valor_days}/T+{h.sell_valor_days}</span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-[var(--color-text-secondary)] text-xs font-medium uppercase tracking-wider">{h.asset_type}</td>
                    <td className="px-4 py-3 text-right font-mono text-sm">{parseFloat(h.quantity).toLocaleString('tr-TR')}</td>
                    <td className="px-4 py-3 text-right text-[var(--color-text-secondary)] font-mono text-sm">{parseFloat(h.cost_basis).toLocaleString('tr-TR', {minimumFractionDigits: 4})}</td>
                    <td className="px-4 py-3 text-right font-medium font-mono text-sm tracking-tight">{parseFloat(h.current_price).toLocaleString('tr-TR', {minimumFractionDigits: 4})}</td>
                    <td className="px-4 py-3 text-right font-bold font-mono text-sm tracking-tight">{parseFloat(h.current_value).toLocaleString('tr-TR', {style: 'currency', currency: 'TRY'})}</td>
                    <td className={`px-4 py-3 text-right font-bold font-mono tracking-tight ${parseFloat(h.pnl) > 0 ? 'text-[var(--color-success)]' : parseFloat(h.pnl) < 0 ? 'text-[var(--color-danger)]' : ''}`}>
                      {parseFloat(h.pnl) > 0 ? '+' : ''}{parseFloat(h.pnl).toLocaleString('tr-TR', {style: 'currency', currency: 'TRY'})}
                      <div className="text-[10px] font-medium opacity-80 mt-0.5">
                        ({parseFloat(h.pnl_pct) > 0 ? '+' : ''}{parseFloat(h.pnl_pct).toFixed(2)}%)
                      </div>
                    </td>
                  </tr>
                );
              })
            ) : (
              <tr>
                <td colSpan="7" className="px-4 py-8 text-center text-[var(--color-text-muted)]">Portföyünüzde henüz bir varlık bulunmuyor.</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
      {allHoldings.length > 5 && (
        <div className="p-4 flex justify-center border-t border-white/5">
          <Button variant="ghost" size="sm" onClick={() => setShowAll(!showAll)}>
            {showAll ? 'Daralt' : 'Tümünü Gör'}
          </Button>
        </div>
      )}
    </Card>
  );
}
