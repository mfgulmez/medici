import React, { useMemo, useDeferredValue } from 'react';
import { Card } from '../ui/Card';
import { Search } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { Skeleton } from '../ui/Skeleton';
import { Tabs } from '../ui/Tabs';
import { Badge } from '../ui/Badge';
import { StateView } from '../ui/StateView';
import { STATUS_CONFIG, DEFAULT_CONFIG } from '../../constants/ipoStatus';
import { formatAssetPrice } from '../../lib/formatters';
import type { MarketData } from '../../types/market';

export interface MarketOverviewProps {
  market?: MarketData | null;
  kapDisclosures?: any[] | null;
  isMarketLoading?: boolean;
  isError?: boolean;
  error?: Error | string | null;
  onRetry?: () => void;
  activeMarketTab: string;
  setActiveMarketTab: (tab: string) => void;
  marketSearch: string;
  setMarketSearch: (search: string) => void;
  onItemClick?: (tab: string, item: any) => void;
}

export function MarketOverview({
  market,
  kapDisclosures,
  isMarketLoading = false,
  isError = false,
  error = null,
  onRetry,
  activeMarketTab,
  setActiveMarketTab,
  marketSearch,
  setMarketSearch,
  onItemClick,
}: MarketOverviewProps) {
  const { t } = useTranslation(['common', 'portfolio']);
  const deferredSearch = useDeferredValue(marketSearch);

  const filtered = useMemo(() => {
    let items: any[] = [];
    const search = (deferredSearch || '').toLowerCase();

    if (activeMarketTab === 'currencies') {
      const raw = market?.currencies;
      if (Array.isArray(raw)) {
        items = raw.map((item: any) => ({
          code: item.code || item.symbol || '',
          name: item.name || item.code || '',
          price: item.current_price ?? item.price ?? 0,
          isCurrency: true,
        }));
      } else if (raw && typeof raw === 'object') {
        items = Object.entries(raw).map(([c, r]: [string, any]) => ({
          code: c,
          name: typeof r === 'object' ? r.name || c : c,
          price: typeof r === 'object' ? (r.current_price ?? r.price ?? 0) : r,
          isCurrency: true,
        }));
      }
      if (market?.gold) {
        items.unshift({
          code: 'GOLD',
          name: t('common:market.goldName', 'Gram Altın'),
          price: market.gold,
          isCurrency: true,
        });
      }
    } else if (activeMarketTab === 'funds') {
      items = Object.entries(market?.funds || {}).map(([c, v]: [string, any]) => ({
        code: c,
        name: v.name,
        price: v.price,
      }));
    } else if (activeMarketTab === 'ipos') {
      items = (market?.ipos || []).map((ipo: any) => {
        const bistPrice = (market?.bist as any)?.[ipo.asset_code]?.price;
        return {
          code: ipo.asset_code,
          name: ipo.company_name || ipo.company,
          price: ipo.price || bistPrice,
          status: ipo.status,
          _raw: { ...ipo, bist_price: bistPrice },
        };
      });
    } else if (activeMarketTab === 'bist') {
      items = Object.entries(market?.bist || {}).map(([c, v]: [string, any]) => ({
        code: c,
        name: v.name,
        price: v.price,
      }));
    }

    return items.filter(
      (it) => it.code?.toLowerCase().includes(search) || it.name?.toLowerCase().includes(search)
    );
  }, [market, activeMarketTab, deferredSearch, t]);

  const tabs = [
    { id: 'currencies', label: t('common:market.tabs.currencies', 'Döviz / Emtia') },
    { id: 'funds', label: t('common:market.tabs.funds', 'TEFAS Fonları') },
    { id: 'ipos', label: t('common:market.tabs.ipos', 'Halka Arzlar') },
    { id: 'bist', label: t('common:market.tabs.bist', 'BİST Hisseleri') },
  ];

  return (
    <Card
      title={t('common:market.title', 'Piyasa Genel Bakış')}
      className="min-h-[300px] md:col-span-3"
    >
      <div className="border-border-subtle mb-4 flex flex-col items-start justify-between gap-4 border-b pb-3 sm:flex-row sm:items-end">
        <Tabs
          value={activeMarketTab}
          onValueChange={setActiveMarketTab}
          tabs={tabs}
          className="w-full sm:w-auto"
          ariaLabel={t('common:aria.marketOverviewTabs', 'Piyasa Genel Bakış Sekmeleri')}
        />

        <div className="relative w-full shrink-0 sm:w-48">
          <Search
            className="text-text-muted absolute top-2.5 left-2.5 h-3.5 w-3.5"
            aria-hidden="true"
          />
          <input
            type="text"
            placeholder={t('common:market.searchPlaceholder', 'Ara...')}
            aria-label={t('common:aria.searchMarket', 'Piyasa Verisi Ara')}
            className="border-border-card bg-surface-input text-text-main focus:border-border-focus focus-visible:ring-primary w-full rounded-md border py-1.5 pr-3 pl-8 text-xs transition-colors focus:outline-none focus-visible:ring-2"
            value={marketSearch}
            onChange={(e) => setMarketSearch(e.target.value)}
          />
        </div>
      </div>

      <StateView
        isLoading={isMarketLoading}
        loadingSkeleton={
          <div className="space-y-3" aria-busy="true">
            <Skeleton variant="line" height="32px" />
            <Skeleton variant="card" height="160px" />
          </div>
        }
        isError={isError}
        error={error}
        onRetry={onRetry}
        isEmpty={!isMarketLoading && !isError && filtered.length === 0}
        emptyTitle={t('common:market.emptyTitle', 'Varlık Bulunamadı')}
        emptyMessage={t(
          'common:market.emptyMessage',
          'Arama kriterlerinize uygun piyasa verisi bulunamadı.'
        )}
      >
        <div
          className="relative mt-2 flex max-h-[400px] flex-col overflow-y-auto overscroll-contain pr-2"
          role="region"
          aria-label={t('common:aria.marketList', 'Piyasa Veri Listesi')}
        >
          <div className="border-border-card bg-surface-elevated/90 text-2xs text-text-secondary sticky top-0 z-10 flex justify-between border-b px-3 py-2 font-semibold tracking-widest uppercase backdrop-blur-md">
            <div>{t('common:market.headers.symbol', 'Sembol')}</div>
            <div className="text-right">{t('common:market.headers.price', 'Fiyat')}</div>
          </div>

          {filtered.map((item, i) => {
            let badge = null;
            if (activeMarketTab === 'funds') {
              badge = (
                <Badge variant="primary" size="sm" className="ml-2">
                  T+{item.buyVal || 1}/T+{item.sellVal || 2}
                </Badge>
              );
            } else if (activeMarketTab === 'ipos' && item.status) {
              const statusStr = item.status.toUpperCase();
              const cfg = STATUS_CONFIG[statusStr] || DEFAULT_CONFIG;
              const ipoVariant =
                statusStr === 'LISTED'
                  ? 'neon'
                  : statusStr === 'UPCOMING'
                    ? 'info'
                    : statusStr === 'DRAFT'
                      ? 'warning'
                      : 'neutral';

              badge = (
                <Badge variant={ipoVariant} size="sm" className="ml-2">
                  {cfg.label}
                </Badge>
              );
            } else if (activeMarketTab === 'bist') {
              const hasKap = kapDisclosures?.some((d: any) => d.stock_code === item.code);
              if (hasKap) {
                badge = (
                  <Badge variant="success" size="sm" className="ml-2">
                    KAP
                  </Badge>
                );
              }
            }

            const numPrice =
              typeof item.price === 'number' ? item.price : parseFloat(String(item.price || 0));
            const isPriceZero = isNaN(numPrice) || numPrice <= 0;

            return (
              <div
                key={i}
                role="button"
                tabIndex={0}
                aria-label={t('common:aria.viewDetails', {
                  code: item.code,
                  defaultValue: `${item.code} Detaylarını İncele`,
                })}
                className="group border-border-subtle hover:bg-surface-subtle-hover focus-visible:bg-surface-subtle-hover flex cursor-pointer items-center justify-between border-b px-3 py-2.5 transition-colors focus-visible:outline-none"
                onClick={() => onItemClick?.(activeMarketTab, item)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    onItemClick?.(activeMarketTab, item);
                  }
                }}
              >
                <div className="flex min-w-0 flex-1 flex-col">
                  <div className="flex items-center">
                    <span className="font-heading text-text-main group-hover:text-primary font-bold tracking-tight transition-colors">
                      {item.code}
                    </span>
                    {badge}
                  </div>
                  <span className="text-2xs text-text-muted truncate pr-4" title={item.name}>
                    {item.name}
                  </span>
                </div>
                <div
                  className={`text-right font-mono text-sm font-medium tracking-tight whitespace-nowrap ${
                    isPriceZero ? 'text-text-muted' : 'text-text-main'
                  }`}
                >
                  {isPriceZero
                    ? '---'
                    : formatAssetPrice(numPrice, {
                        assetType:
                          activeMarketTab === 'currencies'
                            ? 'CURRENCY'
                            : activeMarketTab === 'funds'
                              ? 'TEFAS'
                              : 'BIST',
                      })}
                </div>
              </div>
            );
          })}
        </div>
      </StateView>
      <div className="text-2xs text-text-muted mt-3 text-right">
        {t('common:market.policyRate', {
          rate: market?.policy_rate || '---',
          defaultValue: `TCMB Politika Faizi: %${market?.policy_rate || '---'}`,
        })}
      </div>
    </Card>
  );
}
