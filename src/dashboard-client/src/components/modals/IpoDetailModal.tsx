import React from 'react';
import { useTranslation } from 'react-i18next';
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
      <div className="text-2xs text-text-muted mb-1 font-medium tracking-wider uppercase">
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
  const { t, i18n } = useTranslation(['modals', 'common']);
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

  const locale = i18n.language === 'en' ? 'en-US' : 'tr-TR';
  const priceFormatted =
    price > 0
      ? price.toLocaleString(locale, {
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
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={t('ipoDetail.title', 'Halka Arz Detayı')}
      maxWidth="max-w-xl"
    >
      <div className="space-y-3">
        <div className="border-border-card bg-surface-card relative overflow-hidden rounded-xl border p-4 transition-all duration-300">
          <div className="bg-primary absolute top-0 left-0 h-1 w-full" />

          <div className="flex items-center justify-between gap-3">
            <div className="flex min-w-0 items-center gap-3">
              <div className="border-primary/30 bg-primary-muted text-primary flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border">
                {cfg.icon}
              </div>

              <div className="min-w-0">
                <h3 className="font-heading text-text-main text-base leading-tight font-bold tracking-tight">
                  {assetCode}
                </h3>
                <p className="text-text-muted mt-0.5 truncate text-xs" title={companyName}>
                  {companyName}
                </p>
              </div>
            </div>

            <Badge variant={ipoVariant} size="sm">
              {cfg.label}
            </Badge>
          </div>
        </div>

        <div className="border-border-card bg-surface-card rounded-xl border p-3.5">
          <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-3">
            <InfoCell label={t('ipoDetail.bistCode', 'BİST Kodu')} value={assetCode} mono />
            <InfoCell
              label={t('ipoDetail.bookBuilding', 'Talep Toplama')}
              value={bookDates || t('ipoDetail.completed', 'Tamamlandı')}
            />
            <InfoCell
              label={
                rawPrice > 0
                  ? t('ipoDetail.ipoPrice', 'Halka Arz Fiyatı')
                  : t('ipoDetail.price', 'Fiyat')
              }
              value={
                rawPrice > 0
                  ? rawPrice.toLocaleString(locale, { style: 'currency', currency: 'TRY' })
                  : priceFormatted
              }
              valueColorClass="text-text-secondary"
              mono
            />
            {bistPrice > 0 && rawPrice > 0 && (
              <>
                <InfoCell
                  label={t('ipoDetail.marketPrice', 'Güncel Piyasa Fiyatı')}
                  value={bistPrice.toLocaleString(locale, { style: 'currency', currency: 'TRY' })}
                  valueColorClass="text-primary"
                  mono
                />
                <InfoCell
                  label={t('ipoDetail.returnFromIpo', 'Arzdan Getiri')}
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
            dataLabel={t('ipoDetail.price', 'Fiyat')}
            colorVar="--color-primary"
            fallbackColor="#3B82F6"
            fallbackNode={
              <div className="border-border-subtle bg-surface-subtle flex h-36 flex-col items-center justify-center rounded-xl border px-4 py-3 text-center">
                <p className="text-text-main mb-1 text-xs font-medium">
                  {price > 0
                    ? `${t('ipoDetail.ipoPrice', 'Halka Arz Fiyatı')}: ${priceFormatted}`
                    : t('ipoDetail.pricePreparing', 'Fiyat Bilgisi Hazırlanıyor')}
                </p>
                <p className="text-2xs text-text-muted max-w-xs leading-relaxed">
                  {status === 'ACTIVE'
                    ? t(
                        'ipoDetail.activeNotice',
                        'Talep toplama sürecindedir. BİST borsa kotede işlem görmeye başladığında trend grafiği aktifleşecektir.'
                      )
                    : t(
                        'ipoDetail.completedNotice',
                        'Borsa İstanbul canlı işlem verileri akmaya başladığında 30 günlük trend eğrisi otomatik güncellenecektir.'
                      )}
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
            {t('ipoDetail.joinIpo', 'Halka Arza Katıl')}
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
            {t('ipoDetail.quickTrade', 'Hızlı Alım / Satım Yap')}
          </Button>
        )}

        {status === 'UPCOMING' && (
          <div className="py-2 text-center">
            <p className="text-text-muted text-xs">
              {t('ipoDetail.upcomingNotice', 'Talep toplama başladığında bilgilendirileceksiniz.')}
            </p>
          </div>
        )}
      </div>
    </Modal>
  );
}
