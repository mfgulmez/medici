import React from 'react';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
import { Skeleton } from '../ui/Skeleton';
import { StateView } from '../ui/StateView';
import { Badge } from '../ui/Badge';
import { useMarketHistorical, useFundDetail } from '../../hooks/useDashboardData';
import { TrendingUp, TrendingDown, ShieldCheck, PieChart } from 'lucide-react';
import { useTimeframe, usePriceHistoryStats } from '../../hooks/usePriceHistoryStats';
import { PriceHistoryChart } from '../dashboard/PriceHistoryChart';

export interface FundDetailModalProps {
  isOpen: boolean;
  onClose: () => void;
  fundCode?: string | null;
  onTrade: (code: string, action: 'BUY' | 'SELL', price: any) => void;
}

export function FundDetailModal({ isOpen, onClose, fundCode, onTrade }: FundDetailModalProps) {
  const { timeframe, setTimeframe, selectedTf, startDate } = useTimeframe('1M');

  const {
    data,
    isLoading: loading,
    isError,
    error,
    refetch,
  } = useFundDetail(isOpen ? fundCode : null);

  const { data: historyData, isLoading: isHistoryLoading } = useMarketHistorical(
    isOpen ? fundCode || '' : null,
    startDate
  );

  const currentPrice = data ? parseFloat(String(data.price || 0)) : 0;
  const { normalizedHistory, stats } = usePriceHistoryStats(historyData, currentPrice, startDate);

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Fon Detayı" maxWidth="max-w-xl">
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
        emptyTitle="Fon Bulunamadı"
        emptyMessage="Seçilen TEFAS fonu detayları alınamadı."
      >
        {data && (
          <div className="space-y-3">
            <div className="relative overflow-hidden rounded-xl border border-border-card bg-surface-card p-4">
              <div className="bg-success absolute top-0 left-0 h-1 w-full" />

              <div className="flex items-start justify-between gap-3">
                <div className="flex min-w-0 items-center gap-3">
                  <div className="border border-success-border bg-success-muted text-success flex h-10 w-10 shrink-0 items-center justify-center rounded-xl">
                    <PieChart className="h-5 w-5" />
                  </div>
                  <div className="min-w-0">
                    <h3 className="font-heading text-lg leading-tight font-bold tracking-tight text-text-main">
                      {data.fund_code}
                    </h3>
                    <p className="mt-0.5 truncate text-xs text-text-muted" title={data.title}>
                      {data.title || 'TEFAS Yatırım Fonu'}
                    </p>
                  </div>
                </div>

                <Badge variant="success" size="sm">
                  TEFAS
                </Badge>
              </div>

              <div className="mt-3 flex items-end justify-between border-t border-border-subtle pt-2.5">
                <div>
                  <div className="text-2xs font-medium tracking-wider text-text-muted uppercase">
                    Cari Fiyat (NAV)
                  </div>
                  <div className="mt-0.5 font-mono text-xl font-bold tracking-tight text-text-main">
                    {currentPrice > 0
                      ? currentPrice.toLocaleString('tr-TR', {
                          style: 'currency',
                          currency: 'TRY',
                          minimumFractionDigits: 4,
                          maximumFractionDigits: 6,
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
              dataLabel="Birim Pay Fiyatı (NAV)"
              colorVar="--color-success"
              fallbackColor="#10B981"
            />

            <div className="grid grid-cols-2 gap-2">
              <div className="rounded-lg border border-border-subtle bg-surface-subtle p-2.5">
                <span className="text-2xs text-text-muted uppercase font-semibold">Alış Valörü</span>
                <p className="mt-0.5 font-mono text-sm font-bold text-text-main">
                  T+{data.buy_valor_days ?? 1}
                </p>
              </div>
              <div className="rounded-lg border border-border-subtle bg-surface-subtle p-2.5">
                <span className="text-2xs text-text-muted uppercase font-semibold">Satış Valörü</span>
                <p className="mt-0.5 font-mono text-sm font-bold text-text-main">
                  T+{data.sell_valor_days ?? 2}
                </p>
              </div>
            </div>

            <div className="flex items-center gap-1.5 rounded-lg border border-border-subtle bg-surface-subtle p-2 text-2xs text-text-muted">
              <ShieldCheck className="h-3.5 w-3.5 text-success shrink-0" />
              <span>TEFAS ileri fiyatlama prensipleri gereğince valörlü işlem görür.</span>
            </div>

            <div className="flex gap-2 pt-1">
              <Button
                variant="success"
                className="flex-1"
                onClick={() => {
                  onTrade(data.fund_code, 'BUY', currentPrice);
                  onClose();
                }}
              >
                Fon Alış Emri
              </Button>
              <Button
                variant="danger"
                className="flex-1"
                onClick={() => {
                  onTrade(data.fund_code, 'SELL', currentPrice);
                  onClose();
                }}
              >
                Fon Satış Emri
              </Button>
            </div>
          </div>
        )}
      </StateView>
    </Modal>
  );
}
