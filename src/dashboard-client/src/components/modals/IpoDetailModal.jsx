import React, { useState, useMemo } from 'react';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
import { useMarketHistorical } from '../../hooks/useDashboardData';
import { Line } from 'react-chartjs-2';
import { STATUS_CONFIG, DEFAULT_CONFIG } from '../../constants/ipoStatus';
import { getThemeColor, formatChartLabel, formatChartTooltipTitle } from '../../lib/utils';

import { useTimeframe, usePriceHistoryStats } from '../../hooks/usePriceHistoryStats';
import { PriceHistoryChart } from '../dashboard/PriceHistoryChart';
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
  const { timeframe, setTimeframe, selectedTf, startDate } = useTimeframe('1M');

  const status = (ipoData?.status || '').toUpperCase();
  const cfg = STATUS_CONFIG[status] || DEFAULT_CONFIG;

  const assetCode = ipoData?.asset_code || ipoData?.code || '';
  const companyName = ipoData?.company || ipoData?.company_name || ipoData?.name || '';
  const bookDates = ipoData?.book_building_dates || '';


  const isChartable = status === 'LISTED' || status === 'COMPLETED' || status === 'BORSADA İŞLEM GÖREN';
  const { data: historyData, isLoading: isHistoryLoading } = useMarketHistorical(
    isOpen && isChartable ? assetCode : null,
    startDate
  );

  // Price resolution: raw IPO price → enriched bist_price → latest chart history point
  const rawPrice = parseFloat(ipoData?.price || 0);
  const bistPrice = parseFloat(ipoData?.bist_price || 0);
  const lastHistPrice = historyData?.data?.length
    ? parseFloat(historyData.data[historyData.data.length - 1].price || 0)
    : 0;
  const price = rawPrice > 0 ? rawPrice : (bistPrice > 0 ? bistPrice : lastHistPrice);

  const priceFormatted = price > 0
    ? price.toLocaleString('tr-TR', { style: 'currency', currency: 'TRY', minimumFractionDigits: 2 })
    : '—';
    
  const { normalizedHistory } = usePriceHistoryStats(historyData, price, startDate);

  if (!ipoData) return null;

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Halka Arz Detayı" maxWidth="max-w-xl">
      <div className="space-y-3">
        {/* Hero Section */}
        <div
          className="relative overflow-hidden rounded-xl p-4 border transition-all duration-300"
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

          <div className="flex justify-between items-center gap-3">
            <div className="flex items-center gap-3 min-w-0">
              {/* Status icon */}
              <div
                className="shrink-0 flex items-center justify-center w-9 h-9 rounded-lg"
                style={{
                  backgroundColor: cfg.badgeBg,
                  color: cfg.color,
                  border: `1px solid ${cfg.badgeBorder}`,
                }}
              >
                {cfg.icon}
              </div>

              <div className="min-w-0">
                <h3 className="font-bold text-base text-[var(--color-text-main)] tracking-tight leading-tight">
                  {assetCode}
                </h3>
                <p className="text-xs text-[var(--color-text-muted)] truncate mt-0.5" title={companyName}>
                  {companyName}
                </p>
              </div>
            </div>

            {/* Status badge */}
            <span
              className="shrink-0 px-2 py-0.5 rounded-md text-[10px] font-bold uppercase tracking-wide"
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

        {/* Compact Info Grid */}
        <div className="bg-[rgba(255,255,255,0.03)] border border-[rgba(255,255,255,0.05)] rounded-xl p-3">
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
            <InfoCell label="BİST Kodu" value={assetCode} mono />
            <InfoCell label="Talep Toplama" value={bookDates || 'Tamamlandı'} />
            <InfoCell
              label={rawPrice > 0 ? "Halka Arz Fiyatı" : "Fiyat"}
              value={rawPrice > 0 ? rawPrice.toLocaleString('tr-TR', { style: 'currency', currency: 'TRY' }) : priceFormatted}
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
                  value={`${((bistPrice - rawPrice) / rawPrice * 100) >= 0 ? '+' : ''}${((bistPrice - rawPrice) / rawPrice * 100).toFixed(2)}%`}
                  valueColor={((bistPrice - rawPrice) / rawPrice) >= 0 ? 'var(--color-success)' : 'var(--color-danger)'}
                  mono
                />
              </>
            )}
          </div>
        </div>

        {/* Trend Chart Section with Timeframe Selector */}
        {isChartable && (
          <PriceHistoryChart 
             timeframe={timeframe} 
             setTimeframe={setTimeframe} 
             selectedTf={selectedTf} 
             isHistoryLoading={isHistoryLoading} 
             normalizedHistory={normalizedHistory}
             dataLabel="Fiyat"
             colorVar={cfg.chartVar || "--color-primary"}
             fallbackColor="#3B82F6"
             fallbackNode={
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
             }
          />
        )}

        {/* CTA */}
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
            className="w-full py-2.5 font-bold tracking-wide flex items-center justify-center gap-2"
            onClick={() => {
              onClose();
              if (onTrade) onTrade(assetCode, 'BUY', price);
            }}
          >
            Hızlı Alım / Satım Yap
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
