import React, { useState } from 'react';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  ArcElement,
  Tooltip,
  Legend,
  Filler
} from 'chart.js';

import { BalanceModal } from '../components/modals/BalanceModal';
import { SyncModal } from '../components/modals/SyncModal';
import { TradeModal } from '../components/modals/TradeModal';
import { FundDetailModal } from '../components/modals/FundDetailModal';
import { BistDetailModal } from '../components/modals/BistDetailModal';
import { IpoDetailModal } from '../components/modals/IpoDetailModal';
import { SignalDetailModal } from '../components/modals/SignalDetailModal';
import { KapDetailModal } from '../components/modals/KapDetailModal';

import { PortfolioOverview } from '../components/dashboard/PortfolioOverview';
import { ActiveSignals } from '../components/dashboard/ActiveSignals';
import { KapDisclosures } from '../components/dashboard/KapDisclosures';
import { MarketOverview } from '../components/dashboard/MarketOverview';
import { HoldingsTable } from '../components/dashboard/HoldingsTable';
import { TradeHistoryTable } from '../components/dashboard/TradeHistoryTable';

import { usePortfolio, usePerformance, useSignals, useMarketOverview, useKap, useTrades } from '../hooks/useDashboardData';

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  ArcElement,
  Tooltip,
  Legend,
  Filler
);

export function Dashboard() {
  const [isBalanceOpen, setIsBalanceOpen] = useState(false);
  const [isTradeOpen, setIsTradeOpen] = useState(false);
  const [tradePreset, setTradePreset] = useState(null);
  const [activeMarketTab, setActiveMarketTab] = useState('currencies');
  const [marketSearch, setMarketSearch] = useState('');

  // Modal states
  const [selectedFund, setSelectedFund] = useState(null);
  const [selectedStock, setSelectedStock] = useState(null);
  const [selectedIpo, setSelectedIpo] = useState(null);
  const [selectedSignal, setSelectedSignal] = useState(null);
  const [selectedKap, setSelectedKap] = useState(null);

  // Fetch data
  const { data: portfolio, isLoading: isPortfolioLoading } = usePortfolio();
  const { data: performance, isLoading: isPerfLoading } = usePerformance(30);
  const { data: signals, isLoading: isSignalsLoading } = useSignals();
  const { data: market, isLoading: isMarketLoading } = useMarketOverview();
  const { data: kapDisclosures, isLoading: isKapLoading } = useKap();
  const { data: trades, isLoading: isTradesLoading } = useTrades();

  const handleTrade = (asset, action, price, amount, qty) => {
    setTradePreset({ asset, action: action || 'BUY', price, amount, qty });
    setIsTradeOpen(true);
  };

  const closeModals = () => {
    setSelectedFund(null);
    setSelectedStock(null);
    setSelectedIpo(null);
    setSelectedSignal(null);
    setSelectedKap(null);
    setIsTradeOpen(false);
    setTradePreset(null);
  };

  return (
    <>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <PortfolioOverview 
          portfolio={portfolio} 
          performance={performance}
          isPortfolioLoading={isPortfolioLoading} 
          isPerfLoading={isPerfLoading}
          onActionClick={() => setIsBalanceOpen(true)} 
        />
        
        <ActiveSignals 
          signals={signals} 
          isSignalsLoading={isSignalsLoading} 
          onSignalClick={setSelectedSignal} 
        />
        
        <KapDisclosures 
          kapDisclosures={kapDisclosures} 
          isKapLoading={isKapLoading} 
          onKapClick={setSelectedKap} 
        />
        
        <MarketOverview 
          market={market}
          kapDisclosures={kapDisclosures}
          isMarketLoading={isMarketLoading}
          activeMarketTab={activeMarketTab}
          setActiveMarketTab={setActiveMarketTab}
          marketSearch={marketSearch}
          setMarketSearch={setMarketSearch}
          onItemClick={(tab, item) => {
            if (tab === 'funds') setSelectedFund(item.code);
            else if (tab === 'ipos') setSelectedIpo(item);
            else if (tab === 'bist') setSelectedStock(item.code);
          }}
        />
        
        <HoldingsTable 
          portfolio={portfolio}
          isPortfolioLoading={isPortfolioLoading}
          onAssetClick={(code, isBistOrIpo) => {
            if (isBistOrIpo) setSelectedStock(code);
            else setSelectedFund(code);
          }}
        />
        
        <TradeHistoryTable 
          trades={trades} 
          isTradesLoading={isTradesLoading} 
        />
      </div>

      <BalanceModal isOpen={isBalanceOpen} onClose={() => setIsBalanceOpen(false)} />
      <TradeModal isOpen={isTradeOpen} onClose={closeModals} initialData={tradePreset} />

      {/* Detail Modals */}
      <FundDetailModal 
        isOpen={!!selectedFund} 
        onClose={closeModals} 
        fundCode={selectedFund} 
        onTrade={(asset, action, price) => { closeModals(); handleTrade(asset, action, price); }} 
      />
      <BistDetailModal 
        isOpen={!!selectedStock} 
        onClose={closeModals} 
        stockCode={selectedStock} 
        onTrade={(asset, action, price) => { closeModals(); handleTrade(asset, action, price); }} 
      />
      <IpoDetailModal 
        isOpen={!!selectedIpo} 
        onClose={closeModals} 
        ipoData={selectedIpo} 
        onTrade={(asset, action, price) => { closeModals(); handleTrade(asset, action, price); }} 
      />
      <SignalDetailModal 
        isOpen={!!selectedSignal} 
        onClose={closeModals} 
        signalData={selectedSignal} 
        onTrade={(asset, action, price) => { closeModals(); handleTrade(asset, action, price, selectedSignal?.details?.suggested_amount, selectedSignal?.details?.suggested_qty); }} 
      />
      <KapDetailModal 
        isOpen={!!selectedKap} 
        onClose={closeModals} 
        kapData={selectedKap} 
        onTrade={(asset, action) => { closeModals(); handleTrade(asset, action); }} 
      />
    </>
  );
}
