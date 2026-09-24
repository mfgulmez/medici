import React from 'react';
import { useTranslation } from 'react-i18next';
import { Line, Doughnut } from 'react-chartjs-2';
import { Clock, Sparkles } from 'lucide-react';
import { Card, CardValue } from '../ui/Card';
import { Button } from '../ui/Button';
import { Skeleton } from '../ui/Skeleton';
import { StateView } from '../ui/StateView';
import { useModalStore } from '../../stores/useModalStore';
import { useChartTheme } from '../../hooks/useChartTheme';
import { formatDateSafe } from '../../lib/formatters';
import type { PortfolioData } from '../../types/portfolio';

export interface PortfolioOverviewProps {
  portfolio?: PortfolioData | null;
  performance?: any[] | null;
  isPortfolioLoading?: boolean;
  isPerfLoading?: boolean;
  isPortfolioError?: boolean;
  isPerfError?: boolean;
  portfolioError?: Error | string | null;
  perfError?: Error | string | null;
  onRetryPortfolio?: () => void;
  onRetryPerf?: () => void;
  onActionClick?: () => void;
}

export function PortfolioOverview({
  portfolio,
  performance,
  isPortfolioLoading = false,
  isPerfLoading = false,
  isPortfolioError = false,
  isPerfError = false,
  portfolioError = null,
  perfError = null,
  onRetryPortfolio,
  onRetryPerf,
  onActionClick,
}: PortfolioOverviewProps) {
  const { t } = useTranslation(['portfolio', 'common']);
  const openModal = useModalStore((state) => state.openModal);
  const chartTheme = useChartTheme();
  const takasHolding = portfolio?.holdings?.find((h: any) => h.asset_code === 'TAKAS');
  const takasTutar = takasHolding ? parseFloat((takasHolding as any).current_value || '0') : 0;

  return (
    <>
      <Card title={t('portfolio:overview.netAssetValue', 'Net Portföy Değeri')}>
        <StateView
          isLoading={isPortfolioLoading}
          loadingSkeleton={<Skeleton variant="line" width="128px" height="32px" />}
          isError={isPortfolioError}
          error={portfolioError}
          onRetry={onRetryPortfolio}
        >
          <CardValue>
            {parseFloat(portfolio?.total_value || '0').toLocaleString('tr-TR', {
              style: 'currency',
              currency: 'TRY',
            })}
          </CardValue>
        </StateView>
      </Card>

      <Card title={t('portfolio:overview.totalReturn', 'Toplam Getiri')}>
        <StateView
          isLoading={isPortfolioLoading}
          loadingSkeleton={<Skeleton variant="line" width="128px" height="32px" />}
          isError={isPortfolioError}
          error={portfolioError}
          onRetry={onRetryPortfolio}
        >
          <CardValue
            subtitle={`${parseFloat(portfolio?.total_return || '0') > 0 ? '+' : ''}${parseFloat(
              portfolio?.total_return || '0'
            ).toLocaleString('tr-TR', { style: 'currency', currency: 'TRY' })}`}
            className={
              (portfolio?.total_return_pct ?? 0) > 0
                ? 'text-success'
                : (portfolio?.total_return_pct ?? 0) < 0
                  ? 'text-danger'
                  : 'text-text-muted'
            }
          >
            {(portfolio?.total_return_pct ?? 0) > 0 ? '+' : ''}
            {portfolio?.total_return_pct?.toFixed(2) || '0.00'}%
          </CardValue>
        </StateView>
      </Card>

      <Card
        title={t('portfolio:overview.cashBalance', 'Nakit Bakiye')}
        titleAction={
          <Button variant="primary" size="sm" onClick={onActionClick}>
            {t('common:actions.confirm', 'İşlem')}
          </Button>
        }
      >
        <StateView
          isLoading={isPortfolioLoading}
          loadingSkeleton={<Skeleton variant="line" width="128px" height="32px" />}
          isError={isPortfolioError}
          error={portfolioError}
          onRetry={onRetryPortfolio}
        >
          <div className="flex flex-col gap-3">
            <CardValue
              subtitle={t('portfolio:valorTimeline.t0Cash', 'Kullanılabilir Serbest Bakiye')}
            >
              {parseFloat(portfolio?.cash_balance || '0').toLocaleString('tr-TR', {
                style: 'currency',
                currency: 'TRY',
              })}
            </CardValue>

            {takasTutar > 0 && (
              <div className="border-warning-border bg-warning-subtle mt-1 flex items-center justify-between rounded-xl border p-2.5">
                <span className="text-2xs text-warning flex items-center gap-1.5 font-semibold tracking-wider uppercase">
                  <Clock className="h-3.5 w-3.5" aria-hidden="true" />
                  {t('portfolio:valorTimeline.pendingSettlements', 'Takas Alacağı (Valörlü)')}
                </span>
                <span className="text-text-main font-mono text-sm font-bold">
                  {takasTutar.toLocaleString('tr-TR', { style: 'currency', currency: 'TRY' })}
                </span>
              </div>
            )}
          </div>
        </StateView>
      </Card>

      <Card
        title={t('portfolio:overview.title', 'Performans Geçmişi')}
        className="min-h-[300px] md:col-span-2"
      >
        <StateView
          isLoading={isPerfLoading}
          loadingSkeleton={<Skeleton variant="card" className="mt-4 h-48 w-full sm:h-64" />}
          isError={isPerfError}
          error={perfError}
          onRetry={onRetryPerf}
          isEmpty={!isPerfLoading && !isPerfError && (!performance || performance.length === 0)}
          emptyTitle={t('common:status.empty', 'Performans Geçmişi Yok')}
          emptyMessage={t(
            'portfolio:history.emptyState',
            'Portföyünüzün 30 günlük getiri eğrisi işlem yaptıkça burada çizilecektir.'
          )}
        >
          <div className="mt-4 h-48 w-full sm:h-64">
            {performance && performance.length > 0 && (
              <div
                role="img"
                aria-label={t('common:aria.chartCanvas', '30 Günlük Portföy Performans Grafiği')}
                className="h-full w-full"
              >
                <Line
                  data={{
                    labels: performance.map((p) =>
                      formatDateSafe(p.timestamp || p.date || p.created_at, {
                        day: '2-digit',
                        month: 'short',
                      })
                    ),
                    datasets: [
                      {
                        label: 'Total Value',
                        data: performance.map((p) => {
                          const val = p.total_value ?? p.portfolio_value ?? 0;
                          const num = typeof val === 'number' ? val : parseFloat(String(val || 0));
                          return isNaN(num) ? 0 : num;
                        }),
                        borderColor: chartTheme.primary,
                        backgroundColor: chartTheme.primaryFill,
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
                        ticks: { color: chartTheme.textColor },
                        grid: { color: chartTheme.gridColor },
                      },
                      x: { ticks: { color: chartTheme.textColor }, grid: { display: false } },
                    },
                  }}
                />
              </div>
            )}
          </div>
        </StateView>
      </Card>

      <Card
        title="Asset Allocation"
        titleAction={
          <Button
            variant="ghost"
            size="sm"
            className="text-primary hover:bg-primary/10 h-7 gap-1.5 px-2 text-xs"
            aria-label={t('common:aria.explainWidget', {
              name: t('common:aria.assetAllocation', 'Portföy Dağılımı'),
              defaultValue: 'Portföy Dağılımını AI ile Değerlendir',
            })}
            onClick={() =>
              openModal('agent', {
                initialPrompt:
                  'Mevcut portföy varlık dağılımımı, hisse/fon/nakit ağırlıklarımı ve risk konsantrasyonunu analiz et.',
              })
            }
          >
            <Sparkles className="h-3.5 w-3.5" />
            <span>AI Analizi</span>
          </Button>
        }
        className="min-h-[300px]"
      >
        <StateView
          isLoading={isPortfolioLoading}
          loadingSkeleton={
            <div className="mt-4 flex h-48 w-full items-center justify-center sm:h-64">
              <Skeleton variant="circle" className="h-48 w-48" />
            </div>
          }
          isError={isPortfolioError}
          error={portfolioError}
          onRetry={onRetryPortfolio}
        >
          <div className="mt-4 flex h-48 w-full items-center justify-center sm:h-64">
            {portfolio?.allocation && Object.keys(portfolio.allocation).length > 0 ? (
              <div
                role="img"
                aria-label={t('common:aria.assetAllocation', 'Varlık Dağılım Grafiği')}
                className="h-full w-full"
              >
                <Doughnut
                  data={{
                    labels: Object.keys(portfolio.allocation),
                    datasets: [
                      {
                        data: Object.values(portfolio.allocation),
                        backgroundColor: [
                          chartTheme.primary,
                          chartTheme.success,
                          chartTheme.danger,
                          chartTheme.purple,
                          '#f59e0b',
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
                      legend: { position: 'right', labels: { color: chartTheme.textColor } },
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
        </StateView>
      </Card>
    </>
  );
}
