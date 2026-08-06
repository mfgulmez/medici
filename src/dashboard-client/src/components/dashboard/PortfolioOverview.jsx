import React from 'react';
import { Line, Doughnut } from 'react-chartjs-2';
import { Card, CardValue } from '../ui/Card';
import { Button } from '../ui/Button';

export function PortfolioOverview({ portfolio, performance, isPortfolioLoading, isPerfLoading, onActionClick }) {
  const takasHolding = portfolio?.holdings?.find(h => h.asset_code === 'TAKAS');
  const takasTutar = takasHolding ? parseFloat(takasHolding.current_value || 0) : 0;

  return (
    <>
      <Card title="Total Value">
        {isPortfolioLoading ? (
           <div className="h-8 w-32 bg-white/10 rounded animate-pulse"></div>
        ) : (
           <CardValue>{parseFloat(portfolio?.total_value || 0).toLocaleString('tr-TR', { style: 'currency', currency: 'TRY' })}</CardValue>
        )}
      </Card>
      
      <Card title="Total Return">
        {isPortfolioLoading ? (
           <div className="h-8 w-32 bg-white/10 rounded animate-pulse"></div>
        ) : (
           <CardValue 
              subtitle={`${parseFloat(portfolio?.total_return || 0) > 0 ? '+' : ''}${parseFloat(portfolio?.total_return || 0).toLocaleString('tr-TR', { style: 'currency', currency: 'TRY' })}`}
              className={portfolio?.total_return_pct > 0 ? 'text-[var(--color-success)]' : portfolio?.total_return_pct < 0 ? 'text-[var(--color-danger)]' : ''}
           >
              {portfolio?.total_return_pct > 0 ? '+' : ''}{portfolio?.total_return_pct?.toFixed(2) || '0.00'}%
           </CardValue>
        )}
      </Card>

      <Card 
        title="Cash Balance" 
        titleAction={<Button variant="primary" size="sm" onClick={onActionClick}>İşlem</Button>}
      >
        {isPortfolioLoading ? (
           <div className="h-8 w-32 bg-white/10 rounded animate-pulse"></div>
        ) : (
           <div className="flex flex-col gap-3">
             <CardValue subtitle="Kullanılabilir Serbest Bakiye">
               {parseFloat(portfolio?.cash_balance || 0).toLocaleString('tr-TR', { style: 'currency', currency: 'TRY' })}
             </CardValue>
             
             {takasTutar > 0 && (
               <div className="flex justify-between items-center bg-black/20 p-2.5 rounded border border-[var(--color-warning)]/20 mt-1">
                 <span className="text-[10px] text-[var(--color-warning)] uppercase tracking-wider font-semibold flex items-center gap-1.5">
                   <svg aria-hidden="true" className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg>
                   Takas Alacağı (Valörlü)
                 </span>
                 <span className="text-sm font-mono text-white font-bold">{takasTutar.toLocaleString('tr-TR', { style: 'currency', currency: 'TRY' })}</span>
               </div>
             )}
           </div>
        )}
      </Card>

      <Card title="Performance History (30 Days)" className="md:col-span-2 min-h-[300px]">
        {isPerfLoading ? (
          <div className="w-full h-full flex items-center justify-center">Yükleniyor...</div>
        ) : (
          <div className="w-full h-48 sm:h-64 mt-4">
            {performance && performance.length > 0 ? (
              <Line 
                data={{
                  labels: performance.map(p => new Date(p.timestamp).toLocaleDateString('tr-TR')),
                  datasets: [{
                    label: 'Total Value',
                    data: performance.map(p => parseFloat(p.total_value)),
                    borderColor: '#3B82F6',
                    backgroundColor: 'rgba(59, 130, 246, 0.1)',
                    fill: true,
                    tension: 0.4
                  }]
                }}
                options={{
                  responsive: true,
                  maintainAspectRatio: false,
                  plugins: { legend: { display: false } },
                  scales: {
                    y: { ticks: { color: '#94A3B8' }, grid: { color: 'rgba(255,255,255,0.05)' } },
                    x: { ticks: { color: '#94A3B8' }, grid: { display: false } }
                  }
                }}
              />
            ) : (
              <div className="w-full h-full flex items-center justify-center text-[var(--color-text-muted)]">Veri bulunmuyor</div>
            )}
          </div>
        )}
      </Card>

      <Card title="Asset Allocation" className="min-h-[300px]">
        {isPortfolioLoading ? (
          <div className="w-full h-full flex items-center justify-center">Yükleniyor...</div>
        ) : (
          <div className="w-full h-48 sm:h-64 mt-4 flex items-center justify-center">
            {portfolio?.allocation && Object.keys(portfolio.allocation).length > 0 ? (
              <Doughnut 
                data={{
                  labels: Object.keys(portfolio.allocation),
                  datasets: [{
                    data: Object.values(portfolio.allocation),
                    backgroundColor: ['#3B82F6', '#10B981', '#F59E0B', '#EF4444', '#8B5CF6'],
                    borderWidth: 0,
                    hoverOffset: 4
                  }]
                }}
                options={{
                  responsive: true,
                  maintainAspectRatio: false,
                  plugins: { legend: { position: 'right', labels: { color: '#F1F5F9' } } },
                  cutout: '75%'
                }}
              />
            ) : (
              <div className="flex flex-col items-center justify-center space-y-4 text-[var(--color-text-muted)] mt-8">
                <span className="text-sm">Portföyünüz şu an boş.</span>
                <Button variant="primary" size="sm" onClick={onActionClick}>İlk İşleminizi Yapın</Button>
              </div>
            )}
          </div>
        )}
      </Card>
    </>
  );
}
