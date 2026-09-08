import React, { useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ActivityIndicator,
  TouchableOpacity,
  RefreshControl,
} from 'react-native';
import { FlashList } from '@shopify/flash-list';
import { TrendingUp, TrendingDown, Wallet, RefreshCw, AlertCircle } from 'lucide-react-native';
import { usePortfolio, usePerformance, formatCurrencyTRY, type HoldingItem } from '@medici/shared';
import { HoldingsCard } from '../components/portfolio/HoldingsCard';
import { QuickTradeModal } from '../components/modals/QuickTradeModal';

export function PortfolioScreen() {
  const {
    data: portfolio,
    isLoading: isPortfolioLoading,
    isError: isPortfolioError,
    error: portfolioError,
    refetch: refetchPortfolio,
  } = usePortfolio();

  const {
    data: _performance,
    refetch: refetchPerformance,
  } = usePerformance(30);

  const [refreshing, setRefreshing] = useState(false);
  const [selectedTrade, setSelectedTrade] = useState<{
    assetCode: string;
    action: 'BUY' | 'SELL';
  } | null>(null);

  const onRefresh = async () => {
    setRefreshing(true);
    await Promise.all([refetchPortfolio(), refetchPerformance()]);
    setRefreshing(false);
  };

  const handleBuy = (item: HoldingItem) => {
    setSelectedTrade({ assetCode: item.asset_code, action: 'BUY' });
  };

  const handleSell = (item: HoldingItem) => {
    setSelectedTrade({ assetCode: item.asset_code, action: 'SELL' });
  };

  // State 1: Loading
  if (isPortfolioLoading && !portfolio) {
    return (
      <View testID="portfolio-loading" style={styles.centerContainer}>
        <ActivityIndicator size="large" color="#2563eb" />
        <Text style={styles.loadingText}>Portföy Verileri Yükleniyor...</Text>
      </View>
    );
  }

  // State 2: Error
  if (isPortfolioError) {
    const errorMsg = portfolioError instanceof Error ? portfolioError.message : 'Bağlantı hatası oluştu.';
    return (
      <View testID="portfolio-error" style={styles.centerContainer}>
        <AlertCircle size={44} color="#ef4444" />
        <Text style={styles.errorTitle}>Portföy Yüklenemedi</Text>
        <Text style={styles.errorSubtitle}>{errorMsg}</Text>
        <TouchableOpacity
          accessibilityRole="button"
          accessibilityLabel="Yeniden Dene"
          onPress={() => refetchPortfolio()}
          style={styles.retryButton}
        >
          <RefreshCw size={18} color="#ffffff" />
          <Text style={styles.retryText}>Yeniden Dene</Text>
        </TouchableOpacity>
      </View>
    );
  }

  const holdings = portfolio?.holdings || [];
  const totalValNum = parseFloat(portfolio?.total_value || '0') || 0;
  const totalReturnNum = parseFloat(portfolio?.total_return || '0') || 0;
  const totalReturnPct = portfolio?.total_return_pct ?? 0;
  const cashNum = parseFloat(portfolio?.cash_balance || '0') || 0;
  const allocation = portfolio?.allocation || {};
  const isProfitable = totalReturnNum >= 0;

  // Header KPI Section
  const renderHeader = () => (
    <View style={styles.headerArea}>
      {/* Portfolio Total Value Card */}
      <View style={styles.kpiCard}>
        <Text style={styles.kpiLabel}>Toplam Portföy Değeri</Text>
        <Text testID="kpi-total-value" style={styles.kpiValue}>
          {formatCurrencyTRY(totalValNum)}
        </Text>

        <View style={styles.kpiFooter}>
          <View style={styles.kpiReturnBadge}>
            {isProfitable ? (
              <TrendingUp size={16} color="#10b981" />
            ) : (
              <TrendingDown size={16} color="#ef4444" />
            )}
            <Text
              testID="kpi-total-return"
              style={[styles.kpiReturnText, isProfitable ? styles.textSuccess : styles.textDanger]}
            >
              {formatCurrencyTRY(totalReturnNum)} ({totalReturnPct >= 0 ? `+${totalReturnPct.toFixed(2)}%` : `${totalReturnPct.toFixed(2)}%`})
            </Text>
          </View>

          <View style={styles.cashBadge}>
            <Wallet size={14} color="#8896ab" />
            <Text style={styles.cashText}>
              Nakit: {formatCurrencyTRY(cashNum)}
            </Text>
          </View>
        </View>
      </View>

      {/* Asset Allocation Chips */}
      {Object.keys(allocation).length > 0 && (
        <View style={styles.allocationSection}>
          <Text style={styles.sectionTitle}>Varlık Dağılımı</Text>
          <View style={styles.allocationChips}>
            {Object.entries(allocation).map(([category, weight]) => (
              <View key={category} style={styles.allocChip}>
                <Text style={styles.allocCategory}>{category}</Text>
                <Text style={styles.allocWeight}>%{(weight * 100).toFixed(1)}</Text>
              </View>
            ))}
          </View>
        </View>
      )}

      <Text style={styles.holdingsHeaderTitle}>
        Pozisyonlar ({holdings.length})
      </Text>
    </View>
  );

  // State 3: Empty State (Rendered in FlashList ListEmptyComponent)
  const renderEmpty = () => (
    <View testID="portfolio-empty" style={styles.emptyContainer}>
      <Wallet size={48} color="#4b5563" />
      <Text style={styles.emptyTitle}>Henüz Pozisyon Yok</Text>
      <Text style={styles.emptySubtitle}>
        Portföyünüze varlık eklemek için Hızlı İşlem (+) butonunu kullanabilirsiniz.
      </Text>
    </View>
  );

  return (
    <View testID="portfolio-screen" style={styles.screen}>
      <FlashList
        data={holdings}
        keyExtractor={(item) => item.asset_code}
        renderItem={({ item }) => (
          <HoldingsCard
            item={item}
            onBuy={handleBuy}
            onSell={handleSell}
          />
        )}
        ListHeaderComponent={renderHeader}
        ListEmptyComponent={renderEmpty}
        estimatedItemSize={90}
        contentContainerStyle={styles.listPadding}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={onRefresh}
            tintColor="#2563eb"
            colors={['#2563eb']}
          />
        }
      />

      {/* Quick Trade Modal */}
      {selectedTrade && (
        <QuickTradeModal
          visible={!!selectedTrade}
          initialAsset={selectedTrade.assetCode}
          initialAction={selectedTrade.action}
          onClose={() => setSelectedTrade(null)}
          onExecute={async () => {
            await refetchPortfolio();
          }}
        />
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    backgroundColor: '#0a0e17',
  },
  listPadding: {
    paddingHorizontal: 16,
    paddingTop: 12,
    paddingBottom: 40,
  },
  centerContainer: {
    flex: 1,
    backgroundColor: '#0a0e17',
    alignItems: 'center',
    justifyContent: 'center',
    padding: 24,
  },
  loadingText: {
    marginTop: 12,
    color: '#8896ab',
    fontSize: 14,
    fontWeight: '500',
  },
  errorTitle: {
    fontSize: 18,
    fontWeight: '700',
    color: '#f8fafc',
    marginTop: 12,
  },
  errorSubtitle: {
    fontSize: 13,
    color: '#8896ab',
    textAlign: 'center',
    marginTop: 6,
    marginBottom: 16,
  },
  retryButton: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    backgroundColor: '#2563eb',
    paddingHorizontal: 18,
    height: 44, // WCAG compliant
    borderRadius: 10,
  },
  retryText: {
    color: '#ffffff',
    fontSize: 14,
    fontWeight: '600',
  },
  headerArea: {
    marginBottom: 16,
  },
  kpiCard: {
    backgroundColor: 'rgba(17, 24, 39, 0.7)',
    borderWidth: 1,
    borderColor: 'rgba(255, 255, 255, 0.08)',
    borderRadius: 16,
    padding: 18,
    marginBottom: 16,
  },
  kpiLabel: {
    fontSize: 13,
    color: '#8896ab',
    fontWeight: '600',
    marginBottom: 4,
  },
  kpiValue: {
    fontSize: 28,
    fontWeight: '800',
    color: '#f8fafc',
    letterSpacing: -0.5,
  },
  kpiFooter: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginTop: 12,
    paddingTop: 12,
    borderTopWidth: 1,
    borderTopColor: 'rgba(255, 255, 255, 0.06)',
  },
  kpiReturnBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
  },
  kpiReturnText: {
    fontSize: 13,
    fontWeight: '700',
  },
  cashBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
  },
  cashText: {
    fontSize: 12,
    color: '#8896ab',
    fontWeight: '500',
  },
  textSuccess: {
    color: '#10b981',
  },
  textDanger: {
    color: '#ef4444',
  },
  allocationSection: {
    marginBottom: 16,
  },
  sectionTitle: {
    fontSize: 13,
    fontWeight: '700',
    color: '#cbd5e1',
    marginBottom: 8,
    textTransform: 'uppercase',
    letterSpacing: 0.5,
  },
  allocationChips: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  allocChip: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    backgroundColor: '#111827',
    borderWidth: 1,
    borderColor: 'rgba(255, 255, 255, 0.08)',
    borderRadius: 8,
    paddingHorizontal: 10,
    paddingVertical: 6,
  },
  allocCategory: {
    fontSize: 12,
    fontWeight: '600',
    color: '#f8fafc',
  },
  allocWeight: {
    fontSize: 12,
    fontWeight: '700',
    color: '#2563eb',
  },
  holdingsHeaderTitle: {
    fontSize: 15,
    fontWeight: '700',
    color: '#f8fafc',
    marginTop: 4,
    marginBottom: 10,
  },
  emptyContainer: {
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 48,
    paddingHorizontal: 24,
  },
  emptyTitle: {
    fontSize: 16,
    fontWeight: '700',
    color: '#f8fafc',
    marginTop: 12,
  },
  emptySubtitle: {
    fontSize: 13,
    color: '#8896ab',
    textAlign: 'center',
    marginTop: 4,
    lineHeight: 18,
  },
});
