import React from 'react';
import { Card } from '../ui/Card';
import { Search } from 'lucide-react';
import { Skeleton } from '../ui/Skeleton';

export function MarketOverview({ 
  market, 
  kapDisclosures,
  isMarketLoading, 
  activeMarketTab, 
  setActiveMarketTab,
  marketSearch,
  setMarketSearch,
  onItemClick 
}) {
  if (isMarketLoading) {
    return (
      <Card title="Market Overview" className="md:col-span-3 min-h-[300px]">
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

  let items = [];
  const deferredSearch = React.useDeferredValue(marketSearch);
  const search = deferredSearch.toLowerCase();
  
  if (activeMarketTab === 'currencies') {
    items = Object.entries(market?.currencies || {}).map(([c, r]) => ({ code: c, name: c, price: r, isCurrency: true }));
    if (market?.gold) {
      items.unshift({ code: 'GOLD', name: 'Gram Altın', price: market.gold, isCurrency: true });
    }
  } else if (activeMarketTab === 'funds') {
    items = Object.entries(market?.funds || {}).map(([c, v]) => ({ code: c, name: v.name, price: v.price }));
  } else if (activeMarketTab === 'ipos') {
    items = (market?.ipos || []).map(ipo => {
      const bistPrice = market?.bist?.[ipo.asset_code]?.price;
      return {
        code: ipo.asset_code, 
        name: ipo.company_name || ipo.company, 
        price: ipo.price || bistPrice, 
        status: ipo.status,
        _raw: { ...ipo, bist_price: bistPrice }
      };
    });
  } else if (activeMarketTab === 'bist') {
    items = Object.entries(market?.bist || {}).map(([c, v]) => ({ code: c, name: v.name, price: v.price }));
  }
  
  const filtered = items.filter(it => it.code?.toLowerCase().includes(search) || it.name?.toLowerCase().includes(search));

  const tabs = [
    { id: 'currencies', label: 'Currencies' },
    { id: 'funds', label: 'Mutual Funds' },
    { id: 'ipos', label: 'IPOs' },
    { id: 'bist', label: 'BİST' }
  ];

  return (
    <Card title="Market Overview" className="md:col-span-3 min-h-[300px]">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-end mb-4 gap-4 border-b border-white/10 pb-3">
        <div 
          className="flex w-full sm:w-auto overflow-x-auto hide-scrollbar gap-6"
          role="tablist" 
          aria-label="Market Data Tabs"
        >
          {tabs.map(tab => (
            <button 
              key={tab.id}
              role="tab"
              aria-selected={activeMarketTab === tab.id}
              onClick={() => setActiveMarketTab(tab.id)} 
              className={`pb-2 text-xs tracking-widest uppercase font-bold transition-colors whitespace-nowrap focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)] ${activeMarketTab === tab.id ? 'text-[var(--color-primary)] border-b-2 border-[var(--color-primary)]' : 'text-[var(--color-text-secondary)] hover:text-white'}`}
            >
              {tab.label}
            </button>
          ))}
        </div>
        
        <div className="relative w-full sm:w-48 shrink-0">
          <Search className="absolute left-2.5 top-2 w-4 h-4 text-[var(--color-text-muted)]" aria-hidden="true" />
          <input 
            type="text" 
            placeholder="Ara..." 
            aria-label="Search markets"
            className="bg-black/20 border border-white/5 rounded-md pl-9 pr-3 py-1.5 text-xs text-[var(--color-text-main)] w-full focus:outline-none focus:border-[var(--color-primary)] transition-colors focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
            value={marketSearch}
            onChange={e => setMarketSearch(e.target.value)}
          />
        </div>
      </div>
      
      <div className="flex flex-col mt-2 max-h-[400px] overflow-y-auto pr-2 relative" role="tabpanel">
        <div className="flex justify-between px-3 py-2 text-[10px] uppercase tracking-widest text-[var(--color-text-secondary)] font-semibold border-b border-white/10 sticky top-0 bg-[var(--color-card-bg)] backdrop-blur-md z-10">
          <div>Sembol</div>
          <div className="text-right">Fiyat</div>
        </div>
        
        {filtered.length > 0 ? filtered.map((item, i) => {
          let badge = null;
          if (activeMarketTab === 'funds') {
            badge = <span className="text-[10px] px-1.5 py-0.5 rounded-sm font-bold bg-[var(--color-primary)]/10 text-[var(--color-primary)] shrink-0 ml-2 border border-[var(--color-primary)]/20">T+{item.buyVal || 1}/T+{item.sellVal || 2}</span>;
          } else if (activeMarketTab === 'ipos' && item.status) {
            const statusStr = item.status.toUpperCase();
            let colorClass = 'bg-white/5 text-[var(--color-text-muted)] border-white/10';
            
            if (statusStr.includes('ACTIVE') || statusStr.includes('TALEP') || statusStr.includes('İŞLEM') || statusStr.includes('COMPLETED')) {
              colorClass = 'bg-[var(--color-success)]/10 text-[var(--color-success)] border-[var(--color-success)]/20 shadow-[0_0_8px_rgba(8,153,129,0.15)]';
            } else if (statusStr.includes('UPCOMING') || statusStr.includes('ONAY')) {
              colorClass = 'bg-[var(--color-primary)]/10 text-[var(--color-primary)] border-[var(--color-primary)]/20';
            } else if (statusStr.includes('TASLAK') || statusStr.includes('DRAFT')) {
              colorClass = 'bg-[var(--color-warning)]/10 text-[var(--color-warning)] border-[var(--color-warning)]/20';
            } else if (statusStr.includes('CANCELLED') || statusStr.includes('İPTAL')) {
              colorClass = 'bg-[var(--color-danger)]/10 text-[var(--color-danger)] border-[var(--color-danger)]/20';
            }
            badge = <span className={`text-[10px] px-1.5 py-0.5 rounded-sm font-bold shrink-0 ml-2 border ${colorClass}`}>{item.status}</span>;
          } else if (activeMarketTab === 'bist') {
            const hasKap = kapDisclosures?.some(d => d.stock_code === item.code);
            if (hasKap) {
              badge = <span className="text-[10px] px-1.5 py-0.5 rounded-sm font-bold bg-[var(--color-success)]/10 text-[var(--color-success)] shrink-0 ml-2 border border-[var(--color-success)]/20">KAP</span>;
            }
          }

          const isPriceZero = parseFloat(item.price || 0) <= 0;

          return (
            <div 
              key={i} 
              role="button"
              tabIndex={0}
              aria-label={`View details for ${item.code}`}
              className="flex justify-between items-center px-3 py-2.5 bg-transparent hover:bg-white/[0.04] border-b border-white/5 transition-colors cursor-pointer group focus-visible:outline-none focus-visible:bg-white/10" 
              onClick={() => onItemClick(activeMarketTab, item)}
              onKeyDown={(e) => e.key === 'Enter' && onItemClick(activeMarketTab, item)}
            >
              <div className="flex flex-col min-w-0 flex-1">
                <div className="flex items-center">
                  <span className="font-bold tracking-tight text-[var(--color-text-main)] group-hover:text-[var(--color-primary)] transition-colors">{item.code}</span>
                  {badge}
                </div>
                <span className="text-[10px] text-[var(--color-text-secondary)] truncate pr-4" title={item.name}>{item.name}</span>
              </div>
              <div className={`text-right font-mono text-sm font-medium tracking-tight whitespace-nowrap ${isPriceZero ? 'text-[var(--color-text-muted)]' : 'text-[var(--color-text-main)]'}`}>
                {isPriceZero 
                  ? '---' 
                  : item.isCurrency 
                    ? parseFloat(item.price).toLocaleString('tr-TR', {minimumFractionDigits:4}) 
                    : parseFloat(item.price).toLocaleString('tr-TR', {style:'currency', currency:'TRY', minimumFractionDigits:activeMarketTab==='bist'?2:4})}
              </div>
            </div>
          );
        }) : (
          <div className="text-center text-[var(--color-text-muted)] py-8 text-sm">Kayıt bulunamadı.</div>
        )}
      </div>
      <div className="mt-3 text-xs text-[var(--color-text-muted)] text-right">TCMB Politika Faizi: %{market?.policy_rate || '---'}</div>
    </Card>
  );
}
