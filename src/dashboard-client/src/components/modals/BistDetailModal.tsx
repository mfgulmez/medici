import React, { useState, useEffect } from 'react';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
import { Skeleton } from '../ui/Skeleton';
import api from '../../services/api';
import { useMarketHistorical } from '../../hooks/useDashboardData';
import { TrendingUp, TrendingDown, ShieldCheck, Landmark } from 'lucide-react';
import { useTimeframe, usePriceHistoryStats } from '../../hooks/usePriceHistoryStats';
import { PriceHistoryChart } from '../dashboard/PriceHistoryChart';

export interface BistDetailModalProps {
  isOpen: boolean;
  onClose: () => void;
  stockCode?: string | null;
  onTrade: (symbol: string, action: 'BUY' | 'SELL', price: any) => void;
}

export function BistDetailModal({ isOpen, onClose, stockCode, onTrade }: BistDetailModalProps) {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const { timeframe, setTimeframe, selectedTf, startDate } = useTimeframe('1M');
  const { data: historyData, isLoading: isHistoryLoading } = useMarketHistorical(
    isOpen ? stockCode || '' : null,
    startDate
  );

  useEffect(() => {
    if (isOpen && stockCode) {
      setLoading(true);
      api
        .get(`/market/bist/${stockCode}`)
        .then((res) => setData(res))
        .catch((err) => console.error(err))
        .finally(() => setLoading(false));
    }
  }, [isOpen, stockCode]);

  const currentPrice = data ? parseFloat(String(data.price || 0)) : 0;
  const { normalizedHistory, stats } = usePriceHistoryStats(historyData, currentPrice, startDate);

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Hisse Detayı" maxWidth="max-w-xl">
      {loading ? (
        <div className="space-y-3 py-4" aria-busy="true">
          <Skeleton variant="card" height="100px" />
          <Skeleton variant="card" height="180px" />
        </div>
      ) : data ? (
        <div className="space-y-3">
          <div className="relative overflow-hidden rounded-xl border border-white/10 bg-gradient-to-br from-white/[0.05] to-white/[0.02] p-4">
            <div className="bg-primary absolute top-0 left-0 h-[3px] w-full" />

            <div className="flex items-start justify-between gap-3">
              <div className="flex min-w-0 items-center gap-3">
                <div className="border-primary/30 bg-primary/15 text-primary flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border">
                  <Landmark className="h-5 w-5" />
                </div>
                <div className="min-w-0">
                  <h3 className="text-text-main text-lg leading-tight font-bold tracking-tight">
                    {data.symbol}
                  </h3>
                  <p className="text-text-muted mt-0.5 truncate text-xs" title={data.details?.name}>
                    {data.details?.name || 'BİST Hisse Senedi'}
                  </p>
                </div>
              </div>

              <span className="shrink-0 rounded-md border border-white/15 bg-white/10 px-2 py-0.5 text-[10px] font-bold tracking-wider text-white uppercase">
                BİST
              </span>
            </div>

            <div className="mt-3 flex items-end justify-between border-t border-white/10 pt-2.5">
              <div>
                <div className="text-text-muted text-[10px] font-medium tracking-wider uppercase">
                  Son Fiyat
                </div>
                <div className="text-text-main mt-0.5 font-mono text-xl font-bold tracking-tight">
                  {currentPrice > 0
                    ? currentPrice.toLocaleString('tr-TR', {
                        style: 'currency',
                        currency: 'TRY',
                        minimumFractionDigits: 2,
                      })
                    : '---'}
                </div>
              </div>

              {stats.changePct !== 0 && (
                <div
                  className={`flex items-center gap-1 rounded-md px-2 py-0.5 font-mono text-xs font-bold ${
                    stats.changePct >= 0 ? 'bg-success/15 text-success' : 'bg-danger/15 text-danger'
                  }`}
                >
                  {stats.changePct >= 0 ? (
                    <TrendingUp className="h-3.5 w-3.5" />
                  ) : (
                    <TrendingDown className="h-3.5 w-3.5" />
                  )}
                  <span>
                    {stats.changePct >= 0 ? '+' : ''}
                    {stats.changePct.toFixed(2)}% ({selectedTf.label})
                  </span>
                </div>
              )}
            </div>
          </div>

          <div className="rounded-xl border border-[rgba(255,255,255,0.05)] bg-[rgba(255,255,255,0.03)] p-3">
            <div className="grid grid-cols-3 gap-2 text-center">
              <div className="rounded-lg border border-white/5 bg-black/20 p-2">
                <div className="text-text-muted mb-0.5 text-[9px] tracking-wider uppercase">
                  {selectedTf.label} Düşük
                </div>
                <div className="text-text-main font-mono text-xs font-semibold">
                  {stats.min > 0
                    ? stats.min.toLocaleString('tr-TR', {
                        style: 'currency',
                        currency: 'TRY',
                        minimumFractionDigits: 2,
                      })
                    : '—'}
                </div>
              </div>
              <div className="rounded-lg border border-white/5 bg-black/20 p-2">
                <div className="text-text-muted mb-0.5 text-[9px] tracking-wider uppercase">
                  {selectedTf.label} Ortalama
                </div>
                <div className="text-text-main font-mono text-xs font-semibold">
                  {stats.avg > 0
                    ? stats.avg.toLocaleString('tr-TR', {
                        style: 'currency',
                        currency: 'TRY',
                        minimumFractionDigits: 2,
                      })
                    : '—'}
                </div>
              </div>
              <div className="rounded-lg border border-white/5 bg-black/20 p-2">
                <div className="text-text-muted mb-0.5 text-[9px] tracking-wider uppercase">
                  {selectedTf.label} Yüksek
                </div>
                <div className="text-text-main font-mono text-xs font-semibold">
                  {stats.max > 0
                    ? stats.max.toLocaleString('tr-TR', {
                        style: 'currency',
                        currency: 'TRY',
                        minimumFractionDigits: 2,
                      })
                    : '—'}
                </div>
              </div>
            </div>
          </div>

          <PriceHistoryChart
            timeframe={timeframe}
            setTimeframe={setTimeframe}
            selectedTf={selectedTf}
            isHistoryLoading={isHistoryLoading}
            normalizedHistory={normalizedHistory}
            dataLabel="Kapanış"
            colorVar="--color-primary"
            fallbackColor="#3B82F6"
          />

          <Button
            variant="primary"
            className="flex w-full items-center justify-center gap-2 py-2.5 font-bold tracking-wide"
            onClick={() => {
              onClose();
              onTrade(data.symbol, 'BUY', data.price);
            }}
          >
            <ShieldCheck className="h-4 w-4" /> Hızlı Alım / Satım Yap
          </Button>
        </div>
      ) : (
        <div className="text-danger py-8 text-center">Veri bulunamadı.</div>
      )}
    </Modal>
  );
}
