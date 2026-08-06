import React, { useState, useEffect } from 'react';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
import api from '../../services/api';
import { useMarketHistorical } from '../../hooks/useDashboardData';
import { Line } from 'react-chartjs-2';

export function BistDetailModal({ isOpen, onClose, stockCode, onTrade }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  
  // Use today's date minus 1 month for historical data by default
  const oneMonthAgo = new Date();
  oneMonthAgo.setMonth(oneMonthAgo.getMonth() - 1);
  const dateVal = oneMonthAgo.toISOString().split('T')[0];
  
  const { data: historyData, isLoading: isHistoryLoading } = useMarketHistorical(isOpen ? stockCode : null, dateVal);

  useEffect(() => {
    if (isOpen && stockCode) {
      setLoading(true);
      api.get(`/market/bist/${stockCode}`)
        .then(res => setData(res))
        .catch(err => console.error(err))
        .finally(() => setLoading(false));
    }
  }, [isOpen, stockCode]);

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Hisse Detayı">
      {loading ? (
        <div className="py-8 text-center text-[var(--color-text-muted)] animate-pulse">Veriler yükleniyor...</div>
      ) : data ? (
        <div className="space-y-4">
          <div className="bg-[rgba(255,255,255,0.03)] border border-[rgba(255,255,255,0.05)] rounded p-4">
            <h3 className="font-bold text-lg text-[var(--color-text-main)]">{data.symbol}</h3>
            <p className="text-sm text-[var(--color-text-muted)]">{data.details?.name || 'Hisse Senedi'}</p>
            
            <div className="mt-4 grid grid-cols-2 gap-4">
              <div>
                <div className="text-xs text-[var(--color-text-muted)]">Son Fiyat</div>
                <div className="font-semibold text-[var(--color-accent-blue)]">{parseFloat(data.price).toLocaleString('tr-TR', {style:'currency', currency:'TRY', minimumFractionDigits:2})}</div>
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
                 <Line 
                    data={{
                      labels: historyData.data.map(d => new Date(d.date).toLocaleDateString('tr-TR')),
                      datasets: [{
                        label: 'Kapanış',
                        data: historyData.data.map(d => parseFloat(d.price)),
                        borderColor: '#3B82F6',
                        backgroundColor: 'rgba(59, 130, 246, 0.1)',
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
                      plugins: { legend: { display: false }, tooltip: { mode: 'index', intersect: false } },
                      interaction: { mode: 'nearest', axis: 'x', intersect: false },
                      scales: {
                        y: { ticks: { color: '#94A3B8' }, grid: { color: 'rgba(255,255,255,0.05)' } },
                        x: { ticks: { display: false }, grid: { display: false } }
                      }
                    }}
                  />
               </div>
            ) : (
               <div className="flex justify-center items-center h-40 text-xs text-[var(--color-text-muted)]">Geçmiş veri bulunamadı.</div>
            )}
          </div>
          
          <Button variant="primary" className="w-full" onClick={() => { onClose(); onTrade(data.symbol, 'BUY', data.price); }}>
            Hızlı Alım / Satım Yap
          </Button>
        </div>
      ) : (
        <div className="py-8 text-center text-[var(--color-danger)]">Veri bulunamadı.</div>
      )}
    </Modal>
  );
}
