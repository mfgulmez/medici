import React, { useState } from 'react';
import { View, Text, TouchableOpacity, StyleSheet } from 'react-native';
import { ChevronDown, ChevronUp, ArrowUpRight, ArrowDownRight } from 'lucide-react-native';
import { formatAssetPrice, formatCurrencyTRY, type HoldingItem } from '@medici/shared';

export interface HoldingsCardProps {
  item: HoldingItem;
  onBuy?: (item: HoldingItem) => void;
  onSell?: (item: HoldingItem) => void;
  testID?: string;
}

export function HoldingsCard({
  item,
  onBuy,
  onSell,
  testID = `holding-card-${item.asset_code}`,
}: HoldingsCardProps) {
  const [expanded, setExpanded] = useState(false);

  const numPnl = typeof item.pnl === 'string' ? parseFloat(item.pnl) : (item.pnl || 0);
  const numPnlPct = typeof item.pnl_pct === 'string' ? parseFloat(item.pnl_pct) : (item.pnl_pct || 0);
  const isProfit = numPnl >= 0;

  const currentVal = typeof item.current_value === 'string'
    ? parseFloat(item.current_value)
    : (item.current_value || 0);

  const numPrice = typeof item.current_price === 'string'
    ? parseFloat(item.current_price)
    : (item.current_price || 0);

  const numQuantity = typeof item.quantity === 'string'
    ? parseFloat(item.quantity)
    : (item.quantity || 0);

  const numCost = typeof item.cost_basis === 'string'
    ? parseFloat(item.cost_basis)
    : (item.cost_basis || 0);

  const formattedPrice = formatAssetPrice(numPrice, { assetType: item.asset_type });
  const formattedCost = formatAssetPrice(numCost, { assetType: item.asset_type });
  const formattedVal = formatCurrencyTRY(currentVal);
  const formattedPnl = formatCurrencyTRY(numPnl);

  const valorDays = item.sell_valor_days ?? item.buy_valor_days ?? (item.asset_type === 'TEFAS' ? 1 : 2);
  const stopaj = item.stopaj_rate !== undefined ? `%${(item.stopaj_rate * 100).toFixed(0)}` : '0%';

  return (
    <View testID={testID} style={styles.card}>
      {/* Interactive Header / Top & Bottom Summary Rows */}
      <TouchableOpacity
        testID={`${testID}-toggle`}
        accessibilityRole="button"
        accessibilityLabel={`${item.asset_code} Detayları`}
        accessibilityState={{ expanded }}
        activeOpacity={0.7}
        onPress={() => setExpanded(!expanded)}
        style={styles.headerButton}
      >
        {/* Top Row: Ticker + Badge on Left, Total Value on Right */}
        <View style={styles.row}>
          <View style={styles.leftMeta}>
            <Text style={styles.ticker}>{item.asset_code}</Text>
            <View style={styles.badge}>
              <Text style={styles.badgeText}>{item.asset_type}</Text>
            </View>
          </View>
          <Text style={styles.totalValue}>{formattedVal}</Text>
        </View>

        {/* Bottom Row: Quantity x Price on Left, PnL & % on Right */}
        <View style={[styles.row, styles.subRow]}>
          <Text style={styles.quantityPrice}>
            {numQuantity} × {formattedPrice}
          </Text>
          <View style={styles.pnlContainer}>
            {isProfit ? (
              <ArrowUpRight size={14} color="#10b981" />
            ) : (
              <ArrowDownRight size={14} color="#ef4444" />
            )}
            <Text style={[styles.pnlText, isProfit ? styles.pnlSuccess : styles.pnlDanger]}>
              {formattedPnl} ({numPnlPct >= 0 ? `+${numPnlPct.toFixed(2)}%` : `${numPnlPct.toFixed(2)}%`})
            </Text>
            {expanded ? (
              <ChevronUp size={16} color="#8896ab" />
            ) : (
              <ChevronDown size={16} color="#8896ab" />
            )}
          </View>
        </View>
      </TouchableOpacity>

      {/* Progressive Disclosure Expandable Detail Tray */}
      {expanded && (
        <View testID={`${testID}-tray`} style={styles.tray}>
          <View style={styles.detailGrid}>
            <View style={styles.detailCol}>
              <Text style={styles.detailLabel}>Maliyet</Text>
              <Text style={styles.detailValue}>{formattedCost}</Text>
            </View>
            <View style={styles.detailCol}>
              <Text style={styles.detailLabel}>Valör Süresi</Text>
              <Text style={styles.detailValue}>T+{valorDays}</Text>
            </View>
            <View style={styles.detailCol}>
              <Text style={styles.detailLabel}>Stopaj Oranı</Text>
              <Text style={styles.detailValue}>{stopaj}</Text>
            </View>
          </View>

          {/* Quick Trade Action Buttons */}
          <View style={styles.actionRow}>
            <TouchableOpacity
              testID={`${testID}-buy-btn`}
              accessibilityRole="button"
              accessibilityLabel={`${item.asset_code} Alış İşlemi`}
              activeOpacity={0.8}
              onPress={() => onBuy?.(item)}
              style={[styles.actionBtn, styles.buyBtn]}
            >
              <Text style={styles.buyBtnText}>Alış</Text>
            </TouchableOpacity>

            <TouchableOpacity
              testID={`${testID}-sell-btn`}
              accessibilityRole="button"
              accessibilityLabel={`${item.asset_code} Satış İşlemi`}
              activeOpacity={0.8}
              onPress={() => onSell?.(item)}
              style={[styles.actionBtn, styles.sellBtn]}
            >
              <Text style={styles.sellBtnText}>Satış</Text>
            </TouchableOpacity>
          </View>
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: '#111827',
    borderWidth: 1,
    borderColor: 'rgba(255, 255, 255, 0.08)',
    borderRadius: 14,
    marginBottom: 10,
    overflow: 'hidden',
  },
  headerButton: {
    padding: 14,
    minHeight: 52, // Exceeds WCAG 44px
  },
  row: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  subRow: {
    marginTop: 6,
  },
  leftMeta: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  ticker: {
    fontSize: 16,
    fontWeight: '700',
    color: '#f8fafc',
    letterSpacing: 0.2,
  },
  badge: {
    backgroundColor: 'rgba(37, 99, 235, 0.15)',
    borderWidth: 1,
    borderColor: 'rgba(37, 99, 235, 0.3)',
    borderRadius: 6,
    paddingHorizontal: 6,
    paddingVertical: 2,
  },
  badgeText: {
    color: '#2563eb',
    fontSize: 10,
    fontWeight: '700',
  },
  totalValue: {
    fontSize: 16,
    fontWeight: '700',
    color: '#f8fafc',
  },
  quantityPrice: {
    fontSize: 13,
    color: '#8896ab',
    fontWeight: '500',
  },
  pnlContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
  },
  pnlText: {
    fontSize: 12,
    fontWeight: '600',
  },
  pnlSuccess: {
    color: '#10b981',
  },
  pnlDanger: {
    color: '#ef4444',
  },
  tray: {
    borderTopWidth: 1,
    borderTopColor: 'rgba(255, 255, 255, 0.06)',
    backgroundColor: 'rgba(13, 19, 31, 0.6)',
    padding: 14,
    paddingTop: 12,
  },
  detailGrid: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 12,
  },
  detailCol: {
    flex: 1,
  },
  detailLabel: {
    fontSize: 11,
    color: '#8896ab',
    marginBottom: 2,
  },
  detailValue: {
    fontSize: 13,
    fontWeight: '600',
    color: '#cbd5e1',
  },
  actionRow: {
    flexDirection: 'row',
    gap: 10,
  },
  actionBtn: {
    flex: 1,
    minHeight: 44, // WCAG 2.5.5 minimum 44px touch target
    borderRadius: 8,
    alignItems: 'center',
    justifyContent: 'center',
  },
  buyBtn: {
    backgroundColor: 'rgba(16, 185, 129, 0.15)',
    borderWidth: 1,
    borderColor: 'rgba(16, 185, 129, 0.4)',
  },
  buyBtnText: {
    color: '#10b981',
    fontWeight: '700',
    fontSize: 13,
  },
  sellBtn: {
    backgroundColor: 'rgba(239, 68, 68, 0.15)',
    borderWidth: 1,
    borderColor: 'rgba(239, 68, 68, 0.4)',
  },
  sellBtnText: {
    color: '#ef4444',
    fontWeight: '700',
    fontSize: 13,
  },
});
