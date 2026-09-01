import React from 'react';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
import { useMarketHistorical } from '../../hooks/useDashboardData';
import { STATUS_CONFIG, DEFAULT_CONFIG } from '../../constants/ipoStatus';
import { useTimeframe, usePriceHistoryStats } from '../../hooks/usePriceHistoryStats';
import { PriceHistoryChart } from '../dashboard/PriceHistoryChart';

interface InfoCellProps {
  label: string;
  value?: string | number | null;
  valueColor?: string;
  mono?: boolean;
}

function InfoCell({ label, value, valueColor, mono }: InfoCellProps) {
  return (
    <div>
      <div className="text-text-muted mb-1 text-[10px] font-medium tracking-wider uppercase">
        {label}
      </div>
      <div
        className={`text-sm font-semibold ${mono ? 'font-mono tracking-tight' : ''}`}
        style={valueColor ? { color: valueColor } : undefined}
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

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Halka Arz Detayı" maxWidth="max-w-xl">
      <div className="space-y-3">
        <div
          className="relative overflow-hidden rounded-xl border p-4 transition-all duration-300"
          style={{
            background: cfg.accentGradient,
            borderColor: cfg.badgeBorder,
            boxShadow: cfg.glowShadow,
          }}
        >
          <div
            className="absolute top-0 left-0 h-[3px] w-full"
            style={{ background: `linear-gradient(90deg, ${cfg.badgeBorder}, transparent)` }}
          />

          <div className="flex items-center justify-between gap-3">
            <div className="flex min-w-0 items-center gap-3">
              <div
                className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg"
                style={{
                  backgroundColor: cfg.badgeBg,
                  color: cfg.color,
                  border: `1px solid ${cfg.badgeBorder}`,
                }}
              >
                {cfg.icon}
              </div>

              <div className="min-w-0">
                <h3 className="text-text-main text-base leading-tight font-bold tracking-tight">
                  {assetCode}
                </h3>
                <p className="text-text-muted mt-0.5 truncate text-xs" title={companyName}>
                  {companyName}
                </p>
              </div>
            </div>

            <span
              className="shrink-0 rounded-md px-2 py-0.5 text-[10px] font-bold tracking-wide uppercase"
              style={{
                backgroundColor: cfg.badgeBg,
                color: cfg.color,
                border: `1px solid ${cfg.badgeBorder}`,
              }}
            >
              {cfg.label}
            </span>
          </div>
        </div>

        <div className="rounded-xl border border-[rgba(255,255,255,0.05)] bg-[rgba(255,255,255,0.03)] p-3">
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
              valueColor="var(--color-text-secondary)"
              mono
            />
            {bistPrice > 0 && rawPrice > 0 && (
              <>
                <InfoCell
                  label="Güncel Piyasa Fiyatı"
                  value={bistPrice.toLocaleString('tr-TR', { style: 'currency', currency: 'TRY' })}
                  valueColor="var(--color-accent-blue)"
                  mono
                />
                <InfoCell
                  label="Arzdan Getiri"
                  value={`${((bistPrice - rawPrice) / rawPrice) * 100 >= 0 ? '+' : ''}${(((bistPrice - rawPrice) / rawPrice) * 100).toFixed(2)}%`}
                  valueColor={
                    (bistPrice - rawPrice) / rawPrice >= 0
                      ? 'var(--color-success)'
                      : 'var(--color-danger)'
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
            colorVar={cfg.chartVar || '--color-primary'}
            fallbackColor="#3B82F6"
            fallbackNode={
              <div className="flex h-36 flex-col items-center justify-center rounded-lg border border-[rgba(255,255,255,0.03)] bg-[rgba(255,255,255,0.015)] px-4 py-3 text-center">
                <div
                  className="mb-2 flex h-8 w-8 items-center justify-center rounded-full"
                  style={{ backgroundColor: cfg.badgeBg, color: cfg.color }}
                >
                  <svg
                    xmlns="http://www.w3.org/2000/svg"
                    width="16"
                    height="16"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  >
                    <line x1="18" y1="20" x2="18" y2="10" />
                    <line x1="12" y1="20" x2="12" y2="4" />
                    <line x1="6" y1="20" x2="6" y2="14" />
                  </svg>
                </div>
                <p className="text-text-main mb-1 text-xs font-medium">
                  {price > 0 ? `Halka Arz Fiyatı: ${priceFormatted}` : 'Fiyat Bilgisi Hazırlanıyor'}
                </p>
                <p className="text-text-muted max-w-xs text-[11px] leading-relaxed">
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
            <p className="text-text-muted text-xs">
              Talep toplama başladığında bilgilendirileceksiniz.
            </p>
          </div>
        )}
      </div>
    </Modal>
  );
}
