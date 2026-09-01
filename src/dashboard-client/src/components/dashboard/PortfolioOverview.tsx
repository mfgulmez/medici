import React from 'react';
import { Line, Doughnut } from 'react-chartjs-2';
import { Card, CardValue } from '../ui/Card';
import { Button } from '../ui/Button';
import { Skeleton } from '../ui/Skeleton';
import { getThemeColor } from '../../lib/utils';
import type { PortfolioData } from '../../types/portfolio';

export interface PortfolioOverviewProps {
  portfolio?: PortfolioData | null;
  performance?: any[] | null;
  isPortfolioLoading?: boolean;
  isPerfLoading?: boolean;
  onActionClick?: () => void;
}

export function PortfolioOverview({
  portfolio,
  performance,
  isPortfolioLoading = false,
  isPerfLoading = false,
  onActionClick,
}: PortfolioOverviewProps) {
  const takasHolding = portfolio?.holdings?.find((h: any) => h.asset_code === 'TAKAS');
  const takasTutar = takasHolding ? parseFloat((takasHolding as any).current_value || '0') : 0;

  return (
    <>
      <Card title="Total Value">
        {isPortfolioLoading ? (
          <Skeleton variant="line" width="128px" height="32px" />
        ) : (
          <CardValue>
            {parseFloat(portfolio?.total_value || '0').toLocaleString('tr-TR', {
              style: 'currency',
              currency: 'TRY',
            })}
          </CardValue>
        )}
      </Card>

      <Card title="Total Return">
        {isPortfolioLoading ? (
          <Skeleton variant="line" width="128px" height="32px" />
        ) : (
          <CardValue
            subtitle={`${parseFloat(portfolio?.total_return || '0') > 0 ? '+' : ''}${parseFloat(portfolio?.total_return || '0').toLocaleString('tr-TR', { style: 'currency', currency: 'TRY' })}`}
            className={
              (portfolio?.total_return_pct ?? 0) > 0
                ? 'text-success'
                : (portfolio?.total_return_pct ?? 0) < 0
                  ? 'text-danger'
                  : ''
            }
          >
            {(portfolio?.total_return_pct ?? 0) > 0 ? '+' : ''}
            {portfolio?.total_return_pct?.toFixed(2) || '0.00'}%
          </CardValue>
        )}
      </Card>

      <Card
        title="Cash Balance"
        titleAction={
          <Button variant="primary" size="sm" onClick={onActionClick}>
            İşlem
          </Button>
        }
      >
        {isPortfolioLoading ? (
          <Skeleton variant="line" width="128px" height="32px" />
        ) : (
          <div className="flex flex-col gap-3">
            <CardValue subtitle="Kullanılabilir Serbest Bakiye">
              {parseFloat(portfolio?.cash_balance || '0').toLocaleString('tr-TR', {
                style: 'currency',
                currency: 'TRY',
              })}
            </CardValue>

            {takasTutar > 0 && (
              <div className="border-warning/20 mt-1 flex items-center justify-between rounded border bg-black/20 p-2.5">
                <span className="text-warning flex items-center gap-1.5 text-[10px] font-semibold tracking-wider uppercase">
                  <svg
                    aria-hidden="true"
                    className="h-3.5 w-3.5"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth="2"
                      d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"
                    ></path>
                  </svg>
                  Takas Alacağı (Valörlü)
                </span>
                <span className="font-mono text-sm font-bold text-white">
                  {takasTutar.toLocaleString('tr-TR', { style: 'currency', currency: 'TRY' })}
                </span>
              </div>
            )}
          </div>
        )}
      </Card>

      <Card title="Performance History (30 Days)" className="min-h-[300px] md:col-span-2">
        {isPerfLoading ? (
          <Skeleton variant="card" className="mt-4 h-48 w-full sm:h-64" />
        ) : (
          <div className="mt-4 h-48 w-full sm:h-64">
            {performance && performance.length > 0 ? (
              <div
                role="img"
                aria-label="30-day portfolio performance trend"
                style={{ width: '100%', height: '100%' }}
              >
                <Line
                  data={{
                    labels: performance.map((p) =>
                      new Date(p.timestamp).toLocaleDateString('tr-TR')
                    ),
                    datasets: [
                      {
                        label: 'Total Value',
                        data: performance.map((p) => parseFloat(p.total_value)),
                        borderColor: '#3B82F6',
                        backgroundColor: 'rgba(59, 130, 246, 0.15)',
                        fill: true,
                        tension: 0.4,
                      },
                    ],
                  }}
                  options={{
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: {
                      y: {
                        ticks: { color: '#CBD5E1' },
                        grid: { color: 'rgba(255, 255, 255, 0.05)' },
                      },
                      x: { ticks: { color: '#CBD5E1' }, grid: { display: false } },
                    },
                  }}
                />
              </div>
            ) : (
              <div className="text-text-muted flex h-full w-full items-center justify-center">
                Veri bulunmuyor
              </div>
            )}
          </div>
        )}
      </Card>

      <Card title="Asset Allocation" className="min-h-[300px]">
        {isPortfolioLoading ? (
          <div className="mt-4 flex h-48 w-full items-center justify-center sm:h-64">
            <Skeleton variant="circle" className="h-48 w-48" />
          </div>
        ) : (
          <div className="mt-4 flex h-48 w-full items-center justify-center sm:h-64">
            {portfolio?.allocation && Object.keys(portfolio.allocation).length > 0 ? (
              <div
                role="img"
                aria-label="Portfolio asset allocation breakdown"
                style={{ width: '100%', height: '100%' }}
              >
                <Doughnut
                  data={{
                    labels: Object.keys(portfolio.allocation),
                    datasets: [
                      {
                        data: Object.values(portfolio.allocation),
                        backgroundColor: [
                          getThemeColor('--color-primary', '#3B82F6'),
                          getThemeColor('--color-success', '#10B981'),
                          getThemeColor('--color-warning', '#F59E0B'),
                          getThemeColor('--color-danger', '#EF4444'),
                          getThemeColor('--color-accent-purple', '#9333ea'),
                        ],
                        borderWidth: 0,
                        hoverOffset: 4,
                      },
                    ],
                  }}
                  options={{
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                      legend: { position: 'right', labels: { color: 'var(--color-text-main)' } },
                    },
                    cutout: '75%',
                  }}
                />
              </div>
            ) : (
              <div className="text-text-muted mt-8 flex flex-col items-center justify-center space-y-4">
                <span className="text-sm">Portföyünüz şu an boş.</span>
                <Button variant="primary" size="sm" onClick={onActionClick}>
                  İlk İşleminizi Yapın
                </Button>
              </div>
            )}
          </div>
        )}
      </Card>
    </>
  );
}
