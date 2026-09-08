import React from 'react';
import { TouchableOpacity, StyleSheet, View } from 'react-native';
import { Plus } from 'lucide-react-native';

export interface TradeFABProps {
  onPress: () => void;
  testID?: string;
  accessibilityLabel?: string;
}

export function TradeFAB({
  onPress,
  testID = 'bottom-tab-fab',
  accessibilityLabel = 'Hızlı İşlem — Hızlı Emir İletimi (Quick Log Trade)',
}: TradeFABProps) {
  return (
    <View style={styles.fabWrapper} pointerEvents="box-none">
      <TouchableOpacity
        testID={testID}
        accessibilityRole="button"
        accessibilityLabel={accessibilityLabel}
        activeOpacity={0.85}
        onPress={onPress}
        style={styles.fabButton}
      >
        <Plus size={28} color="#ffffff" strokeWidth={2.5} />
      </TouchableOpacity>
    </View>
  );
}

const styles = StyleSheet.create({
  fabWrapper: {
    position: 'relative',
    top: -18,
    alignItems: 'center',
    justifyContent: 'center',
    zIndex: 50,
  },
  fabButton: {
    width: 56,
    height: 56,
    minWidth: 44, // WCAG 2.5.5 compliant
    minHeight: 44,
    borderRadius: 28,
    backgroundColor: '#2563eb', // Primary brand token
    alignItems: 'center',
    justifyContent: 'center',
    elevation: 8,
    shadowColor: '#2563eb',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.45,
    shadowRadius: 10,
    borderWidth: 3,
    borderColor: '#0a0e17', // Match bottom bar bg to create floating cut-out effect
  },
});
