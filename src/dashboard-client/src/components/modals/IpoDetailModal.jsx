import React from 'react';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
import { useMarketHistorical } from '../../hooks/useDashboardData';
import { Line } from 'react-chartjs-2';
import { STATUS_CONFIG, DEFAULT_CONFIG } from '../../constants/ipoStatus';
import { getThemeColor } from '../../lib/utils';

function InfoCell({ label, value, valueColor, mono }) {
  return (
    <div>
      <div className="text-[10px] uppercase tracking-wider text-[var(--color-text-muted)] mb-1 font-medium">{label}</div>
      <div
        className={`text-sm font-semibold ${mono ? 'font-mono tracking-tight' : ''}`}
        style={valueColor ? { color: valueColor } : undefined}
      >
        {value || '—'}
      </div>
    </div>
  );
}

export function IpoDetailModal({ isOpen, onClose, ipoData, onTrade }) {
  const status = (ipoData?.status || '').toUpperCase();
  const cfg = STATUS_CONFIG[status] || DEFAULT_CONFIG;

  const assetCode = ipoData?.asset_code || ipoData?.code || '';
  const companyName = ipoData?.company || ipoData?.company_name || ipoData?.name || '';
  const bookDates = ipoData?.book_building_dates || '';

  // Use today's date minus 1 month for historical data by default
  const oneMonthAgo = new Date();
  oneMonthAgo.setMonth(oneMonthAgo.getMonth() - 1);
  const dateVal = oneMonthAgo.toISOString().split('T')[0];

  const isChartable = status === 'LISTED' || status === 'COMPLETED';
  const { data: historyData, isLoading: isHistoryLoading } = useMarketHistorical(
    isOpen && isChartable ? assetCode : null,
    dateVal
  );

  if (!ipoData) return null;

  // Price resolution: raw IPO price → enriched bist_price → latest chart history point
  const rawPrice = parseFloat(ipoData.price || 0);
  const bistPrice = parseFloat(ipoData.bist_price || 0);
  const lastHistPrice = historyData?.data?.length
    ? parseFloat(historyData.data[historyData.data.length - 1].price || 0)
    : 0;
  const price = rawPrice > 0 ? rawPrice : (bistPrice > 0 ? bistPrice : lastHistPrice);

  const isIpoPrice = rawPrice > 0;
  const priceFormatted = price > 0
    ? price.toLocaleString('tr-TR', { style: 'currency', currency: 'TRY', minimumFractionDigits: 2 })
    : '—';
  const priceLabel = isIpoPrice ? 'Halka Arz Fiyatı' : 'Güncel Piyasa Fiyatı';

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Halka Arz Detayı">
      <div className="space-y-4">
        {/* Hero Section */}
        <div
          className="relative overflow-hidden rounded-xl p-5 border transition-all duration-300"
          style={{
            background: cfg.accentGradient,
            borderColor: cfg.badgeBorder,
            boxShadow: cfg.glowShadow,
          }}
        >
          {/* Decorative accent bar */}
          <div
            className="absolute top-0 left-0 w-full h-[3px]"
            style={{ background: `linear-gradient(90deg, ${cfg.badgeBorder}, transparent)` }}
          />

          <div className="flex justify-between items-start gap-3">
            <div className="flex items-center gap-3 min-w-0">
              {/* Status icon */}
              <div
                className="shrink-0 flex items-center justify-center w-10 h-10 rounded-lg"
                style={{
                  backgroundColor: cfg.badgeBg,
                  color: cfg.color,
                  border: `1px solid ${cfg.badgeBorder}`,
                }}
              >
                {cfg.icon}
              </div>

              <div className="min-w-0">
                <h3 className="font-bold text-lg text-[var(--color-text-main)] tracking-tight leading-tight">
                  {assetCode}
                </h3>
                <p className="text-sm text-[var(--color-text-muted)] truncate leading-snug mt-0.5" title={companyName}>
                  {companyName}
                </p>
              </div>
            </div>

            {/* Status badge */}
            <span
              className="shrink-0 px-2.5 py-1 rounded-md text-[11px] font-bold uppercase tracking-wide"
              style={{
                backgroundColor: cfg.badgeBg,
                color: cfg.color,
                border: `1px solid ${cfg.badgeBorder}`,
              }}
            >
              {cfg.label}
            </span>
          </div>

          {/* Price hero */}
          {price > 0 && (
            <div className="mt-4 pt-4 border-t" style={{ borderColor: cfg.badgeBorder }}>
              <div className="text-[10px] uppercase tracking-wider text-[var(--color-text-muted)] mb-1 font-medium">
                {priceLabel}
              </div>
              <div
                className="text-2xl font-bold font-mono tracking-tight"
                style={{ color: isIpoPrice ? cfg.color : 'var(--color-text-secondary)' }}
              >
                {priceFormatted}
              </div>
            </div>
          )}
        </div>

        {/* Info Grid */}
        <div className="bg-[rgba(255,255,255,0.03)] border border-[rgba(255,255,255,0.05)] rounded-xl p-4">
          <div className="grid grid-cols-2 gap-4">
            <InfoCell label="BİST Kodu" value={assetCode} mono />
            <InfoCell label="Durum" value={cfg.label} valueColor={cfg.color} />
            <InfoCell label="Talep Toplama" value={bookDates} />
            <InfoCell
              label="Fiyat"
              value={priceFormatted}
              valueColor={price > 0 ? 'var(--color-accent-blue)' : undefined}
              mono
            />
          </div>
        </div>

        {/* 30-Day Trend Chart Section (Shown for LISTED and COMPLETED IPOs) */}
        {isChartable && (
          <div className="bg-[rgba(255,255,255,0.03)] border border-[rgba(255,255,255,0.05)] rounded-xl p-4 min-h-[200px]">
            <h4 className="text-sm font-semibold text-[var(--color-text-secondary)] mb-2">
              30 Günlük Fiyat Trendi
            </h4>
            {isHistoryLoading ? (
              <div className="flex justify-center items-center h-36">
                <div className="w-6 h-6 border-2 border-[var(--color-primary)] border-t-transparent rounded-full animate-spin"></div>
              </div>
            ) : (() => {
              const rawPoints = historyData?.data || [];
              const priceValues = rawPoints.map(d => parseFloat(d.price)).filter(p => p > 0);
              const minP = priceValues.length ? Math.min(...priceValues) : 0;
              const maxP = priceValues.length ? Math.max(...priceValues) : 0;
              const hasVariance = maxP > minP;

              if (hasVariance && rawPoints.length > 1) {
                return (
                  <div className="h-52">
                    <Line
                      data={{
                        labels: rawPoints.map(d => {
                          const dt = new Date(d.date);
                          return dt.toLocaleDateString('tr-TR', { day: 'numeric', month: 'short' });
                        }),
                        datasets: [
                          {
                            label: 'Fiyat',
                            data: rawPoints.map(d => parseFloat(d.price)),
                            borderColor: getThemeColor(cfg.chartVar, '#3B82F6'),
                            backgroundColor: cfg.chartBgVar || 'rgba(59, 130, 246, 0.1)',
                            fill: true,
                            tension: 0.4,
                            borderWidth: 2,
                            pointRadius: 0,
                            pointHoverRadius: 4,
                          },
                        ],
                      }}
                      options={{
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                          legend: { display: false },
                          tooltip: {
                            mode: 'index',
                            intersect: false,
                            callbacks: {
                              title: (tooltipItems) => {
                                if (!tooltipItems.length) return '';
                                const rawDate = rawPoints[tooltipItems[0].dataIndex]?.date;
                                if (!rawDate) return '';
                                return new Date(rawDate).toLocaleDateString('tr-TR', {
                                  day: 'numeric',
                                  month: 'long',
                                  year: 'numeric'
                                });
                              },
                              label: (context) => `Fiyat: ₺${parseFloat(context.raw).toFixed(2)}`
                            }
                          }
                        },
                        interaction: { mode: 'nearest', axis: 'x', intersect: false },
                        scales: {
                          y: {
                            ticks: {
                              color: getThemeColor('--color-text-muted', '#8896AB'),
                              font: { size: 10 },
                              callback: (val) => `₺${val}`
                            },
                            grid: { color: getThemeColor('--color-chart-grid', 'rgba(255,255,255,0.05)') }
                          },
                          x: {
                            ticks: {
                              display: true,
                              color: getThemeColor('--color-text-muted', '#8896AB'),
                              font: { size: 10 },
                              maxTicksLimit: 6,
                              maxRotation: 0,
                              autoSkip: true,
                            },
                            grid: { color: getThemeColor('--color-chart-grid', 'rgba(255,255,255,0.03)') }
                          },
                        },
                      }}
                    />
                  </div>
                );
              }

              return (
                <div className="flex flex-col items-center justify-center h-36 text-center px-4 py-3 bg-[rgba(255,255,255,0.015)] rounded-lg border border-[rgba(255,255,255,0.03)]">
                  <div className="w-8 h-8 rounded-full flex items-center justify-center mb-2" style={{ backgroundColor: cfg.badgeBg, color: cfg.color }}>
                    <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                      <line x1="18" y1="20" x2="18" y2="10" /><line x1="12" y1="20" x2="12" y2="4" /><line x1="6" y1="20" x2="6" y2="14" />
                    </svg>
                  </div>
                  <p className="text-xs font-medium text-[var(--color-text-main)] mb-1">
                    {price > 0 ? `Halka Arz Fiyatı: ${priceFormatted}` : 'Fiyat Bilgisi Hazırlanıyor'}
                  </p>
                  <p className="text-[11px] text-[var(--color-text-muted)] max-w-xs leading-relaxed">
                    {status === 'ACTIVE'
                      ? 'Talep toplama sürecindedir. BİST borsa kotede işlem görmeye başladığında trend grafiği aktifleşecektir.'
                      : 'Borsa İstanbul canlı işlem verileri akmaya başladığında 30 günlük trend eğrisi otomatik güncellenecektir.'}
                  </p>
                </div>
              );
            })()}
          </div>
        )}


        {/* CTA */}
        {status === 'ACTIVE' && (
          <Button
            variant="primary"
            className="w-full"
            onClick={() => {
              onClose();
              onTrade(assetCode, 'BUY', ipoData.price);
            }}
          >
            Halka Arza Katıl
          </Button>
        )}

        {status === 'UPCOMING' && (
          <div className="text-center py-2">
            <p className="text-xs text-[var(--color-text-muted)]">
              Talep toplama başladığında bilgilendirileceksiniz.
            </p>
          </div>
        )}
      </div>
    </Modal>
  );
}

