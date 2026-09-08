import './global.css';
import React, { useState } from 'react';
import { StyleSheet, View } from 'react-native';
import { StatusBar } from 'expo-status-bar';
import { GestureHandlerRootView } from 'react-native-gesture-handler';
import { SafeAreaProvider } from 'react-native-safe-area-context';
import { NavigationContainer, DarkTheme } from '@react-navigation/native';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { BottomTabNavigator } from './src/navigation/BottomTabNavigator';
import { QuickTradeModal } from './src/components/modals/QuickTradeModal';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      staleTime: 30000,
    },
  },
});

const mediciNavTheme = {
  ...DarkTheme,
  colors: {
    ...DarkTheme.colors,
    background: '#0a0e17',
    card: '#0a0e17',
    text: '#f8fafc',
    border: 'rgba(255, 255, 255, 0.08)',
    primary: '#2563eb',
  },
};

export default function App() {
  const [quickTradeVisible, setQuickTradeVisible] = useState(false);

  return (
    <GestureHandlerRootView style={styles.root}>
      <SafeAreaProvider>
        <QueryClientProvider client={queryClient}>
          <StatusBar style="light" backgroundColor="#0a0e17" />
          <NavigationContainer theme={mediciNavTheme}>
            <View style={styles.container}>
              <BottomTabNavigator
                onQuickTradePress={() => setQuickTradeVisible(true)}
              />

              <QuickTradeModal
                visible={quickTradeVisible}
                onClose={() => setQuickTradeVisible(false)}
                initialAsset="THYAO"
                initialAction="BUY"
              />
            </View>
          </NavigationContainer>
        </QueryClientProvider>
      </SafeAreaProvider>
    </GestureHandlerRootView>
  );
}

const styles = StyleSheet.create({
  root: {
    flex: 1,
  },
  container: {
    flex: 1,
    backgroundColor: '#0a0e17',
  },
});
