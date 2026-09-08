import React, { useState } from 'react';
import {
  Modal,
  View,
  Text,
  TextInput,
  TouchableOpacity,
  StyleSheet,
  KeyboardAvoidingView,
  Platform,
} from 'react-native';
import { X } from 'lucide-react-native';
import { SlideToConfirm } from '../ui/SlideToConfirm';

export interface QuickTradeModalProps {
  visible: boolean;
  onClose: () => void;
  initialAsset?: string;
  initialAction?: 'BUY' | 'SELL';
  onExecute?: (order: {
    assetCode: string;
    action: 'BUY' | 'SELL';
    quantity: number;
    price: number;
  }) => Promise<void> | void;
}

export function QuickTradeModal({
  visible,
  onClose,
  initialAsset = 'THYAO',
  initialAction = 'BUY',
  onExecute,
}: QuickTradeModalProps) {
  const [assetCode, setAssetCode] = useState(initialAsset);
  const [action, setAction] = useState<'BUY' | 'SELL'>(initialAction);
  const [quantity, setQuantity] = useState('10');
  const [price, setPrice] = useState('310.50');
  const [isExecuting, setIsExecuting] = useState(false);

  const handleConfirm = async () => {
    setIsExecuting(true);
    try {
      if (onExecute) {
        await onExecute({
          assetCode,
          action,
          quantity: parseFloat(quantity) || 0,
          price: parseFloat(price) || 0,
        });
      }
      setTimeout(() => {
        setIsExecuting(false);
        onClose();
      }, 500);
    } catch {
      setIsExecuting(false);
    }
  };

  return (
    <Modal
      visible={visible}
      transparent
      animationType="slide"
      onRequestClose={onClose}
    >
      <KeyboardAvoidingView
        behavior={Platform.OS === 'ios' ? 'padding' : undefined}
        style={styles.overlay}
      >
        <TouchableOpacity
          activeOpacity={1}
          onPress={onClose}
          style={styles.backdrop}
        />

        <View testID="quick-trade-modal" style={styles.sheet}>
          {/* Header */}
          <View style={styles.header}>
            <Text style={styles.title}>Hızlı Emir Girişi</Text>
            <TouchableOpacity
              accessibilityRole="button"
              accessibilityLabel="Kapat"
              onPress={onClose}
              style={styles.closeBtn}
            >
              <X size={20} color="#8896ab" />
            </TouchableOpacity>
          </View>

          {/* Action Toggle (Alış / Satış) */}
          <View style={styles.toggleRow}>
            <TouchableOpacity
              accessibilityRole="button"
              accessibilityLabel="Alış Emri Seç"
              activeOpacity={0.8}
              onPress={() => setAction('BUY')}
              style={[
                styles.toggleBtn,
                action === 'BUY' ? styles.buyActive : styles.toggleInactive,
              ]}
            >
              <Text
                style={[
                  styles.toggleText,
                  action === 'BUY' ? styles.buyActiveText : styles.textMuted,
                ]}
              >
                Alış (BUY)
              </Text>
            </TouchableOpacity>

            <TouchableOpacity
              accessibilityRole="button"
              accessibilityLabel="Satış Emri Seç"
              activeOpacity={0.8}
              onPress={() => setAction('SELL')}
              style={[
                styles.toggleBtn,
                action === 'SELL' ? styles.sellActive : styles.toggleInactive,
              ]}
            >
              <Text
                style={[
                  styles.toggleText,
                  action === 'SELL' ? styles.sellActiveText : styles.textMuted,
                ]}
              >
                Satış (SELL)
              </Text>
            </TouchableOpacity>
          </View>

          {/* Asset Ticker Input */}
          <View style={styles.inputGroup}>
            <Text style={styles.inputLabel}>Varlık Kodu</Text>
            <TextInput
              value={assetCode}
              onChangeText={setAssetCode}
              placeholder="Örn: THYAO, TI2, BTC"
              placeholderTextColor="#4b5563"
              style={styles.input}
              autoCapitalize="characters"
            />
          </View>

          {/* Quantity & Price Grid */}
          <View style={styles.gridRow}>
            <View style={styles.gridCol}>
              <Text style={styles.inputLabel}>Adet (Lot)</Text>
              <TextInput
                value={quantity}
                onChangeText={setQuantity}
                keyboardType="numeric"
                style={styles.input}
              />
            </View>
            <View style={styles.gridCol}>
              <Text style={styles.inputLabel}>Birim Fiyat (₺)</Text>
              <TextInput
                value={price}
                onChangeText={setPrice}
                keyboardType="numeric"
                style={styles.input}
              />
            </View>
          </View>

          {/* Estimated Total */}
          <View style={styles.estRow}>
            <Text style={styles.estLabel}>Tahmini Tutar:</Text>
            <Text style={styles.estValue}>
              ₺{((parseFloat(quantity) || 0) * (parseFloat(price) || 0)).toLocaleString('tr-TR', {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2,
              })}
            </Text>
          </View>

          {/* Safety Slide To Confirm */}
          <View style={styles.slideContainer}>
            <SlideToConfirm
              testID="modal-slide-to-confirm"
              label={
                action === 'BUY'
                  ? 'Alış Emrini İletmek İçin Kaydırın'
                  : 'Satış Emrini İletmek İçin Kaydırın'
              }
              confirmLabel="Emir İletildi!"
              variant={action === 'BUY' ? 'primary' : 'danger'}
              isLoading={isExecuting}
              onConfirm={handleConfirm}
            />
          </View>
        </View>
      </KeyboardAvoidingView>
    </Modal>
  );
}

const styles = StyleSheet.create({
  overlay: {
    flex: 1,
    justifyContent: 'flex-end',
  },
  backdrop: {
    ...StyleSheet.absoluteFillObject,
    backgroundColor: 'rgba(0, 0, 0, 0.75)',
  },
  sheet: {
    backgroundColor: '#0d131f',
    borderTopLeftRadius: 24,
    borderTopRightRadius: 24,
    borderWidth: 1,
    borderColor: 'rgba(255, 255, 255, 0.1)',
    padding: 20,
    paddingBottom: 36,
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 16,
  },
  title: {
    fontSize: 18,
    fontWeight: '700',
    color: '#f8fafc',
  },
  closeBtn: {
    width: 44,
    height: 44,
    alignItems: 'center',
    justifyContent: 'center',
  },
  toggleRow: {
    flexDirection: 'row',
    gap: 10,
    marginBottom: 16,
  },
  toggleBtn: {
    flex: 1,
    height: 44, // WCAG 2.5.5 minimum 44px
    borderRadius: 10,
    alignItems: 'center',
    justifyContent: 'center',
    borderWidth: 1,
  },
  toggleInactive: {
    backgroundColor: 'rgba(255, 255, 255, 0.04)',
    borderColor: 'rgba(255, 255, 255, 0.08)',
  },
  buyActive: {
    backgroundColor: 'rgba(16, 185, 129, 0.15)',
    borderColor: '#10b981',
  },
  sellActive: {
    backgroundColor: 'rgba(239, 68, 68, 0.15)',
    borderColor: '#ef4444',
  },
  toggleText: {
    fontSize: 14,
    fontWeight: '700',
  },
  buyActiveText: {
    color: '#10b981',
  },
  sellActiveText: {
    color: '#ef4444',
  },
  textMuted: {
    color: '#8896ab',
  },
  inputGroup: {
    marginBottom: 14,
  },
  inputLabel: {
    fontSize: 12,
    fontWeight: '600',
    color: '#cbd5e1',
    marginBottom: 6,
  },
  input: {
    height: 48,
    backgroundColor: '#111827',
    borderWidth: 1,
    borderColor: 'rgba(255, 255, 255, 0.1)',
    borderRadius: 10,
    paddingHorizontal: 12,
    color: '#f8fafc',
    fontSize: 15,
  },
  gridRow: {
    flexDirection: 'row',
    gap: 12,
    marginBottom: 14,
  },
  gridCol: {
    flex: 1,
  },
  estRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: 10,
    borderTopWidth: 1,
    borderTopColor: 'rgba(255, 255, 255, 0.06)',
    marginBottom: 16,
  },
  estLabel: {
    fontSize: 13,
    color: '#8896ab',
  },
  estValue: {
    fontSize: 16,
    fontWeight: '700',
    color: '#f8fafc',
  },
  slideContainer: {
    marginTop: 4,
  },
});
