import React, { useState } from 'react';
import { Card } from '../ui/Card';
import { Button } from '../ui/Button';
import { Skeleton } from '../ui/Skeleton';

export function TradeHistoryTable({ trades, isTradesLoading }) {
  const [showAll, setShowAll] = useState(false);
  const displayTrades = trades ? [...trades].reverse() : [];
  const paginatedTrades = showAll ? displayTrades : displayTrades.slice(0, 5);
  if (isTradesLoading) {
    return (
      <Card title="Trade History" className="md:col-span-3 min-h-[300px]">
        <div className="space-y-4" aria-busy="true">
          <Skeleton variant="line" height="48px" />
          <Skeleton variant="line" height="48px" />
        </div>
      </Card>
    );
  }

  return (
    <Card title="Trade History" className="md:col-span-3 min-h-[300px]">
      <div className="overflow-x-auto rounded-lg border border-white/5 max-h-[400px] overflow-y-auto">
        <table className="w-full text-left border-collapse" role="table">
          <thead className="sticky top-0 bg-[var(--color-card-bg)] z-10 backdrop-blur-md">
            <tr className="border-b border-white/10">
              <th scope="col" className="px-4 py-3 text-xs tracking-widest text-[var(--color-text-secondary)] font-semibold uppercase">Tarih</th>
              <th scope="col" className="px-4 py-3 text-xs tracking-widest text-[var(--color-text-secondary)] font-semibold uppercase">Varlık</th>
              <th scope="col" className="px-4 py-3 text-xs tracking-widest text-[var(--color-text-secondary)] font-semibold uppercase">İşlem</th>
              <th scope="col" className="px-4 py-3 text-xs tracking-widest text-[var(--color-text-secondary)] font-semibold uppercase text-right">Miktar</th>
              <th scope="col" className="px-4 py-3 text-xs tracking-widest text-[var(--color-text-secondary)] font-semibold uppercase text-right">Fiyat</th>
              <th scope="col" className="px-4 py-3 text-xs tracking-widest text-[var(--color-text-secondary)] font-semibold uppercase text-right">Toplam (Hacim)</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/5">
            {paginatedTrades.length > 0 ? (
              paginatedTrades.map((t, i) => (
                <tr key={i} className="hover:bg-white/5 transition-colors">
                  <td className="py-2 px-4 text-xs text-[var(--color-text-secondary)]">{t.timestamp ? new Date(t.timestamp).toLocaleString('tr-TR', { day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' }) : '---'}</td>
                  <td className="py-2 px-4 font-bold text-white">{t.asset_code}</td>
                  <td className="py-2 px-4">
                    <span className={`text-xs px-2 py-1 rounded font-bold uppercase ${t.action === 'BUY' ? 'bg-[rgba(16,185,129,0.1)] text-[var(--color-success)]' : 'bg-[rgba(239,68,68,0.1)] text-[var(--color-danger)]'}`}>
                      {t.action}
                    </span>
                  </td>
                  <td className="py-2 px-4 text-right font-mono text-sm">{parseFloat(t.quantity).toLocaleString('tr-TR')}</td>
                  <td className="py-2 px-4 text-right font-mono text-sm">{parseFloat(t.price).toLocaleString('tr-TR', {minimumFractionDigits:2})}</td>
                  <td className="py-2 px-4 text-right font-mono font-bold text-sm">{(parseFloat(t.quantity) * parseFloat(t.price)).toLocaleString('tr-TR', {style: 'currency', currency: 'TRY'})}</td>
                </tr>
              ))
            ) : (
              <tr>
                <td colSpan="6" className="px-4 py-8 text-center text-[var(--color-text-muted)]">İşlem geçmişi bulunmuyor.</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
      {displayTrades.length > 5 && (
        <div className="p-4 flex justify-center border-t border-white/5">
          <Button variant="ghost" size="sm" onClick={() => setShowAll(!showAll)}>
            {showAll ? 'Daralt' : 'Tümünü Gör'}
          </Button>
        </div>
      )}
    </Card>
  );
}
