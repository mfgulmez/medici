import React from 'react';
import { describe, it, expect, vi } from 'vitest';
import ReactTestRenderer, { act } from 'react-test-renderer';
import { CustomBottomTabBar } from '../src/navigation/BottomTabNavigator';

vi.mock('react-native-safe-area-context', () => ({
  useSafeAreaInsets: () => ({ top: 0, bottom: 20, left: 0, right: 0 }),
}));

describe('BottomTabNavigator & CustomBottomTabBar', () => {
  const mockNavigation = {
    emit: vi.fn().mockReturnValue({ defaultPrevented: false }),
    navigate: vi.fn(),
  };

  const mockState = {
    index: 0,
    routes: [
      { key: 'port-1', name: 'Portfolio' },
      { key: 'sig-2', name: 'Signals' },
      { key: 'mkt-3', name: 'Market' },
      { key: 'bt-4', name: 'Backtest' },
      { key: 'menu-5', name: 'Menu' },
    ],
  };

  const mockDescriptors = {
    'port-1': { options: { tabBarAccessibilityLabel: 'Portföy' } },
    'sig-2': { options: { tabBarAccessibilityLabel: 'Sinyaller' } },
    'mkt-3': { options: { tabBarAccessibilityLabel: 'Piyasa' } },
    'bt-4': { options: { tabBarAccessibilityLabel: 'Backtest' } },
    'menu-5': { options: { tabBarAccessibilityLabel: 'Menü' } },
  };

  it('renders all 5 ergonomic tabs with correct Turkish labels', () => {
    let tree: any;
    act(() => {
      tree = ReactTestRenderer.create(
        React.createElement(CustomBottomTabBar, {
          state: mockState as any,
          descriptors: mockDescriptors as any,
          navigation: mockNavigation as any,
          insets: { top: 0, bottom: 20, left: 0, right: 0 },
        })
      );
    });

    const json = JSON.stringify(tree.toJSON());
    expect(json).toContain('Portföy');
    expect(json).toContain('Sinyaller');
    expect(json).toContain('Piyasa');
    expect(json).toContain('Backtest');
    expect(json).toContain('Menü');

    expect(tree.root.findByProps({ testID: 'tab-portfolio' })).toBeTruthy();
    expect(tree.root.findByProps({ testID: 'tab-signals' })).toBeTruthy();
    expect(tree.root.findByProps({ testID: 'tab-market' })).toBeTruthy();
    expect(tree.root.findByProps({ testID: 'tab-backtest' })).toBeTruthy();
    expect(tree.root.findByProps({ testID: 'tab-menu' })).toBeTruthy();
  });

  it('renders center Trade FAB in thumb zone and triggers quick trade action on press', () => {
    const onQuickTradePress = vi.fn();
    let tree: any;
    act(() => {
      tree = ReactTestRenderer.create(
        React.createElement(CustomBottomTabBar, {
          state: mockState as any,
          descriptors: mockDescriptors as any,
          navigation: mockNavigation as any,
          insets: { top: 0, bottom: 20, left: 0, right: 0 },
          onQuickTradePress,
        })
      );
    });

    const fab = tree.root.findByProps({ testID: 'bottom-tab-fab' });
    expect(fab).toBeTruthy();

    act(() => {
      fab.props.onPress();
    });
    expect(onQuickTradePress).toHaveBeenCalledTimes(1);
  });

  it('navigates to selected route when inactive tab is pressed', () => {
    let tree: any;
    act(() => {
      tree = ReactTestRenderer.create(
        React.createElement(CustomBottomTabBar, {
          state: mockState as any,
          descriptors: mockDescriptors as any,
          navigation: mockNavigation as any,
          insets: { top: 0, bottom: 20, left: 0, right: 0 },
        })
      );
    });

    const signalsTab = tree.root.findByProps({ testID: 'tab-signals' });
    act(() => {
      signalsTab.props.onPress();
    });

    expect(mockNavigation.emit).toHaveBeenCalledWith(
      expect.objectContaining({
        type: 'tabPress',
        target: 'sig-2',
      })
    );
    expect(mockNavigation.navigate).toHaveBeenCalledWith('Signals');
  });
});
