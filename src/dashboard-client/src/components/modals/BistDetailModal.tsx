import React from 'react';
import { useTranslation } from 'react-i18next';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
import { Skeleton } from '../ui/Skeleton';
import { StateView } from '../ui/StateView';
import { Badge } from '../ui/Badge';
import { useMarketHistorical, useBistDetail } from '../../hooks/useDashboardData';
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
  const { t } = useTranslation(['modals', 'common']);
  const { timeframe, setTimeframe, selectedTf, startDate } = useTimeframe('1M');

  const {
    data,
    isLoading: loading,
    isError,
    error,
    refetch,
  } = useBistDetail(isOpen ? stockCode : null);

  const { data: historyData, isLoading: isHistoryLoading } = useMarketHistorical(
    isOpen ? stockCode || '' : null,
    startDate
  );

  const currentPrice = data ? parseFloat(String(data.price || 0)) : 0;
  const { normalizedHistory, stats } = usePriceHistoryStats(historyData, currentPrice, startDate);

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={t('modals:bistDetail.title', 'Hisse Detayı')}
      maxWidth="max-w-xl"
    >
      <StateView
        isLoading={loading}
        loadingSkeleton={
          <div className="space-y-3 py-4" aria-busy="true">
            <Skeleton variant="card" height="100px" />
            <Skeleton variant="card" height="180px" />
          </div>
        }
        isError={isError}
        error={error}
        onRetry={refetch}
        isEmpty={!loading && !isError && !data}
        emptyTitle={t('modals:bistDetail.emptyTitle', 'Hisse Bulunamadı')}
        emptyMessage={t(
          'modals:bistDetail.emptyMessage',
          'Seçilen hisse senedi detayları alınamadı.'
        )}
      >
        {data && (
          <div className="space-y-3">
            <div className="border-border-card bg-surface-card relative overflow-hidden rounded-xl border p-4">
              <div className="bg-primary absolute top-0 left-0 h-1 w-full" />

              <div className="flex items-start justify-between gap-3">
                <div className="flex min-w-0 items-center gap-3">
                  <div className="border-primary/30 bg-primary-muted text-primary flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border">
                    <Landmark className="h-5 w-5" />
                  </div>
                  <div className="min-w-0">
                    <h3 className="font-heading text-text-main text-lg leading-tight font-bold tracking-tight">
                      {data.symbol}
                    </h3>
                    <p
                      className="text-text-muted mt-0.5 truncate text-xs"
                      title={data.details?.name}
                    >
                      {data.details?.name || 'BİST Hisse Senedi'}
                    </p>
                  </div>
                </div>

                <Badge variant="primary" size="sm">
                  BİST
                </Badge>
              </div>

              <div className="border-border-subtle mt-3 flex items-end justify-between border-t pt-2.5">
                <div>
                  <div className="text-2xs text-text-muted font-medium tracking-wider uppercase">
                    {t('modals:bistDetail.lastPrice', 'Son Fiyat')}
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
                  <Badge
                    variant={stats.changePct >= 0 ? 'success' : 'danger'}
                    icon={
                      stats.changePct >= 0 ? (
                        <TrendingUp className="h-3.5 w-3.5" />
                      ) : (
                        <TrendingDown className="h-3.5 w-3.5" />
                      )
                    }
                  >
                    %{stats.changePct > 0 ? '+' : ''}
                    {stats.changePct.toFixed(2)}
                  </Badge>
                )}
              </div>
            </div>

            <PriceHistoryChart
              timeframe={timeframe}
              setTimeframe={setTimeframe}
              selectedTf={selectedTf}
              isHistoryLoading={isHistoryLoading}
              normalizedHistory={normalizedHistory}
              dataLabel={t('modals:bistDetail.priceLabel', 'Fiyat')}
            />

            <div className="border-border-subtle bg-surface-subtle text-2xs text-text-muted flex items-center gap-1.5 rounded-lg border p-2">
              <ShieldCheck className="text-success h-3.5 w-3.5 shrink-0" />
              <span>
                {t(
                  'modals:bistDetail.delayedNotice',
                  'Borsa İstanbul (BİST) verileri 15 dakika gecikmeli olarak gösterilmektedir.'
                )}
              </span>
            </div>

            <div className="flex gap-2 pt-1">
              <Button
                variant="success"
                className="flex-1"
                onClick={() => {
                  onTrade(data.symbol, 'BUY', currentPrice);
                  onClose();
                }}
              >
                {t('modals:bistDetail.buyOrder', 'Alış Emri')}
              </Button>
              <Button
                variant="danger"
                className="flex-1"
                onClick={() => {
                  onTrade(data.symbol, 'SELL', currentPrice);
                  onClose();
                }}
              >
                {t('modals:bistDetail.sellOrder', 'Satış Emri')}
              </Button>
            </div>
          </div>
        )}
      </StateView>
    </Modal>
  );
}
