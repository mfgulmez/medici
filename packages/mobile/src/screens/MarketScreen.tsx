import React, { useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  RefreshControl,
  ActivityIndicator,
} from 'react-native';
import { BarChart2, TrendingUp } from 'lucide-react-native';
import { useMarketOverview } from '@medici/shared';

export function MarketScreen() {
  const { data: marketData, isLoading, refetch } = useMarketOverview();
  const [refreshing, setRefreshing] = useState(false);

  const onRefresh = async () => {
    setRefreshing(true);
    await refetch();
    setRefreshing(false);
  };

  if (isLoading && !marketData) {
    return (
      <View testID="market-loading" style={styles.centerContainer}>
        <ActivityIndicator size="large" color="#2563eb" />
        <Text style={styles.loadingText}>Piyasa Verileri Yükleniyor...</Text>
      </View>
    );
  }

  const marketCategories = [
    { name: 'BIST 100', code: 'XU100', value: '10.850,20', change: '+1.45%', isUp: true },
    { name: 'TEFAS Fon Piyasası', code: 'TEFAS', value: '3.420 Varlık', change: '+0.85%', isUp: true },
    { name: 'USD / TRY', code: 'USDTRY', value: '34,25 ₺', change: '+0.12%', isUp: true },
    { name: 'Gram Altın', code: 'GLD', value: '2.940 ₺', change: '+0.65%', isUp: true },
    { name: 'Bitcoin', code: 'BTC/USDT', value: '$68.450', change: '-0.80%', isUp: false },
  ];

  return (
    <ScrollView
      testID="market-screen"
      style={styles.screen}
      contentContainerStyle={styles.content}
      refreshControl={
        <RefreshControl
          refreshing={refreshing}
          onRefresh={onRefresh}
          tintColor="#2563eb"
          colors={['#2563eb']}
        />
      }
    >
      <View style={styles.header}>
        <Text style={styles.title}>Piyasa Özeti</Text>
        <Text style={styles.subtitle}>BIST, TEFAS, Döviz ve Kripto Piyasaları</Text>
      </View>

      <View style={styles.grid}>
        {marketCategories.map((m) => (
          <View key={m.code} style={styles.marketCard}>
            <View style={styles.cardTop}>
              <View>
                <Text style={styles.marketName}>{m.name}</Text>
                <Text style={styles.marketCode}>{m.code}</Text>
              </View>
              <View
                style={[
                  styles.changeBadge,
                  m.isUp ? styles.badgeSuccess : styles.badgeDanger,
                ]}
              >
                <Text
                  style={[
                    styles.changeText,
                    m.isUp ? styles.textSuccess : styles.textDanger,
                  ]}
                >
                  {m.change}
                </Text>
              </View>
            </View>

            <View style={styles.cardBottom}>
              <Text style={styles.marketValue}>{m.value}</Text>
              <BarChart2 size={18} color="#8896ab" />
            </View>
          </View>
        ))}
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    backgroundColor: '#0a0e17',
  },
  content: {
    padding: 16,
    paddingBottom: 40,
  },
  centerContainer: {
    flex: 1,
    backgroundColor: '#0a0e17',
    alignItems: 'center',
    justifyContent: 'center',
  },
  loadingText: {
    color: '#8896ab',
    marginTop: 12,
  },
  header: {
    marginBottom: 16,
  },
  title: {
    fontSize: 22,
    fontWeight: '800',
    color: '#f8fafc',
  },
  subtitle: {
    fontSize: 13,
    color: '#8896ab',
    marginTop: 4,
  },
  grid: {
    gap: 12,
  },
  marketCard: {
    backgroundColor: '#111827',
    borderWidth: 1,
    borderColor: 'rgba(255, 255, 255, 0.08)',
    borderRadius: 14,
    padding: 16,
  },
  cardTop: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    marginBottom: 12,
  },
  marketName: {
    fontSize: 15,
    fontWeight: '700',
    color: '#f8fafc',
  },
  marketCode: {
    fontSize: 12,
    color: '#8896ab',
    marginTop: 2,
  },
  changeBadge: {
    paddingHorizontal: 8,
    paddingVertical: 3,
    borderRadius: 6,
  },
  badgeSuccess: {
    backgroundColor: 'rgba(16, 185, 129, 0.15)',
  },
  badgeDanger: {
    backgroundColor: 'rgba(239, 68, 68, 0.15)',
  },
  changeText: {
    fontSize: 12,
    fontWeight: '700',
  },
  textSuccess: {
    color: '#10b981',
  },
  textDanger: {
    color: '#ef4444',
  },
  cardBottom: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  marketValue: {
    fontSize: 18,
    fontWeight: '800',
    color: '#cbd5e1',
  },
});
