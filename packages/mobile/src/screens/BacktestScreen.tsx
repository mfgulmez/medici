import React from 'react';
import { View, Text, StyleSheet, ScrollView, TouchableOpacity } from 'react-native';
import { FlaskConical, Play, CheckCircle2, AlertTriangle } from 'lucide-react-native';

export function BacktestScreen() {
  const recentRuns = [
    {
      id: 'run-01',
      name: 'BIST Trend Momentum v2.1',
      sharpe: '2.14',
      maxDrawdown: '-8.4%',
      cagr: '+42.6%',
      status: 'SUCCESS',
      date: '08.09.2026',
    },
    {
      id: 'run-02',
      name: 'TEFAS Fon Rotasyon Modeli',
      sharpe: '1.82',
      maxDrawdown: '-4.2%',
      cagr: '+34.1%',
      status: 'SUCCESS',
      date: '07.09.2026',
    },
    {
      id: 'run-03',
      name: 'HRP Risk Parite Simülasyonu',
      sharpe: '1.95',
      maxDrawdown: '-5.1%',
      cagr: '+38.9%',
      status: 'SUCCESS',
      date: '05.09.2026',
    },
  ];

  return (
    <ScrollView
      testID="backtest-screen"
      style={styles.screen}
      contentContainerStyle={styles.content}
    >
      <View style={styles.header}>
        <Text style={styles.title}>Strateji Backtest</Text>
        <Text style={styles.subtitle}>
          Tarihsel piyasa verileri üzerinde kantitatif strateji doğrulaması
        </Text>
      </View>

      {/* New Backtest Study CTA Card */}
      <View style={styles.launcherCard}>
        <View style={styles.launcherHeader}>
          <FlaskConical size={24} color="#2563eb" />
          <Text style={styles.launcherTitle}>Yeni Backtest Çalışması</Text>
        </View>
        <Text style={styles.launcherDesc}>
          Walk-Forward optimizasyonu ve DSR (Deflated Sharpe Ratio) testleri ile aşırı öğrenme (overfitting) riskini ölçün.
        </Text>
        <TouchableOpacity
          accessibilityRole="button"
          accessibilityLabel="Backtest Başlat"
          style={styles.runButton}
          activeOpacity={0.8}
        >
          <Play size={16} color="#ffffff" fill="#ffffff" />
          <Text style={styles.runButtonText}>Simülasyon Başlat</Text>
        </TouchableOpacity>
      </View>

      <Text style={styles.sectionHeading}>Son Doğrulama Sonuçları</Text>

      {recentRuns.map((run) => (
        <View key={run.id} style={styles.runCard}>
          <View style={styles.runTop}>
            <Text style={styles.runName}>{run.name}</Text>
            <View style={styles.statusBadge}>
              <CheckCircle2 size={12} color="#10b981" />
              <Text style={styles.statusText}>{run.status}</Text>
            </View>
          </View>

          <View style={styles.kpiRow}>
            <View style={styles.kpiCol}>
              <Text style={styles.kpiLabel}>Sharpe Oranı</Text>
              <Text style={styles.kpiVal}>{run.sharpe}</Text>
            </View>
            <View style={styles.kpiCol}>
              <Text style={styles.kpiLabel}>Maks. Düşüş</Text>
              <Text style={[styles.kpiVal, styles.textDanger]}>{run.maxDrawdown}</Text>
            </View>
            <View style={styles.kpiCol}>
              <Text style={styles.kpiLabel}>Yıllık Getiri</Text>
              <Text style={[styles.kpiVal, styles.textSuccess]}>{run.cagr}</Text>
            </View>
          </View>

          <Text style={styles.dateLabel}>{run.date}</Text>
        </View>
      ))}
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
    lineHeight: 18,
  },
  launcherCard: {
    backgroundColor: 'rgba(37, 99, 235, 0.1)',
    borderWidth: 1,
    borderColor: 'rgba(37, 99, 235, 0.3)',
    borderRadius: 16,
    padding: 16,
    marginBottom: 20,
  },
  launcherHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    marginBottom: 8,
  },
  launcherTitle: {
    fontSize: 16,
    fontWeight: '700',
    color: '#f8fafc',
  },
  launcherDesc: {
    fontSize: 13,
    color: '#cbd5e1',
    lineHeight: 18,
    marginBottom: 14,
  },
  runButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
    backgroundColor: '#2563eb',
    height: 44, // WCAG 2.5.5
    borderRadius: 10,
  },
  runButtonText: {
    color: '#ffffff',
    fontSize: 14,
    fontWeight: '700',
  },
  sectionHeading: {
    fontSize: 15,
    fontWeight: '700',
    color: '#f8fafc',
    marginBottom: 12,
  },
  runCard: {
    backgroundColor: '#111827',
    borderWidth: 1,
    borderColor: 'rgba(255, 255, 255, 0.08)',
    borderRadius: 14,
    padding: 14,
    marginBottom: 10,
  },
  runTop: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 10,
  },
  runName: {
    fontSize: 14,
    fontWeight: '700',
    color: '#f8fafc',
  },
  statusBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    backgroundColor: 'rgba(16, 185, 129, 0.15)',
    borderRadius: 6,
    paddingHorizontal: 6,
    paddingVertical: 2,
  },
  statusText: {
    fontSize: 10,
    fontWeight: '700',
    color: '#10b981',
  },
  kpiRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 8,
  },
  kpiCol: {
    flex: 1,
  },
  kpiLabel: {
    fontSize: 11,
    color: '#8896ab',
    marginBottom: 2,
  },
  kpiVal: {
    fontSize: 14,
    fontWeight: '700',
    color: '#f8fafc',
  },
  textDanger: {
    color: '#ef4444',
  },
  textSuccess: {
    color: '#10b981',
  },
  dateLabel: {
    fontSize: 11,
    color: '#8896ab',
    textAlign: 'right',
  },
});
