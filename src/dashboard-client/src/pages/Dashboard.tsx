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
  Filler,
} from 'chart.js';

import { BalanceModal } from '../components/modals/BalanceModal';
import { SyncModal } from '../components/modals/SyncModal';
import { TradeModal } from '../components/modals/TradeModal';
import { FundDetailModal } from '../components/modals/FundDetailModal';
import { BistDetailModal } from '../components/modals/BistDetailModal';
import { IpoDetailModal } from '../components/modals/IpoDetailModal';
import { SignalDetailModal } from '../components/modals/SignalDetailModal';
import { KapDetailModal } from '../components/modals/KapDetailModal';
import { CurrencyDetailModal } from '../components/modals/CurrencyDetailModal';

import { PortfolioOverview } from '../components/dashboard/PortfolioOverview';
import { ActiveSignals } from '../components/dashboard/ActiveSignals';
import { KapDisclosures } from '../components/dashboard/KapDisclosures';
import { MarketOverview } from '../components/dashboard/MarketOverview';
import { HoldingsTable } from '../components/dashboard/HoldingsTable';
import { TradeHistoryTable } from '../components/dashboard/TradeHistoryTable';

import {
  usePortfolio,
  usePerformance,
  useSignals,
  useMarketOverview,
  useKap,
  useTrades,
} from '../hooks/useDashboardData';
import { useModalStore } from '../stores/useModalStore';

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

export default function Dashboard() {
  const [activeMarketTab, setActiveMarketTab] = useState<
    'currencies' | 'funds' | 'ipos' | 'bist' | string
  >('currencies');
  const [marketSearch, setMarketSearch] = useState('');

  const { activeModal, modalData, openModal, closeModal } = useModalStore();

  // Fetch data
  const { data: portfolio, isLoading: isPortfolioLoading } = usePortfolio();
  const { data: performance, isLoading: isPerfLoading } = usePerformance(30);
  const { data: signals, isLoading: isSignalsLoading } = useSignals();
  const { data: market, isLoading: isMarketLoading } = useMarketOverview();
  const { data: kapDisclosures, isLoading: isKapLoading } = useKap();
  const { data: trades, isLoading: isTradesLoading } = useTrades();

  const handleTrade = (
    asset?: string,
    action?: 'BUY' | 'SELL',
    price?: string | number,
    amount?: string | number,
    qty?: string | number
  ) => {
    openModal('trade', { asset, action: action || 'BUY', price, amount, qty });
  };

  return (
    <>
      <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
        <PortfolioOverview
          portfolio={portfolio}
          performance={performance}
          isPortfolioLoading={isPortfolioLoading}
          isPerfLoading={isPerfLoading}
          onActionClick={() => openModal('balance')}
        />

        <ActiveSignals
          signals={signals}
          isSignalsLoading={isSignalsLoading}
          onSignalClick={(signal) => openModal('signal', signal)}
        />

        <KapDisclosures
          kapDisclosures={kapDisclosures}
          isKapLoading={isKapLoading}
          onKapClick={(kap) => openModal('kap', kap)}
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
            if (tab === 'currencies') openModal('currency', item.code);
            else if (tab === 'funds') openModal('fund', item.code);
            else if (tab === 'ipos') openModal('ipo', item._raw || item);
            else if (tab === 'bist') openModal('stock', item.code);
          }}
        />

        <HoldingsTable
          portfolio={portfolio}
          isPortfolioLoading={isPortfolioLoading}
          onAssetClick={(code, isBistOrIpo, assetType) => {
            const isCurrency =
              assetType === 'CURRENCY' ||
              assetType === 'GOLD' ||
              ['USD', 'EUR', 'GBP', 'GOLD', 'GLD', 'XAU'].includes(code?.toUpperCase() || '');
            if (isCurrency) openModal('currency', code);
            else if (isBistOrIpo) openModal('stock', code);
            else openModal('fund', code);
          }}
        />

        <TradeHistoryTable trades={trades} isTradesLoading={isTradesLoading} />
      </div>

      <BalanceModal isOpen={activeModal === 'balance'} onClose={closeModal} />
      <SyncModal isOpen={activeModal === 'sync'} onClose={closeModal} />
      <TradeModal
        isOpen={activeModal === 'trade'}
        onClose={closeModal}
        initialData={activeModal === 'trade' ? modalData : null}
      />

      {/* Detail Modals */}
      <FundDetailModal
        isOpen={activeModal === 'fund'}
        onClose={closeModal}
        fundCode={activeModal === 'fund' ? modalData : null}
        onTrade={(asset, action, price) => handleTrade(asset, action, price)}
      />
      <BistDetailModal
        isOpen={activeModal === 'stock'}
        onClose={closeModal}
        stockCode={activeModal === 'stock' ? modalData : null}
        onTrade={(asset, action, price) => handleTrade(asset, action, price)}
      />
      <IpoDetailModal
        isOpen={activeModal === 'ipo'}
        onClose={closeModal}
        ipoData={activeModal === 'ipo' ? modalData : null}
        onTrade={(asset, action, price) => handleTrade(asset, action, price)}
      />
      <SignalDetailModal
        isOpen={activeModal === 'signal'}
        onClose={closeModal}
        signalData={activeModal === 'signal' ? modalData : null}
        onTrade={(asset, action, price) =>
          handleTrade(
            asset,
            action,
            price,
            modalData?.details?.suggested_amount,
            modalData?.details?.suggested_qty
          )
        }
      />
      <KapDetailModal
        isOpen={activeModal === 'kap'}
        onClose={closeModal}
        kapData={activeModal === 'kap' ? modalData : null}
        onTrade={(stockCode) => handleTrade(stockCode, 'BUY')}
      />
      <CurrencyDetailModal
        isOpen={activeModal === 'currency'}
        onClose={closeModal}
        currencyCode={activeModal === 'currency' ? modalData : null}
        onTrade={(asset, action, price) => handleTrade(asset, action, price)}
      />
    </>
  );
}
