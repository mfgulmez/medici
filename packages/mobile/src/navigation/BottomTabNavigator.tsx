import React from 'react';
import { View, Text, TouchableOpacity, StyleSheet } from 'react-native';
import { createBottomTabNavigator, type BottomTabBarProps } from '@react-navigation/bottom-tabs';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { PieChart, Zap, BarChart2, FlaskConical, Menu as MenuIcon, type LucideIcon } from 'lucide-react-native';
import { PortfolioScreen } from '../screens/PortfolioScreen';
import { SignalsScreen } from '../screens/SignalsScreen';
import { MarketScreen } from '../screens/MarketScreen';
import { BacktestScreen } from '../screens/BacktestScreen';
import { MenuScreen } from '../screens/MenuScreen';
import { TradeFAB } from '../components/ui/TradeFAB';

export type BottomTabParamList = {
  Portfolio: undefined;
  Signals: undefined;
  Market: undefined;
  Backtest: undefined;
  Menu: undefined;
};

const Tab = createBottomTabNavigator<BottomTabParamList>();

export interface CustomTabBarProps extends BottomTabBarProps {
  onQuickTradePress?: () => void;
}

export function CustomBottomTabBar({
  state,
  descriptors,
  navigation,
  onQuickTradePress,
}: CustomTabBarProps) {
  const insets = useSafeAreaInsets();
  const bottomPadding = Math.max(insets.bottom, 12);

  const icons: Record<string, LucideIcon> = {
    Portfolio: PieChart,
    Signals: Zap,
    Market: BarChart2,
    Backtest: FlaskConical,
    Menu: MenuIcon,
  };

  const labels: Record<string, string> = {
    Portfolio: 'Portföy',
    Signals: 'Sinyaller',
    Market: 'Piyasa',
    Backtest: 'Backtest',
    Menu: 'Menü',
  };

  // Render first 2 tabs, then center TradeFAB, then remaining 3 tabs
  const firstHalf = state.routes.slice(0, 2);
  const secondHalf = state.routes.slice(2);

  const renderTabButton = (route: BottomTabBarProps['state']['routes'][number]) => {
    const routeIndex = state.routes.indexOf(route);
    const isFocused = state.index === routeIndex;
    const { options } = descriptors[route.key];

    const Icon = icons[route.name] || PieChart;
    const label = labels[route.name] || route.name;

    const onPress = () => {
      const event = navigation.emit({
        type: 'tabPress',
        target: route.key,
        canPreventDefault: true,
      });

      if (!isFocused && !event.defaultPrevented) {
        navigation.navigate(route.name);
      }
    };

    return (
      <TouchableOpacity
        key={route.key}
        testID={`tab-${route.name.toLowerCase()}`}
        accessibilityRole="button"
        accessibilityState={{ selected: isFocused }}
        accessibilityLabel={options.tabBarAccessibilityLabel || label}
        onPress={onPress}
        style={styles.tabButton}
        activeOpacity={0.7}
      >
        <Icon size={20} color={isFocused ? '#2563eb' : '#8896ab'} />
        <Text
          style={[
            styles.tabLabel,
            isFocused ? styles.tabLabelActive : styles.tabLabelInactive,
          ]}
          numberOfLines={1}
        >
          {label}
        </Text>
      </TouchableOpacity>
    );
  };

  return (
    <View
      testID="bottom-tab-bar"
      style={[
        styles.tabBarContainer,
        { paddingBottom: bottomPadding },
      ]}
    >
      {/* Left 2 tabs: Portföy, Sinyaller */}
      <View style={styles.tabGroup}>
        {firstHalf.map((route) => renderTabButton(route))}
      </View>

      {/* Center Action: TradeFAB */}
      <TradeFAB
        onPress={() => onQuickTradePress?.()}
        testID="bottom-tab-fab"
      />

      {/* Right 3 tabs: Piyasa, Backtest, Menü */}
      <View style={styles.tabGroup}>
        {secondHalf.map((route) => renderTabButton(route))}
      </View>
    </View>
  );
}

export function BottomTabNavigator({
  onQuickTradePress,
}: {
  onQuickTradePress?: () => void;
}) {
  return (
    <Tab.Navigator
      tabBar={(props) => (
        <CustomBottomTabBar {...props} onQuickTradePress={onQuickTradePress} />
      )}
      screenOptions={{
        headerStyle: {
          backgroundColor: '#0a0e17',
          borderBottomWidth: 1,
          borderBottomColor: 'rgba(255, 255, 255, 0.08)',
        },
        headerTitleStyle: {
          color: '#f8fafc',
          fontWeight: '700',
          fontSize: 18,
        },
        headerShadowVisible: false,
      }}
    >
      <Tab.Screen
        name="Portfolio"
        component={PortfolioScreen}
        options={{ title: 'Portföy' }}
      />
      <Tab.Screen
        name="Signals"
        component={SignalsScreen}
        options={{ title: 'Sinyaller' }}
      />
      <Tab.Screen
        name="Market"
        component={MarketScreen}
        options={{ title: 'Piyasa' }}
      />
      <Tab.Screen
        name="Backtest"
        component={BacktestScreen}
        options={{ title: 'Backtest' }}
      />
      <Tab.Screen
        name="Menu"
        component={MenuScreen}
        options={{ title: 'Menü' }}
      />
    </Tab.Navigator>
  );
}

const styles = StyleSheet.create({
  tabBarContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    backgroundColor: 'rgba(10, 14, 23, 0.95)',
    borderTopWidth: 1,
    borderTopColor: 'rgba(255, 255, 255, 0.08)',
    paddingHorizontal: 6,
    paddingTop: 8,
    minHeight: 64,
  },
  tabGroup: {
    flex: 1,
    flexDirection: 'row',
    justifyContent: 'space-around',
    alignItems: 'center',
  },
  tabButton: {
    flex: 1,
    minWidth: 44, // WCAG 2.5.5 minimum 44x44px
    minHeight: 44,
    alignItems: 'center',
    justifyContent: 'center',
    gap: 3,
    paddingVertical: 2,
  },
  tabLabel: {
    fontSize: 10,
    fontWeight: '600',
  },
  tabLabelActive: {
    color: '#2563eb',
    fontWeight: '700',
  },
  tabLabelInactive: {
    color: '#8896ab',
  },
});
