import React, { useState } from 'react';
import { ChevronDown, ChevronUp, ExternalLink, Sparkles } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { Card } from '../ui/Card';
import { Button } from '../ui/Button';
import { useModalStore } from '../../stores/useModalStore';
import { Skeleton } from '../ui/Skeleton';
import { StateView } from '../ui/StateView';
import { formatCurrencyTRY, formatAssetPrice, formatNumericSafe } from '../../lib/formatters';
import type { Holding, PortfolioData } from '../../types/portfolio';

export interface HoldingsTableProps {
  portfolio?: PortfolioData | null;
  isPortfolioLoading?: boolean;
  isError?: boolean;
  error?: Error | string | null;
  onRetry?: () => void;
  onAssetClick?: (assetCode: string, isBistOrIpo: boolean, assetType: string) => void;
}

export function HoldingsTable({
  portfolio,
  isPortfolioLoading = false,
  isError = false,
  error = null,
  onRetry,
  onAssetClick,
}: HoldingsTableProps) {
  const { t } = useTranslation(['portfolio', 'common']);
  const openModal = useModalStore((state) => state.openModal);
  const [showAll, setShowAll] = useState(false);
  const [expandedCardIndex, setExpandedCardIndex] = useState<number | null>(null);

  const allHoldings = portfolio?.holdings?.filter((h: Holding) => h.asset_code !== 'TAKAS') || [];
  const displayHoldings = showAll ? allHoldings : allHoldings.slice(0, 5);

  return (
    <Card
      title={t('portfolio:holdings.currentHoldings', 'Current Holdings')}
      className="min-h-[300px] md:col-span-3"
    >
      <StateView
        isLoading={isPortfolioLoading}
        loadingSkeleton={
          <div className="space-y-4" aria-busy="true">
            <Skeleton variant="line" height="48px" />
            <Skeleton variant="line" height="48px" />
            <Skeleton variant="line" height="48px" />
          </div>
        }
        isError={isError}
        error={error}
        onRetry={onRetry}
        isEmpty={!isPortfolioLoading && !isError && allHoldings.length === 0}
        emptyTitle={t('portfolio:holdings.emptyTitle', 'Portföyde Varlık Yok')}
        emptyMessage={t(
          'portfolio:holdings.emptyMessage',
          'Portföyünüzde henüz açık bir pozisyon bulunmamaktadır.'
        )}
      >
        {/* 1. Mobile View: Progressive Disclosure Cards (sm:hidden) */}
        <div className="space-y-3 sm:hidden" role="list">
          {displayHoldings.map((h: Holding, i: number) => {
            const isBistOrIpo = h.asset_type === 'IPO' || h.asset_code.length > 3;
            const pnlNum = parseFloat(String(h.pnl || '0'));
            const pnlPctNum = parseFloat(String(h.pnl_pct || '0'));
            const isExpanded = expandedCardIndex === i;

            return (
              <div
                key={`card-${h.asset_code}-${i}`}
                role="listitem"
                className="border-border-card bg-surface-subtle rounded-xl border p-3.5 shadow-sm transition-all"
              >
                {/* Primary Row: Symbol + Type Badge vs Total Value */}
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className="text-text-main text-sm font-bold">{h.asset_code}</span>
                    <span className="border-border-subtle bg-surface-elevated text-2xs text-text-secondary rounded border px-1.5 py-0.5 font-semibold uppercase">
                      {h.asset_type}
                    </span>
                    {h.buy_valor_days !== undefined &&
                      h.sell_valor_days !== undefined &&
                      h.asset_type !== 'GOLD' &&
                      h.asset_type !== 'CURRENCY' &&
                      !isBistOrIpo && (
                        <span className="border-primary/30 bg-primary-muted text-2xs text-primary rounded border px-1.5 py-0.5 font-bold">
                          T+{h.buy_valor_days}/T+{h.sell_valor_days}
                        </span>
                      )}
                  </div>
                  <div className="text-text-main font-mono text-sm font-bold">
                    {formatCurrencyTRY(h.current_value)}
                  </div>
                </div>

                {/* Secondary Row: Qty x Price vs PnL */}
                <div className="mt-2 flex items-center justify-between text-xs">
                  <div className="text-text-secondary font-mono">
                    {formatNumericSafe(h.quantity)} ×{' '}
                    {formatAssetPrice(h.current_price, { assetType: h.asset_type })}
                  </div>
                  <div
                    className={`font-mono font-semibold ${
                      pnlNum > 0 ? 'text-success' : pnlNum < 0 ? 'text-danger' : 'text-text-muted'
                    }`}
                  >
                    {pnlNum > 0 ? '+' : ''}
                    {formatCurrencyTRY(pnlNum)} ({pnlPctNum > 0 ? '+' : ''}
                    {pnlPctNum.toFixed(2)}%)
                  </div>
                </div>

                {/* Progressive Disclosure Toggle */}
                <div className="border-border-subtle/60 mt-2.5 border-t pt-2">
                  <button
                    type="button"
                    onClick={() => setExpandedCardIndex(isExpanded ? null : i)}
                    className="text-2xs text-text-muted hover:text-text-secondary flex w-full cursor-pointer items-center justify-between py-1 font-medium"
                    aria-expanded={isExpanded}
                  >
                    <span>
                      {isExpanded
                        ? t('portfolio:holdings.hideDetails', 'Detayları Gizle')
                        : t('portfolio:holdings.costAndActions', 'Maliyet ve Aksiyonlar')}
                    </span>
                    {isExpanded ? (
                      <ChevronUp className="h-3.5 w-3.5" />
                    ) : (
                      <ChevronDown className="h-3.5 w-3.5" />
                    )}
                  </button>

                  {isExpanded && (
                    <div className="border-border-card bg-surface-card mt-2 space-y-2.5 rounded-lg border p-2.5 text-xs">
                      <div className="flex justify-between">
                        <span className="text-text-muted">
                          {t('portfolio:holdings.unitCost', 'Birim Maliyet:')}
                        </span>
                        <span className="text-text-main font-mono">
                          {formatAssetPrice(h.cost_basis, { assetType: h.asset_type })}
                        </span>
                      </div>
                      <div className="flex gap-2">
                        <button
                          type="button"
                          onClick={() => onAssetClick?.(h.asset_code, isBistOrIpo, h.asset_type)}
                          className="border-primary/40 bg-primary-muted text-primary hover:bg-primary-subtle flex min-h-[44px] flex-1 cursor-pointer items-center justify-center gap-1.5 rounded-lg border py-2 text-xs font-semibold transition-all"
                        >
                          <span>
                            {t('portfolio:holdings.inspectChart', 'Grafik ve Derinlik İncele')}
                          </span>
                          <ExternalLink className="h-3.5 w-3.5" />
                        </button>
                        <Button
                          variant="ghost"
                          size="sm"
                          className="text-primary hover:bg-primary/10 border-border-card min-h-[44px] gap-1.5 border px-3 text-xs"
                          aria-label={t('common:aria.explainWidget', {
                            name: h.asset_code,
                            defaultValue: `${h.asset_code} AI Analizi`,
                          })}
                          onClick={(e) => {
                            e.stopPropagation();
                            openModal('agent', {
                              contextTicker: h.asset_code,
                              initialPrompt: `${h.asset_code} pozisyonumu, güncel maliyetimi ve kâr/zarar durumumu analiz et.`,
                            });
                          }}
                        >
                          <Sparkles className="h-3.5 w-3.5" />
                          <span>AI Analizi</span>
                        </Button>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>

        {/* 2. Desktop View: Full Data Table (hidden sm:block) */}
        <div className="border-border-subtle hidden overflow-x-auto rounded-lg border sm:block">
          <table className="w-full border-collapse text-left" role="table">
            <thead>
              <tr className="border-border-card bg-surface-subtle border-b">
                <th
                  scope="col"
                  className="text-2xs text-text-secondary px-4 py-3 font-semibold tracking-widest uppercase"
                >
                  {t('portfolio:holdings.headers.asset', 'Varlık')}
                </th>
                <th
                  scope="col"
                  className="text-2xs text-text-secondary px-4 py-3 font-semibold tracking-widest uppercase"
                >
                  {t('portfolio:holdings.headers.type', 'Tür')}
                </th>
                <th
                  scope="col"
                  className="text-2xs text-text-secondary px-4 py-3 text-right font-semibold tracking-widest uppercase"
                >
                  {t('portfolio:holdings.headers.quantity', 'Adet')}
                </th>
                <th
                  scope="col"
                  className="text-2xs text-text-secondary px-4 py-3 text-right font-semibold tracking-widest uppercase"
                >
                  {t('portfolio:holdings.headers.cost', 'Maliyet')}
                </th>
                <th
                  scope="col"
                  className="text-2xs text-text-secondary px-4 py-3 text-right font-semibold tracking-widest uppercase"
                >
                  {t('portfolio:holdings.headers.currentPrice', 'Güncel Fiyat')}
                </th>
                <th
                  scope="col"
                  className="text-2xs text-text-secondary px-4 py-3 text-right font-semibold tracking-widest uppercase"
                >
                  {t('portfolio:holdings.headers.totalValue', 'Toplam Değer')}
                </th>
                <th
                  scope="col"
                  className="text-2xs text-text-secondary px-4 py-3 text-right font-semibold tracking-widest uppercase"
                >
                  {t('portfolio:holdings.headers.pnl', 'Kâr/Zarar')}
                </th>
                <th
                  scope="col"
                  className="text-2xs text-text-secondary px-4 py-3 text-right font-semibold tracking-widest uppercase"
                >
                  {t('portfolio:holdings.actions', 'İşlemler')}
                </th>
              </tr>
            </thead>
            <tbody className="divide-border-subtle divide-y">
              {displayHoldings.map((h: Holding, i: number) => {
                const isBistOrIpo = h.asset_type === 'IPO' || h.asset_code.length > 3;
                const pnlNum = parseFloat(String(h.pnl || '0'));
                const pnlPctNum = parseFloat(String(h.pnl_pct || '0'));

                return (
                  <tr
                    key={i}
                    role="row"
                    tabIndex={0}
                    className="border-border-subtle hover:bg-surface-subtle-hover focus-visible:bg-surface-subtle-hover cursor-pointer border-b transition-colors focus-visible:outline-none"
                    onClick={() => onAssetClick?.(h.asset_code, isBistOrIpo, h.asset_type)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' || e.key === ' ') {
                        e.preventDefault();
                        onAssetClick?.(h.asset_code, isBistOrIpo, h.asset_type);
                      }
                    }}
                  >
                    <td className="text-text-main px-4 py-3 font-bold">
                      {h.asset_code}
                      {h.buy_valor_days !== undefined &&
                        h.sell_valor_days !== undefined &&
                        h.asset_type !== 'GOLD' &&
                        h.asset_type !== 'CURRENCY' &&
                        !isBistOrIpo && (
                          <span className="border-primary/30 bg-primary-muted text-2xs text-primary ml-2 shrink-0 rounded border px-1.5 py-0.5 font-bold">
                            T+{h.buy_valor_days}/T+{h.sell_valor_days}
                          </span>
                        )}
                    </td>
                    <td className="text-2xs text-text-secondary px-4 py-3 font-medium tracking-wider uppercase">
                      {h.asset_type}
                    </td>
                    <td className="px-4 py-3 text-right font-mono text-sm">
                      {formatNumericSafe(h.quantity)}
                    </td>
                    <td className="text-text-secondary px-4 py-3 text-right font-mono text-sm">
                      {formatAssetPrice(h.cost_basis, { assetType: h.asset_type })}
                    </td>
                    <td className="px-4 py-3 text-right font-mono text-sm font-medium tracking-tight">
                      {formatAssetPrice(h.current_price, { assetType: h.asset_type })}
                    </td>
                    <td className="px-4 py-3 text-right font-mono text-sm font-bold tracking-tight">
                      {formatCurrencyTRY(h.current_value)}
                    </td>
                    <td
                      className={`px-4 py-3 text-right font-mono font-bold tracking-tight ${
                        pnlNum > 0 ? 'text-success' : pnlNum < 0 ? 'text-danger' : 'text-text-muted'
                      }`}
                    >
                      {pnlNum > 0 ? '+' : ''}
                      {formatCurrencyTRY(pnlNum)}
                      <div className="text-2xs mt-0.5 font-medium opacity-80">
                        ({pnlPctNum > 0 ? '+' : ''}
                        {pnlPctNum.toFixed(2)}%)
                      </div>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Button
                        variant="ghost"
                        size="sm"
                        className="text-primary hover:bg-primary/10 h-7 gap-1.5 px-2 text-xs"
                        aria-label={t('common:aria.explainWidget', {
                          name: h.asset_code,
                          defaultValue: `${h.asset_code} AI Analizi`,
                        })}
                        onClick={(e) => {
                          e.stopPropagation();
                          openModal('agent', {
                            contextTicker: h.asset_code,
                            initialPrompt: `${h.asset_code} pozisyonumu, güncel maliyetimi ve kâr/zarar durumumu analiz et.`,
                          });
                        }}
                      >
                        <Sparkles className="h-3.5 w-3.5" />
                        <span className="hidden lg:inline">
                          {t('common:actions.aiAnalyze', 'AI Analizi')}
                        </span>
                      </Button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        {allHoldings.length > 5 && (
          <div className="border-border-subtle flex justify-center border-t p-4">
            <Button variant="ghost" size="sm" onClick={() => setShowAll(!showAll)}>
              {showAll
                ? t('portfolio:holdings.showLess', 'Daralt')
                : t('portfolio:holdings.showAll', 'Tümünü Gör')}
            </Button>
          </div>
        )}
      </StateView>
    </Card>
  );
}
