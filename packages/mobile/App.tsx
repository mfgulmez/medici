import './global.css';
import React, { useEffect, useState } from 'react';
import {
  SafeAreaView,
  ScrollView,
  StatusBar as RNStatusBar,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';
import { StatusBar } from 'expo-status-bar';
import * as LocalAuthentication from 'expo-local-authentication';
import * as SecureStore from 'expo-secure-store';

export default function App() {
  const [hasBiometrics, setHasBiometrics] = useState<boolean | null>(null);
  const [hasSecureStore, setHasSecureStore] = useState<boolean | null>(null);
  const [authStatus, setAuthStatus] = useState<string>('Ready');

  useEffect(() => {
    async function checkCapabilities() {
      try {
        const biometrics = await LocalAuthentication.hasHardwareAsync();
        setHasBiometrics(biometrics);
      } catch {
        setHasBiometrics(false);
      }

      try {
        const secureStoreAvailable = await SecureStore.isAvailableAsync();
        setHasSecureStore(secureStoreAvailable);
      } catch {
        setHasSecureStore(false);
      }
    }

    checkCapabilities();
  }, []);

  const handleTestBiometrics = async () => {
    try {
      setAuthStatus('Checking biometrics...');
      const isEnrolled = await LocalAuthentication.isEnrolledAsync();
      if (!isEnrolled) {
        setAuthStatus('Biometrics supported (not enrolled in simulator)');
        return;
      }

      const result = await LocalAuthentication.authenticateAsync({
        promptMessage: 'Authenticate to access Medici Mobile',
        fallbackLabel: 'Use PIN',
      });

      if (result.success) {
        setAuthStatus('Authentication successful');
      } else {
        setAuthStatus('Authentication canceled or failed');
      }
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : String(err);
      setAuthStatus(`Status: ${message}`);
    }
  };

  return (
    <SafeAreaView className="flex-1 bg-bg-app" style={styles.container}>
      <StatusBar style="light" backgroundColor="#0a0e17" />
      <ScrollView
        contentContainerStyle={styles.scrollContent}
        className="flex-grow px-5 py-6"
      >
        {/* Header */}
        <View className="mb-6 flex-row items-center justify-between">
          <View>
            <Text className="text-2xl font-bold tracking-tight text-text-main">
              Medici
            </Text>
            <Text className="text-sm font-medium text-text-muted">
              Mobile Native Foundation
            </Text>
          </View>
          <View className="rounded-full border border-success-border bg-success-muted px-3 py-1">
            <Text className="text-xs font-semibold text-success">
              Expo SDK 53
            </Text>
          </View>
        </View>

        {/* Design Token Invariance Card */}
        <View className="mb-4 rounded-xl border border-border-card bg-surface-card p-4">
          <View className="mb-2 flex-row items-center justify-between">
            <Text className="text-base font-semibold text-text-main">
              Design Token Invariance
            </Text>
            <View className="rounded bg-primary-muted px-2 py-0.5">
              <Text className="text-xs font-medium text-primary">
                NativeWind 4
              </Text>
            </View>
          </View>
          <Text className="mb-4 text-xs leading-5 text-text-secondary">
            Synchronized dark-first palette from src/index.css ensuring visual
            parity across web and native mobile clients.
          </Text>

          {/* Color Palettes Grid */}
          <View className="flex-row flex-wrap gap-2">
            <View className="rounded-md border border-border-subtle bg-surface-elevated px-2.5 py-1.5">
              <Text className="text-xs font-medium text-text-main">
                Bg App: #0a0e17
              </Text>
            </View>
            <View className="rounded-md border border-border-subtle bg-primary px-2.5 py-1.5">
              <Text className="text-xs font-medium text-text-main">
                Primary: #2563eb
              </Text>
            </View>
            <View className="rounded-md border border-border-subtle bg-accent-blue px-2.5 py-1.5">
              <Text className="text-xs font-medium text-text-main">
                Accent Blue
              </Text>
            </View>
            <View className="rounded-md border border-border-subtle bg-accent-purple px-2.5 py-1.5">
              <Text className="text-xs font-medium text-text-main">
                Accent Purple
              </Text>
            </View>
          </View>
        </View>

        {/* Security & Biometrics Card */}
        <View className="mb-4 rounded-xl border border-border-card bg-surface-card p-4">
          <Text className="mb-3 text-base font-semibold text-text-main">
            Hardware & Security Gateways
          </Text>

          <View className="mb-3 space-y-2">
            <View className="flex-row items-center justify-between py-1 border-b border-border-subtle">
              <Text className="text-xs text-text-secondary">
                Biometric Authentication
              </Text>
              <Text
                className={`text-xs font-semibold ${
                  hasBiometrics === false ? 'text-text-muted' : 'text-success'
                }`}
              >
                {hasBiometrics === null
                  ? 'Checking...'
                  : hasBiometrics
                  ? 'Hardware Present'
                  : 'Hardware Absent / Mock'}
              </Text>
            </View>

            <View className="flex-row items-center justify-between py-1 border-b border-border-subtle">
              <Text className="text-xs text-text-secondary">
                Secure Session Storage
              </Text>
              <Text
                className={`text-xs font-semibold ${
                  hasSecureStore === false ? 'text-text-muted' : 'text-success'
                }`}
              >
                {hasSecureStore === null
                  ? 'Checking...'
                  : hasSecureStore
                  ? 'SecureStore Ready'
                  : 'Unavailable'}
              </Text>
            </View>
          </View>

          <TouchableOpacity
            onPress={handleTestBiometrics}
            activeOpacity={0.8}
            className="rounded-lg bg-primary py-2.5 items-center justify-center mt-2"
          >
            <Text className="text-sm font-semibold text-text-main">
              Verify Biometrics
            </Text>
          </TouchableOpacity>

          <Text className="mt-2 text-center text-xs text-text-muted">
            {authStatus}
          </Text>
        </View>

        {/* Supported Asset Classes */}
        <View className="rounded-xl border border-border-card bg-surface-card p-4">
          <Text className="mb-2 text-base font-semibold text-text-main">
            Supported Markets & Assets
          </Text>
          <View className="flex-row gap-2 mt-1">
            <View className="rounded bg-info-muted px-2 py-1">
              <Text className="text-xs font-semibold text-info">BIST</Text>
            </View>
            <View className="rounded bg-success-muted px-2 py-1">
              <Text className="text-xs font-semibold text-success">TEFAS</Text>
            </View>
            <View className="rounded bg-warning-muted px-2 py-1">
              <Text className="text-xs font-semibold text-warning">FOREX</Text>
            </View>
            <View className="rounded bg-danger-muted px-2 py-1">
              <Text className="text-xs font-semibold text-danger">CRYPTO</Text>
            </View>
          </View>
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#0a0e17',
    paddingTop: RNStatusBar.currentHeight || 0,
  },
  scrollContent: {
    paddingBottom: 32,
  },
});
