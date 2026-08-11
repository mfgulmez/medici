import React, { useState, useEffect } from 'react';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
import { Skeleton } from '../ui/Skeleton';
import api from '../../services/api';
import { useMarketHistorical } from '../../hooks/useDashboardData';
import { Line } from 'react-chartjs-2';
import { getThemeColor } from '../../lib/utils';

export function FundDetailModal({ isOpen, onClose, fundCode, onTrade }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);

  // Use today's date minus 1 month for historical data by default
  const oneMonthAgo = new Date();
  oneMonthAgo.setMonth(oneMonthAgo.getMonth() - 1);
  const dateVal = oneMonthAgo.toISOString().split('T')[0];
  
  const { data: historyData, isLoading: isHistoryLoading } = useMarketHistorical(isOpen ? fundCode : null, dateVal);

  useEffect(() => {
    if (isOpen && fundCode) {
      setLoading(true);
      api.get(`/market/fund_detail?code=${fundCode}`)
        .then(res => setData(res))
        .catch(err => console.error(err))
        .finally(() => setLoading(false));
    }
  }, [isOpen, fundCode]);

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Fon Detayı">
      {loading ? (
        <div className="py-4 space-y-3" aria-busy="true">
          <Skeleton variant="card" height="80px" />
          <Skeleton variant="card" height="180px" />
        </div>
      ) : data ? (
        <div className="space-y-4">
          <div className="bg-[rgba(255,255,255,0.03)] border border-[rgba(255,255,255,0.05)] rounded p-4">
            <h3 className="font-bold text-lg text-[var(--color-text-main)]">{data.fund_code}</h3>
            <p className="text-sm text-[var(--color-text-muted)]">{data.title}</p>
            
            <div className="mt-4 grid grid-cols-2 gap-4">
              <div>
                <div className="text-xs text-[var(--color-text-muted)]">Cari Fiyat (NAV)</div>
                <div className="font-semibold text-[var(--color-accent-blue)]">{parseFloat(data.price).toFixed(6)}</div>
              </div>
              <div>
                <div className="text-xs text-[var(--color-text-muted)]">Stopaj Oranı</div>
                <div className="font-semibold">{data.stopaj_rate}%</div>
              </div>
              <div>
                <div className="text-xs text-[var(--color-text-muted)]">Alış Valörü</div>
                <div className="font-semibold">T+{data.buy_valor_days}</div>
              </div>
              <div>
                <div className="text-xs text-[var(--color-text-muted)]">Satış Valörü</div>
                <div className="font-semibold">T+{data.sell_valor_days}</div>
              </div>
            </div>
          </div>

          <div className="bg-[rgba(255,255,255,0.03)] border border-[rgba(255,255,255,0.05)] rounded p-4 min-h-[250px]">
            <h4 className="text-sm font-semibold text-[var(--color-text-secondary)] mb-2">30 Günlük Fiyat Trendi</h4>
            {isHistoryLoading ? (
               <div className="flex justify-center items-center h-40">
                  <div className="w-6 h-6 border-2 border-[var(--color-primary)] border-t-transparent rounded-full animate-spin"></div>
               </div>
            ) : historyData && historyData.data && historyData.data.length > 0 ? (
               <div className="h-48">
                 <Line data={{
                       labels: historyData.data.map(d => {
                         const dt = new Date(d.date);
                         return dt.toLocaleDateString('tr-TR', { day: 'numeric', month: 'short' });
                       }),
                       datasets: [{
                         label: 'NAV',
                         data: historyData.data.map(d => parseFloat(d.price)),
                         borderColor: getThemeColor('--color-success', '#10B981'),
                         backgroundColor: 'color-mix(in srgb, var(--color-success) 10%, transparent)',
                         fill: true,
                         tension: 0.4,
                         borderWidth: 2,
                         pointRadius: 0,
                         pointHoverRadius: 4,
                       }]
                     }}
                     options={{
                       responsive: true,
                       maintainAspectRatio: false,
                       plugins: { 
                         legend: { display: false }, 
                         tooltip: { 
                           mode: 'index', 
                           intersect: false,
                           callbacks: {
                             title: (tooltipItems) => {
                               if (!tooltipItems.length) return '';
                               const rawDate = historyData.data[tooltipItems[0].dataIndex]?.date;
                               if (!rawDate) return '';
                               return new Date(rawDate).toLocaleDateString('tr-TR', {
                                 day: 'numeric',
                                 month: 'long',
                                 year: 'numeric'
                               });
                             },
                             label: (context) => `Fiyat: ₺${parseFloat(context.raw).toFixed(4)}`
                           }
                         } 
                       },
                       interaction: { mode: 'nearest', axis: 'x', intersect: false },
                       scales: {
                         y: { 
                           ticks: { 
                             color: getThemeColor('--color-text-muted', '#8896AB'), 
                             font: { size: 10 },
                             callback: (val) => `₺${val}` 
                           }, 
                           grid: { color: getThemeColor('--color-chart-grid', 'rgba(255,255,255,0.05)') } 
                         },
                         x: { 
                           ticks: { 
                             display: true, 
                             color: getThemeColor('--color-text-muted', '#8896AB'), 
                             font: { size: 10 },
                             maxTicksLimit: 6,
                             maxRotation: 0,
                             autoSkip: true,
                           }, 
                           grid: { color: getThemeColor('--color-chart-grid', 'rgba(255,255,255,0.03)') } 
                         }
                       }
                     }}
                  />
               </div>
            ) : (
               <div className="flex justify-center items-center h-40 text-xs text-[var(--color-text-muted)]">Geçmiş veri bulunamadı.</div>
            )}
          </div>

          <Button variant="primary" className="w-full" onClick={() => { onClose(); onTrade(data.fund_code, 'BUY', data.price); }}>
            Hızlı Alım / Satım Yap
          </Button>
        </div>
      ) : (
        <div className="py-8 text-center text-[var(--color-danger)]">Veri bulunamadı.</div>
      )}
    </Modal>
  );
}
