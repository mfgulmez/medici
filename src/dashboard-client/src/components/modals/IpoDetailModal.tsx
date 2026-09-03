import React from 'react';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
import { Badge } from '../ui/Badge';
import { useMarketHistorical } from '../../hooks/useDashboardData';
import { STATUS_CONFIG, DEFAULT_CONFIG } from '../../constants/ipoStatus';
import { useTimeframe, usePriceHistoryStats } from '../../hooks/usePriceHistoryStats';
import { PriceHistoryChart } from '../dashboard/PriceHistoryChart';

interface InfoCellProps {
  label: string;
  value?: string | number | null;
  valueColorClass?: string;
  mono?: boolean;
}

function InfoCell({ label, value, valueColorClass, mono }: InfoCellProps) {
  return (
    <div>
      <div className="mb-1 text-2xs font-medium tracking-wider text-text-muted uppercase">
        {label}
      </div>
      <div
        className={`text-sm font-semibold ${mono ? 'font-mono tracking-tight' : ''} ${
          valueColorClass || 'text-text-main'
        }`}
      >
        {value || '—'}
      </div>
    </div>
  );
}

export interface IpoDetailModalProps {
  isOpen: boolean;
  onClose: () => void;
  ipoData?: any | null;
  onTrade?: (code: string, action: 'BUY' | 'SELL', price: any) => void;
}

export function IpoDetailModal({ isOpen, onClose, ipoData, onTrade }: IpoDetailModalProps) {
  const { timeframe, setTimeframe, selectedTf, startDate } = useTimeframe('1M');

  const status = (ipoData?.status || '').toUpperCase();
  const cfg = STATUS_CONFIG[status] || DEFAULT_CONFIG;

  const assetCode = ipoData?.asset_code || ipoData?.code || '';
  const companyName = ipoData?.company || ipoData?.company_name || ipoData?.name || '';
  const bookDates = ipoData?.book_building_dates || '';

  const isChartable =
    status === 'LISTED' || status === 'COMPLETED' || status === 'BORSADA İŞLEM GÖREN';
  const { data: historyData, isLoading: isHistoryLoading } = useMarketHistorical(
    isOpen && isChartable ? assetCode : null,
    startDate
  );

  const rawPrice = parseFloat(String(ipoData?.price || 0));
  const bistPrice = parseFloat(String(ipoData?.bist_price || 0));
  const lastHistPrice = historyData?.data?.length
    ? parseFloat(String(historyData.data[historyData.data.length - 1].price || 0))
    : 0;
  const price = rawPrice > 0 ? rawPrice : bistPrice > 0 ? bistPrice : lastHistPrice;

  const priceFormatted =
    price > 0
      ? price.toLocaleString('tr-TR', {
          style: 'currency',
          currency: 'TRY',
          minimumFractionDigits: 2,
        })
      : '—';

  const { normalizedHistory } = usePriceHistoryStats(historyData, price, startDate);

  if (!ipoData) return null;

  const ipoVariant =
    status === 'LISTED'
      ? 'neon'
      : status === 'UPCOMING'
        ? 'info'
        : status === 'DRAFT'
          ? 'warning'
          : 'neutral';

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Halka Arz Detayı" maxWidth="max-w-xl">
      <div className="space-y-3">
        <div className="relative overflow-hidden rounded-xl border border-border-card bg-surface-card p-4 transition-all duration-300">
          <div className="bg-primary absolute top-0 left-0 h-1 w-full" />

          <div className="flex items-center justify-between gap-3">
            <div className="flex min-w-0 items-center gap-3">
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-primary/30 bg-primary-muted text-primary">
                {cfg.icon}
              </div>

              <div className="min-w-0">
                <h3 className="font-heading text-base leading-tight font-bold tracking-tight text-text-main">
                  {assetCode}
                </h3>
                <p className="mt-0.5 truncate text-xs text-text-muted" title={companyName}>
                  {companyName}
                </p>
              </div>
            </div>

            <Badge variant={ipoVariant} size="sm">
              {cfg.label}
            </Badge>
          </div>
        </div>

        <div className="rounded-xl border border-border-card bg-surface-card p-3.5">
          <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-3">
            <InfoCell label="BİST Kodu" value={assetCode} mono />
            <InfoCell label="Talep Toplama" value={bookDates || 'Tamamlandı'} />
            <InfoCell
              label={rawPrice > 0 ? 'Halka Arz Fiyatı' : 'Fiyat'}
              value={
                rawPrice > 0
                  ? rawPrice.toLocaleString('tr-TR', { style: 'currency', currency: 'TRY' })
                  : priceFormatted
              }
              valueColorClass="text-text-secondary"
              mono
            />
            {bistPrice > 0 && rawPrice > 0 && (
              <>
                <InfoCell
                  label="Güncel Piyasa Fiyatı"
                  value={bistPrice.toLocaleString('tr-TR', { style: 'currency', currency: 'TRY' })}
                  valueColorClass="text-primary"
                  mono
                />
                <InfoCell
                  label="Arzdan Getiri"
                  value={`${((bistPrice - rawPrice) / rawPrice) * 100 >= 0 ? '+' : ''}${(((bistPrice - rawPrice) / rawPrice) * 100).toFixed(2)}%`}
                  valueColorClass={
                    (bistPrice - rawPrice) / rawPrice >= 0 ? 'text-success' : 'text-danger'
                  }
                  mono
                />
              </>
            )}
          </div>
        </div>

        {isChartable && (
          <PriceHistoryChart
            timeframe={timeframe}
            setTimeframe={setTimeframe}
            selectedTf={selectedTf}
            isHistoryLoading={isHistoryLoading}
            normalizedHistory={normalizedHistory}
            dataLabel="Fiyat"
            colorVar="--color-primary"
            fallbackColor="#3B82F6"
            fallbackNode={
              <div className="flex h-36 flex-col items-center justify-center rounded-xl border border-border-subtle bg-surface-subtle px-4 py-3 text-center">
                <p className="mb-1 text-xs font-medium text-text-main">
                  {price > 0 ? `Halka Arz Fiyatı: ${priceFormatted}` : 'Fiyat Bilgisi Hazırlanıyor'}
                </p>
                <p className="max-w-xs text-2xs leading-relaxed text-text-muted">
                  {status === 'ACTIVE'
                    ? 'Talep toplama sürecindedir. BİST borsa kotede işlem görmeye başladığında trend grafiği aktifleşecektir.'
                    : 'Borsa İstanbul canlı işlem verileri akmaya başladığında 30 günlük trend eğrisi otomatik güncellenecektir.'}
                </p>
              </div>
            }
          />
        )}

        {status === 'ACTIVE' && (
          <Button
            variant="primary"
            className="w-full"
            onClick={() => {
              onClose();
              if (onTrade) onTrade(assetCode, 'BUY', ipoData.price);
            }}
          >
            Halka Arza Katıl
          </Button>
        )}

        {(status === 'LISTED' || status === 'COMPLETED' || status === 'BORSADA İŞLEM GÖREN') && (
          <Button
            variant="primary"
            className="flex w-full items-center justify-center gap-2 py-2.5 font-bold tracking-wide"
            onClick={() => {
              onClose();
              if (onTrade) onTrade(assetCode, 'BUY', price);
            }}
          >
            Hızlı Alım / Satım Yap
          </Button>
        )}

        {status === 'UPCOMING' && (
          <div className="py-2 text-center">
            <p className="text-xs text-text-muted">
              Talep toplama başladığında bilgilendirileceksiniz.
            </p>
          </div>
        )}
      </div>
    </Modal>
  );
}
