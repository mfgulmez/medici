import React from 'react';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
import { useMarketHistorical } from '../../hooks/useDashboardData';
import { Line } from 'react-chartjs-2';

// rgba values aligned to index.css:
// --color-success:  #10B981 → rgb(16,185,129)
// --color-primary:  #3B82F6 → rgb(59,130,246)
// --color-warning:  #F59E0B → rgb(245,158,11)
// --color-danger:   #EF4444 → rgb(239,68,68)
// --color-text-muted: #8896AB
const STATUS_CONFIG = {
  ACTIVE: {
    label: 'Aktif',
    color: 'var(--color-success)',
    chartColor: '#10B981',
    chartBg: 'rgba(16, 185, 129, 0.1)',
    badgeBg: 'rgba(16,185,129,0.15)',
    badgeBorder: 'rgba(16,185,129,0.3)',
    accentGradient: 'linear-gradient(135deg, rgba(16,185,129,0.12) 0%, rgba(16,185,129,0.03) 100%)',
    glowShadow: '0 0 24px rgba(16,185,129,0.08)',
    icon: (
      <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <polyline points="22 7 13.5 15.5 8.5 10.5 2 17" /><polyline points="16 7 22 7 22 13" />
      </svg>
    ),
  },
  UPCOMING: {
    label: 'Yaklaşan',
    color: 'var(--color-primary)',
    chartColor: '#3B82F6',
    chartBg: 'rgba(59, 130, 246, 0.1)',
    badgeBg: 'rgba(59,130,246,0.15)',
    badgeBorder: 'rgba(59,130,246,0.3)',
    accentGradient: 'linear-gradient(135deg, rgba(59,130,246,0.12) 0%, rgba(59,130,246,0.03) 100%)',
    glowShadow: '0 0 24px rgba(59,130,246,0.08)',
    icon: (
      <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <circle cx="12" cy="12" r="10" /><polyline points="12 6 12 12 16 14" />
      </svg>
    ),
  },
  DRAFT: {
    label: 'Taslak',
    color: 'var(--color-warning)',
    chartColor: '#F59E0B',
    chartBg: 'rgba(245, 158, 11, 0.1)',
    badgeBg: 'rgba(245,158,11,0.15)',
    badgeBorder: 'rgba(245,158,11,0.3)',
    accentGradient: 'linear-gradient(135deg, rgba(245,158,11,0.10) 0%, rgba(245,158,11,0.02) 100%)',
    glowShadow: '0 0 24px rgba(245,158,11,0.06)',
    icon: (
      <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" /><polyline points="14 2 14 8 20 8" />
      </svg>
    ),
  },
  CANCELLED: {
    label: 'İptal',
    color: 'var(--color-danger)',
    chartColor: '#EF4444',
    chartBg: 'rgba(239, 68, 68, 0.1)',
    badgeBg: 'rgba(239,68,68,0.15)',
    badgeBorder: 'rgba(239,68,68,0.3)',
    accentGradient: 'linear-gradient(135deg, rgba(239,68,68,0.10) 0%, rgba(239,68,68,0.02) 100%)',
    glowShadow: '0 0 24px rgba(239,68,68,0.06)',
    icon: (
      <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <circle cx="12" cy="12" r="10" /><line x1="15" y1="9" x2="9" y2="15" /><line x1="9" y1="9" x2="15" y2="15" />
      </svg>
    ),
  },
  COMPLETED: {
    label: 'Tamamlandı',
    color: 'var(--color-text-muted)',
    chartColor: '#8896AB',
    chartBg: 'rgba(136, 150, 171, 0.1)',
    badgeBg: 'rgba(255,255,255,0.06)',
    badgeBorder: 'rgba(255,255,255,0.1)',
    accentGradient: 'linear-gradient(135deg, rgba(255,255,255,0.04) 0%, rgba(255,255,255,0.01) 100%)',
    glowShadow: 'none',
    icon: (
      <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" /><polyline points="22 4 12 14.01 9 11.01" />
      </svg>
    ),
  },
};

const DEFAULT_CONFIG = STATUS_CONFIG.COMPLETED;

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

  const isChartable = status === 'ACTIVE' || status === 'COMPLETED';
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

        {/* 30-Day Trend Chart Section (Shown for ACTIVE and COMPLETED IPOs) */}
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
                            borderColor: cfg.chartColor || '#3B82F6',
                            backgroundColor: cfg.chartBg || 'rgba(59, 130, 246, 0.1)',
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
                              color: '#8896AB',
                              font: { size: 10 },
                              callback: (val) => `₺${val}`
                            },
                            grid: { color: 'rgba(255,255,255,0.05)' }
                          },
                          x: {
                            ticks: {
                              display: true,
                              color: '#8896AB',
                              font: { size: 10 },
                              maxTicksLimit: 6,
                              maxRotation: 0,
                              autoSkip: true,
                            },
                            grid: { color: 'rgba(255,255,255,0.03)' }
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

