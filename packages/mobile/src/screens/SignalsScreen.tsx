import React, { useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ActivityIndicator,
  TouchableOpacity,
  RefreshControl,
  FlatList,
} from 'react-native';
import { Zap, Shield, AlertCircle, RefreshCw, ArrowUpRight, ArrowDownRight } from 'lucide-react-native';
import { useSignals, type Signal } from '@medici/shared';
import { QuickTradeModal } from '../components/modals/QuickTradeModal';

export function SignalsScreen() {
  const {
    data: signals,
    isLoading,
    isError,
    error,
    refetch,
  } = useSignals();

  const [refreshing, setRefreshing] = useState(false);
  const [selectedSignal, setSelectedSignal] = useState<Signal | null>(null);

  const onRefresh = async () => {
    setRefreshing(true);
    await refetch();
    setRefreshing(false);
  };

  if (isLoading && !signals) {
    return (
      <View testID="signals-loading" style={styles.centerContainer}>
        <ActivityIndicator size="large" color="#2563eb" />
        <Text style={styles.loadingText}>Kayıtlı Sinyaller Taranıyor...</Text>
      </View>
    );
  }

  if (isError) {
    const errorMsg = error instanceof Error ? error.message : 'Sinyaller alınamadı.';
    return (
      <View testID="signals-error" style={styles.centerContainer}>
        <AlertCircle size={44} color="#ef4444" />
        <Text style={styles.errorTitle}>Sinyal Motoru Hatası</Text>
        <Text style={styles.errorSubtitle}>{errorMsg}</Text>
        <TouchableOpacity
          accessibilityRole="button"
          accessibilityLabel="Yeniden Dene"
          onPress={() => refetch()}
          style={styles.retryButton}
        >
          <RefreshCw size={18} color="#ffffff" />
          <Text style={styles.retryText}>Yeniden Dene</Text>
        </TouchableOpacity>
      </View>
    );
  }

  const activeSignals = (signals || []).filter((s) => s.is_active !== false);

  const renderSignalCard = ({ item }: { item: Signal }) => {
    const isBuy = item.action === 'BUY';
    const stratId = item.strategy_profile_id
      ? item.strategy_profile_id.replace('strat_', '').slice(0, 10)
      : null;

    // Determine asset taxonomy from signal_type or asset_code pattern
    const taxonomy = item.signal_type.includes('TEFAS')
      ? 'TEFAS'
      : item.signal_type.includes('CRYPTO')
      ? 'CRYPTO'
      : item.signal_type.includes('FOREX')
      ? 'FOREX'
      : 'BIST';

    return (
      <TouchableOpacity
        testID={`signal-card-${item.asset_code}`}
        accessibilityRole="button"
        accessibilityLabel={`${item.action} sinyali: ${item.asset_code}`}
        activeOpacity={0.75}
        onPress={() => setSelectedSignal(item)}
        style={[
          styles.card,
          isBuy ? styles.cardBorderBuy : styles.cardBorderSell,
        ]}
      >
        {/* Left Color Indicator Stripe */}
        <View
          style={[
            styles.stripe,
            isBuy ? styles.stripeBuy : styles.stripeSell,
          ]}
        />

        <View style={styles.cardBody}>
          {/* Top Row: Ticker, Taxonomy Badge, Action Badge, Confidence */}
          <View style={styles.cardHeader}>
            <View style={styles.headerLeft}>
              <Text style={styles.ticker}>{item.asset_code}</Text>

              {/* Taxonomy Badge */}
              <View style={styles.taxonomyBadge}>
                <Text style={styles.taxonomyText}>{taxonomy}</Text>
              </View>

              {/* Action Badge (BUY / SELL) */}
              <View
                style={[
                  styles.actionBadge,
                  isBuy ? styles.actionBadgeBuy : styles.actionBadgeSell,
                ]}
              >
                {isBuy ? (
                  <ArrowUpRight size={12} color="#10b981" />
                ) : (
                  <ArrowDownRight size={12} color="#ef4444" />
                )}
                <Text
                  style={[
                    styles.actionText,
                    isBuy ? styles.textSuccess : styles.textDanger,
                  ]}
                >
                  {item.action}
                </Text>
              </View>
            </View>

            {/* Confidence Badge */}
            {item.confidence !== undefined && (
              <View style={styles.confidenceBadge}>
                <Zap size={11} color="#2563eb" />
                <Text style={styles.confidenceText}>%{item.confidence}</Text>
              </View>
            )}
          </View>

          {/* Signal Message / Reason */}
          <Text style={styles.message} numberOfLines={2}>
            {item.message || `${item.action} önerisi oluşturuldu.`}
          </Text>

          {/* Footer: Strategy Profile & Date */}
          <View style={styles.cardFooter}>
            {stratId ? (
              <View style={styles.strategyBadge}>
                <Shield size={11} color="#9333ea" />
                <Text style={styles.strategyText}>Model: {stratId}</Text>
              </View>
            ) : (
              <View style={styles.strategyBadge}>
                <Text style={styles.strategyText}>Algoritmik Kural</Text>
              </View>
            )}

            <Text style={styles.dateText}>
              {new Date(item.created_at).toLocaleDateString('tr-TR')}
            </Text>
          </View>
        </View>
      </TouchableOpacity>
    );
  };

  const renderEmpty = () => (
    <View testID="signals-empty" style={styles.emptyContainer}>
      <Zap size={48} color="#4b5563" />
      <Text style={styles.emptyTitle}>Aktif Sinyal Bulunmuyor</Text>
      <Text style={styles.emptySubtitle}>
        Piyasa koşulları ve algoritmik strateji kuralları tarandığında yeni al/sat fırsatları burada listelenecektir.
      </Text>
    </View>
  );

  return (
    <View testID="signals-screen" style={styles.screen}>
      <FlatList
        data={activeSignals}
        keyExtractor={(item) => item.id}
        renderItem={renderSignalCard}
        ListEmptyComponent={renderEmpty}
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

      {/* Quick Trade Modal pre-populated from signal */}
      {selectedSignal && (
        <QuickTradeModal
          visible={!!selectedSignal}
          initialAsset={selectedSignal.asset_code}
          initialAction={selectedSignal.action === 'SELL' ? 'SELL' : 'BUY'}
          onClose={() => setSelectedSignal(null)}
          onExecute={async () => {
            await refetch();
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
    paddingTop: 16,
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
    height: 44, // WCAG
    borderRadius: 10,
  },
  retryText: {
    color: '#ffffff',
    fontSize: 14,
    fontWeight: '600',
  },
  card: {
    backgroundColor: '#111827',
    borderRadius: 14,
    marginBottom: 12,
    overflow: 'hidden',
    borderWidth: 1,
    position: 'relative',
    minHeight: 80,
  },
  cardBorderBuy: {
    borderColor: 'rgba(16, 185, 129, 0.25)',
  },
  cardBorderSell: {
    borderColor: 'rgba(239, 68, 68, 0.25)',
  },
  stripe: {
    position: 'absolute',
    top: 0,
    bottom: 0,
    left: 0,
    width: 4,
  },
  stripeBuy: {
    backgroundColor: '#10b981',
  },
  stripeSell: {
    backgroundColor: '#ef4444',
  },
  cardBody: {
    padding: 14,
    paddingLeft: 16,
  },
  cardHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 8,
  },
  headerLeft: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  ticker: {
    fontSize: 16,
    fontWeight: '700',
    color: '#f8fafc',
  },
  taxonomyBadge: {
    backgroundColor: 'rgba(255, 255, 255, 0.06)',
    borderWidth: 1,
    borderColor: 'rgba(255, 255, 255, 0.1)',
    borderRadius: 6,
    paddingHorizontal: 6,
    paddingVertical: 2,
  },
  taxonomyText: {
    fontSize: 10,
    fontWeight: '700',
    color: '#cbd5e1',
  },
  actionBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 2,
    borderRadius: 6,
    paddingHorizontal: 6,
    paddingVertical: 2,
  },
  actionBadgeBuy: {
    backgroundColor: 'rgba(16, 185, 129, 0.15)',
  },
  actionBadgeSell: {
    backgroundColor: 'rgba(239, 68, 68, 0.15)',
  },
  actionText: {
    fontSize: 11,
    fontWeight: '700',
  },
  confidenceBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    backgroundColor: 'rgba(37, 99, 235, 0.12)',
    borderWidth: 1,
    borderColor: 'rgba(37, 99, 235, 0.3)',
    borderRadius: 6,
    paddingHorizontal: 6,
    paddingVertical: 2,
  },
  confidenceText: {
    fontSize: 11,
    fontWeight: '700',
    color: '#2563eb',
  },
  message: {
    fontSize: 13,
    color: '#cbd5e1',
    lineHeight: 18,
    marginBottom: 10,
  },
  cardFooter: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingTop: 8,
    borderTopWidth: 1,
    borderTopColor: 'rgba(255, 255, 255, 0.05)',
  },
  strategyBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
  },
  strategyText: {
    fontSize: 11,
    color: '#8896ab',
    fontWeight: '500',
  },
  dateText: {
    fontSize: 11,
    color: '#8896ab',
  },
  textSuccess: {
    color: '#10b981',
  },
  textDanger: {
    color: '#ef4444',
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
