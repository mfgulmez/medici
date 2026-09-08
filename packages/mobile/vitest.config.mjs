import { defineConfig } from 'vitest/config';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

export default defineConfig({
  define: {
    __DEV__: true,
    'process.env.EXPO_OS': JSON.stringify('ios'),
  },
  resolve: {
    alias: {
      'react-native': path.resolve(__dirname, '__tests__/setup/react-native-mock.tsx'),
      '@shopify/flash-list': path.resolve(__dirname, '__tests__/setup/flash-list-mock.tsx'),
      'react-native-gesture-handler': path.resolve(__dirname, '__tests__/setup/gesture-handler-mock.tsx'),
      'react-native-reanimated': path.resolve(__dirname, '__tests__/setup/reanimated-mock.tsx'),
      'lucide-react-native': path.resolve(__dirname, '__tests__/setup/lucide-mock.tsx'),
      '@react-navigation/native': path.resolve(__dirname, '__tests__/setup/navigation-mock.tsx'),
      '@react-navigation/bottom-tabs': path.resolve(__dirname, '__tests__/setup/navigation-mock.tsx'),
      'expo-local-authentication': path.resolve(__dirname, '__tests__/setup/expo-mock.ts'),
      'expo-secure-store': path.resolve(__dirname, '__tests__/setup/expo-mock.ts'),
    },
  },
  test: {
    environment: 'node',
    include: ['__tests__/**/*.test.{ts,tsx}', 'src/**/*.test.{ts,tsx}'],
    exclude: ['dist/**', 'node_modules/**', '__tests__/setup/**', '__tests__/debug.test.ts'],
  },
});
