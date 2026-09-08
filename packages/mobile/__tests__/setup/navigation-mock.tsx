import React from 'react';

export const createBottomTabNavigator = () => {
  return {
    Navigator: ({ children, tabBar, ...props }: any) => {
      const routes = React.Children.toArray(children).map((child: any) => ({
        key: child.props.name,
        name: child.props.name,
      }));
      const state = {
        index: 0,
        routes,
      };
      const descriptors = routes.reduce((acc: any, r: any) => {
        acc[r.key] = { options: { tabBarAccessibilityLabel: r.name } };
        return acc;
      }, {});
      const navigation = {
        navigate: () => {},
        emit: () => ({ defaultPrevented: false }),
      };

      return React.createElement(
        'TabNavigator',
        props,
        tabBar ? tabBar({ state, descriptors, navigation }) : children
      );
    },
    Screen: ({ component, ...props }: any) => React.createElement(component || 'Screen', props),
  };
};

export const NavigationContainer = ({ children }: any) => children;
export const DarkTheme = {
  dark: true,
  colors: {
    primary: '#2563eb',
    background: '#0a0e17',
    card: '#0a0e17',
    text: '#f8fafc',
    border: 'rgba(255, 255, 255, 0.08)',
    notification: '#ef4444',
  },
};
export const DefaultTheme = DarkTheme;
export const useNavigation = () => ({ navigate: () => {}, goBack: () => {} });
export const useRoute = () => ({ params: {} });
export const useIsFocused = () => true;

export default {
  createBottomTabNavigator,
  NavigationContainer,
  DarkTheme,
  DefaultTheme,
  useNavigation,
  useRoute,
  useIsFocused,
};
