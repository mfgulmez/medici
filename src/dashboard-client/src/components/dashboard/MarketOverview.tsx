import React, { useMemo, useDeferredValue } from 'react';
import { Card } from '../ui/Card';
import { Search } from 'lucide-react';
import { Skeleton } from '../ui/Skeleton';
import { STATUS_CONFIG, DEFAULT_CONFIG } from '../../constants/ipoStatus';
import type { MarketData } from '../../types/market';

export interface MarketOverviewProps {
  market?: MarketData | null;
  kapDisclosures?: any[] | null;
  isMarketLoading?: boolean;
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
  activeMarketTab,
  setActiveMarketTab,
  marketSearch,
  setMarketSearch,
  onItemClick,
}: MarketOverviewProps) {
  const deferredSearch = useDeferredValue(marketSearch);

  const filtered = useMemo(() => {
    let items: any[] = [];
    const search = (deferredSearch || '').toLowerCase();

    if (activeMarketTab === 'currencies') {
      items = Object.entries(market?.currencies || {}).map(([c, r]) => ({
        code: c,
        name: c,
        price: r,
        isCurrency: true,
      }));
      if (market?.gold) {
        items.unshift({ code: 'GOLD', name: 'Gram Altın', price: market.gold, isCurrency: true });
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
  }, [market, activeMarketTab, deferredSearch]);

  if (isMarketLoading) {
    return (
      <Card title="Market Overview" className="min-h-[300px] md:col-span-3">
        <div className="space-y-4" aria-busy="true">
          <div className="flex gap-4">
            <Skeleton variant="line" width="96px" height="32px" />
            <Skeleton variant="line" width="96px" height="32px" />
            <Skeleton variant="line" width="96px" height="32px" />
          </div>
          <Skeleton variant="card" height="128px" />
        </div>
      </Card>
    );
  }

  const tabs = [
    { id: 'currencies', label: 'Currencies' },
    { id: 'funds', label: 'Mutual Funds' },
    { id: 'ipos', label: 'IPOs' },
    { id: 'bist', label: 'BİST' },
  ];

  return (
    <Card title="Market Overview" className="min-h-[300px] md:col-span-3">
      <div className="mb-4 flex flex-col items-start justify-between gap-4 border-b border-white/10 pb-3 sm:flex-row sm:items-end">
        <div
          className="hide-scrollbar flex w-full gap-6 overflow-x-auto sm:w-auto"
          role="tablist"
          aria-label="Market Data Tabs"
        >
          {tabs.map((tab) => (
            <button
              key={tab.id}
              role="tab"
              aria-selected={activeMarketTab === tab.id}
              onClick={() => setActiveMarketTab(tab.id)}
              className={`focus-visible:ring-primary pb-2 text-xs font-bold tracking-widest whitespace-nowrap uppercase transition-colors focus-visible:ring-2 focus-visible:outline-none ${activeMarketTab === tab.id ? 'border-primary text-primary border-b-2' : 'text-text-secondary hover:text-white'}`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <div className="relative w-full shrink-0 sm:w-48">
          <Search className="text-text-muted absolute top-2 left-2.5 h-4 w-4" aria-hidden="true" />
          <input
            type="text"
            placeholder="Ara..."
            aria-label="Search markets"
            className="border-card-border bg-card-bg text-text-main focus:border-primary focus-visible:ring-primary w-full rounded-md border py-1.5 pr-3 pl-9 text-xs transition-colors focus:outline-none focus-visible:ring-2"
            value={marketSearch}
            onChange={(e) => setMarketSearch(e.target.value)}
          />
        </div>
      </div>

      <div
        className="relative mt-2 flex max-h-[400px] flex-col overflow-y-auto pr-2"
        role="tabpanel"
      >
        <div className="border-card-border bg-card-bg text-text-secondary sticky top-0 z-10 flex justify-between border-b px-3 py-2 text-[10px] font-semibold tracking-widest uppercase backdrop-blur-md">
          <div>Sembol</div>
          <div className="text-right">Fiyat</div>
        </div>

        {filtered.length > 0 ? (
          filtered.map((item, i) => {
            let badge = null;
            if (activeMarketTab === 'funds') {
              badge = (
                <span className="border-primary/20 bg-primary/10 text-primary ml-2 shrink-0 rounded-sm border px-1.5 py-0.5 text-[10px] font-bold">
                  T+{item.buyVal || 1}/T+{item.sellVal || 2}
                </span>
              );
            } else if (activeMarketTab === 'ipos' && item.status) {
              const statusStr = item.status.toUpperCase();
              const cfg = STATUS_CONFIG[statusStr] || DEFAULT_CONFIG;
              badge = (
                <span
                  className="ml-2 shrink-0 rounded-sm border px-1.5 py-0.5 text-[10px] font-bold"
                  style={{
                    color: cfg.color,
                    backgroundColor: cfg.badgeBg,
                    borderColor: cfg.badgeBorder,
                  }}
                >
                  {cfg.label}
                </span>
              );
            } else if (activeMarketTab === 'bist') {
              const hasKap = kapDisclosures?.some((d: any) => d.stock_code === item.code);
              if (hasKap) {
                badge = (
                  <span className="border-success/20 bg-success/10 text-success ml-2 shrink-0 rounded-sm border px-1.5 py-0.5 text-[10px] font-bold">
                    KAP
                  </span>
                );
              }
            }

            const isPriceZero = parseFloat(item.price || 0) <= 0;

            return (
              <div
                key={i}
                role="button"
                tabIndex={0}
                aria-label={`View details for ${item.code}`}
                className="group flex cursor-pointer items-center justify-between border-b border-white/5 bg-transparent px-3 py-2.5 transition-colors hover:bg-white/[0.04] focus-visible:bg-white/10 focus-visible:outline-none"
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
                    <span className="text-text-main group-hover:text-primary font-bold tracking-tight transition-colors">
                      {item.code}
                    </span>
                    {badge}
                  </div>
                  <span className="text-text-secondary truncate pr-4 text-[10px]" title={item.name}>
                    {item.name}
                  </span>
                </div>
                <div
                  className={`text-right font-mono text-sm font-medium tracking-tight whitespace-nowrap ${isPriceZero ? 'text-text-muted' : 'text-text-main'}`}
                >
                  {isPriceZero
                    ? '---'
                    : item.isCurrency
                      ? parseFloat(item.price).toLocaleString('tr-TR', { minimumFractionDigits: 4 })
                      : parseFloat(item.price).toLocaleString('tr-TR', {
                          style: 'currency',
                          currency: 'TRY',
                          minimumFractionDigits: activeMarketTab === 'bist' ? 2 : 4,
                        })}
                </div>
              </div>
            );
          })
        ) : (
          <div className="text-text-muted py-8 text-center text-sm">Kayıt bulunamadı.</div>
        )}
      </div>
      <div className="text-text-muted mt-3 text-right text-xs">
        TCMB Politika Faizi: %{market?.policy_rate || '---'}
      </div>
    </Card>
  );
}
