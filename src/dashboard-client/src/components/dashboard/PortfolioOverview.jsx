import React from 'react';
import { Line, Doughnut } from 'react-chartjs-2';
import { Card, CardValue } from '../ui/Card';
import { Button } from '../ui/Button';
import { Skeleton } from '../ui/Skeleton';
import { getThemeColor } from '../../lib/utils';

export function PortfolioOverview({ portfolio, performance, isPortfolioLoading, isPerfLoading, onActionClick }) {
  const takasHolding = portfolio?.holdings?.find(h => h.asset_code === 'TAKAS');
  const takasTutar = takasHolding ? parseFloat(takasHolding.current_value || 0) : 0;

  return (
    <>
      <Card title="Total Value">
        {isPortfolioLoading ? (
           <Skeleton variant="line" width="128px" height="32px" />
        ) : (
           <CardValue>{parseFloat(portfolio?.total_value || 0).toLocaleString('tr-TR', { style: 'currency', currency: 'TRY' })}</CardValue>
        )}
      </Card>
      
      <Card title="Total Return">
        {isPortfolioLoading ? (
           <Skeleton variant="line" width="128px" height="32px" />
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
           <Skeleton variant="line" width="128px" height="32px" />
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
          <Skeleton variant="card" className="w-full h-48 sm:h-64 mt-4" />
        ) : (
          <div className="w-full h-48 sm:h-64 mt-4">
            {performance && performance.length > 0 ? (
              <div role="img" aria-label="30-day portfolio performance trend" style={{ width: '100%', height: '100%' }}>
                <Line 
                  data={{
                    labels: performance.map(p => new Date(p.timestamp).toLocaleDateString('tr-TR')),
                    datasets: [{
                      label: 'Total Value',
                      data: performance.map(p => parseFloat(p.total_value)),
                      borderColor: '#3B82F6',
                      backgroundColor: 'rgba(59, 130, 246, 0.15)',
                      fill: true,
                      tension: 0.4
                    }]
                  }}
                  options={{
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: {
                      y: { ticks: { color: '#CBD5E1' }, grid: { color: 'rgba(255, 255, 255, 0.05)' } },
                      x: { ticks: { color: '#CBD5E1' }, grid: { display: false } }
                    }
                  }}
                />
              </div>
            ) : (
              <div className="w-full h-full flex items-center justify-center text-[var(--color-text-muted)]">Veri bulunmuyor</div>
            )}
          </div>
        )}
      </Card>

      <Card title="Asset Allocation" className="min-h-[300px]">
        {isPortfolioLoading ? (
          <div className="w-full h-48 sm:h-64 mt-4 flex items-center justify-center">
            <Skeleton variant="circle" className="w-48 h-48" />
          </div>
        ) : (
          <div className="w-full h-48 sm:h-64 mt-4 flex items-center justify-center">
            {portfolio?.allocation && Object.keys(portfolio.allocation).length > 0 ? (
              <div role="img" aria-label="Portfolio asset allocation breakdown" style={{ width: '100%', height: '100%' }}>
                <Doughnut 
                  data={{
                    labels: Object.keys(portfolio.allocation),
                    datasets: [{
                      data: Object.values(portfolio.allocation),
                      backgroundColor: [
                        getThemeColor('--color-primary', '#3B82F6'),
                        getThemeColor('--color-success', '#10B981'),
                        getThemeColor('--color-warning', '#F59E0B'),
                        getThemeColor('--color-danger', '#EF4444'),
                        getThemeColor('--color-accent-purple', '#9333ea')
                      ],
                      borderWidth: 0,
                      hoverOffset: 4
                    }]
                  }}
                  options={{
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { position: 'right', labels: { color: 'var(--color-text-main)' } } },
                    cutout: '75%'
                  }}
                />
              </div>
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
