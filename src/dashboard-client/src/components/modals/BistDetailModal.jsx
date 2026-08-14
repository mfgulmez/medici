import React, { useState, useEffect, useMemo } from 'react';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
import { Skeleton } from '../ui/Skeleton';
import api from '../../services/api';
import { useMarketHistorical } from '../../hooks/useDashboardData';
import { Line } from 'react-chartjs-2';
import { getThemeColor, formatChartLabel, formatChartTooltipTitle } from '../../lib/utils';
import { TrendingUp, TrendingDown, ShieldCheck, Landmark } from 'lucide-react';

import { useTimeframe, usePriceHistoryStats } from '../../hooks/usePriceHistoryStats';
import { PriceHistoryChart } from '../dashboard/PriceHistoryChart';

export function BistDetailModal({ isOpen, onClose, stockCode, onTrade }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);

  const { timeframe, setTimeframe, selectedTf, startDate } = useTimeframe('1M');
  const { data: historyData, isLoading: isHistoryLoading } = useMarketHistorical(isOpen ? stockCode : null, startDate);

  useEffect(() => {
    if (isOpen && stockCode) {
      setLoading(true);
      api.get(`/market/bist/${stockCode}`)
        .then(res => setData(res))
        .catch(err => console.error(err))
        .finally(() => setLoading(false));
    }
  }, [isOpen, stockCode]);

  const currentPrice = data ? parseFloat(data.price || 0) : 0;
  
  const { normalizedHistory, stats } = usePriceHistoryStats(historyData, currentPrice, startDate);

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Hisse Detayı" maxWidth="max-w-xl">
      {loading ? (
        <div className="py-4 space-y-3" aria-busy="true">
          <Skeleton variant="card" height="100px" />
          <Skeleton variant="card" height="180px" />
        </div>
      ) : data ? (
        <div className="space-y-3">
          {/* Hero Banner */}
          <div className="relative overflow-hidden rounded-xl p-4 border border-white/10 bg-gradient-to-br from-white/[0.05] to-white/[0.02]">
            <div className="absolute top-0 left-0 w-full h-[3px] bg-[var(--color-primary)]" />
            
            <div className="flex justify-between items-start gap-3">
              <div className="flex items-center gap-3 min-w-0">
                <div className="shrink-0 flex items-center justify-center w-10 h-10 rounded-xl bg-[var(--color-primary)]/15 text-[var(--color-primary)] border border-[var(--color-primary)]/30">
                  <Landmark className="w-5 h-5" />
                </div>
                <div className="min-w-0">
                  <h3 className="font-bold text-lg text-[var(--color-text-main)] tracking-tight leading-tight">
                    {data.symbol}
                  </h3>
                  <p className="text-xs text-[var(--color-text-muted)] truncate mt-0.5" title={data.details?.name}>
                    {data.details?.name || 'BİST Hisse Senedi'}
                  </p>
                </div>
              </div>

              <span className="shrink-0 px-2 py-0.5 rounded-md text-[10px] font-bold uppercase tracking-wider bg-white/10 text-white border border-white/15">
                BİST
              </span>
            </div>

            <div className="mt-3 pt-2.5 border-t border-white/10 flex justify-between items-end">
              <div>
                <div className="text-[10px] uppercase tracking-wider text-[var(--color-text-muted)] font-medium">
                  Son Fiyat
                </div>
                <div className="text-xl font-bold font-mono tracking-tight text-[var(--color-text-main)] mt-0.5">
                  {currentPrice > 0 
                    ? currentPrice.toLocaleString('tr-TR', { style: 'currency', currency: 'TRY', minimumFractionDigits: 2 })
                    : '---'}
                </div>
              </div>

              {stats.changePct !== 0 && (
                <div className={`flex items-center gap-1 text-xs font-bold font-mono px-2 py-0.5 rounded-md ${
                  stats.changePct >= 0 ? 'bg-[var(--color-success)]/15 text-[var(--color-success)]' : 'bg-[var(--color-danger)]/15 text-[var(--color-danger)]'
                }`}>
                  {stats.changePct >= 0 ? <TrendingUp className="w-3.5 h-3.5" /> : <TrendingDown className="w-3.5 h-3.5" />}
                  <span>{stats.changePct >= 0 ? '+' : ''}{stats.changePct.toFixed(2)}% ({selectedTf.label})</span>
                </div>
              )}
            </div>
          </div>

          {/* Quick Stats Grid */}
          <div className="bg-[rgba(255,255,255,0.03)] border border-[rgba(255,255,255,0.05)] rounded-xl p-3">
            <div className="grid grid-cols-3 gap-2 text-center">
              <div className="bg-black/20 p-2 rounded-lg border border-white/5">
                <div className="text-[9px] uppercase tracking-wider text-[var(--color-text-muted)] mb-0.5">{selectedTf.label} Düşük</div>
                <div className="text-xs font-semibold font-mono text-[var(--color-text-main)]">
                  {stats.min > 0 ? stats.min.toLocaleString('tr-TR', { style: 'currency', currency: 'TRY', minimumFractionDigits: 2 }) : '—'}
                </div>
              </div>
              <div className="bg-black/20 p-2 rounded-lg border border-white/5">
                <div className="text-[9px] uppercase tracking-wider text-[var(--color-text-muted)] mb-0.5">{selectedTf.label} Ortalama</div>
                <div className="text-xs font-semibold font-mono text-[var(--color-text-main)]">
                  {stats.avg > 0 ? stats.avg.toLocaleString('tr-TR', { style: 'currency', currency: 'TRY', minimumFractionDigits: 2 }) : '—'}
                </div>
              </div>
              <div className="bg-black/20 p-2 rounded-lg border border-white/5">
                <div className="text-[9px] uppercase tracking-wider text-[var(--color-text-muted)] mb-0.5">{selectedTf.label} Yüksek</div>
                <div className="text-xs font-semibold font-mono text-[var(--color-text-main)]">
                  {stats.max > 0 ? stats.max.toLocaleString('tr-TR', { style: 'currency', currency: 'TRY', minimumFractionDigits: 2 }) : '—'}
                </div>
              </div>
            </div>
          </div>
          
          {/* Trend Chart Section with Timeframe Selector */}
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
          
          <Button variant="primary" className="w-full py-2.5 font-bold tracking-wide flex items-center justify-center gap-2" onClick={() => { onClose(); onTrade(data.symbol, 'BUY', data.price); }}>
            <ShieldCheck className="w-4 h-4" /> Hızlı Alım / Satım Yap
          </Button>
        </div>
      ) : (
        <div className="py-8 text-center text-[var(--color-danger)]">Veri bulunamadı.</div>
      )}
    </Modal>
  );
}
