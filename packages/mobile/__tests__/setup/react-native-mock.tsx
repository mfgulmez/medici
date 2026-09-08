import React from 'react';

function createComponent(name: string) {
  const Component = ({ children, testID, ...props }: any) => {
    return React.createElement(name, { testID, ...props }, children);
  };
  Component.displayName = name;
  return Component;
}

export const View = createComponent('View');
export const Text = createComponent('Text');
export const ScrollView = createComponent('ScrollView');
export const KeyboardAvoidingView = createComponent('KeyboardAvoidingView');
export const ActivityIndicator = createComponent('ActivityIndicator');
export const RefreshControl = createComponent('RefreshControl');
export const SafeAreaView = createComponent('SafeAreaView');

export const TouchableOpacity = ({ children, testID, onPress, ...props }: any) => {
  return React.createElement(
    'TouchableOpacity',
    {
      testID,
      onPress,
      onClick: onPress,
      accessibilityRole: 'button',
      ...props,
    },
    children
  );
};

export const Pressable = TouchableOpacity;

export const TextInput = ({ value, onChangeText, testID, placeholder, ...props }: any) => {
  return React.createElement('TextInput', {
    testID,
    value,
    placeholder,
    onChangeText,
    ...props,
  });
};

export const Modal = ({ visible, children, testID, ...props }: any) => {
  if (!visible) return null;
  return React.createElement('Modal', { testID: testID || 'modal', ...props }, children);
};

export const FlatList = ({
  data,
  renderItem,
  ListEmptyComponent,
  ListHeaderComponent,
  testID,
  refreshControl,
  ...props
}: any) => {
  const header = typeof ListHeaderComponent === 'function' ? ListHeaderComponent() : ListHeaderComponent;
  const empty = typeof ListEmptyComponent === 'function' ? ListEmptyComponent() : ListEmptyComponent;

  return React.createElement(
    'FlatList',
    { testID, ...props },
    header,
    data && data.length > 0
      ? data.map((item: any, index: number) =>
          React.createElement(React.Fragment, { key: item.id || item.asset_code || index }, renderItem({ item, index }))
        )
      : empty
  );
};

export const StyleSheet = {
  create: <T extends Record<string, any>>(styles: T): T => styles,
  absoluteFillObject: { position: 'absolute', top: 0, left: 0, right: 0, bottom: 0 },
  flatten: (style: any) => (Array.isArray(style) ? Object.assign({}, ...style) : style || {}),
  hairlineWidth: 1,
};

export const Platform = {
  OS: 'ios',
  select: (obj: any) => obj.ios || obj.default,
};

export const Dimensions = {
  get: () => ({ width: 375, height: 812 }),
  addEventListener: () => ({ remove: () => {} }),
};

export const I18nManager = {
  isRTL: false,
  doLeftAndRightSwapInRTL: false,
  allowRTL: () => {},
  forceRTL: () => {},
  swapLeftAndRightInRTL: () => {},
  getConstants: () => ({ isRTL: false, doLeftAndRightSwapInRTL: false }),
};

export const BackHandler = {
  addEventListener: () => ({ remove: () => {} }),
  removeEventListener: () => {},
  exitApp: () => {},
};

export const Linking = {
  openURL: async () => {},
  canOpenURL: async () => true,
  addEventListener: () => ({ remove: () => {} }),
  getInitialURL: async () => null,
};

export const Appearance = {
  getColorScheme: () => 'dark',
  addChangeListener: () => ({ remove: () => {} }),
};

export const PixelRatio = {
  get: () => 2,
  getFontScale: () => 1,
  roundToNearestPixel: (n: number) => n,
};

export const StatusBar = {
  currentHeight: 24,
  setBarStyle: () => {},
};

export const AppState = {
  currentState: 'active',
  addEventListener: () => ({ remove: () => {} }),
};

export const InteractionManager = {
  runAfterInteractions: (cb: any) => {
    if (cb) cb();
    return { cancel: () => {} };
  },
};

export const Animated = {
  View: createComponent('Animated.View'),
  Text: createComponent('Animated.Text'),
  Value: class {
    value: number;
    constructor(v: number) {
      this.value = v;
    }
    setValue(v: number) {
      this.value = v;
    }
    interpolate() {
      return this;
    }
  },
  timing: () => ({ start: (cb?: () => void) => cb && cb() }),
  spring: () => ({ start: (cb?: () => void) => cb && cb() }),
};

export default {
  View,
  Text,
  ScrollView,
  KeyboardAvoidingView,
  ActivityIndicator,
  RefreshControl,
  SafeAreaView,
  TouchableOpacity,
  Pressable,
  TextInput,
  Modal,
  FlatList,
  StyleSheet,
  Platform,
  Dimensions,
  I18nManager,
  BackHandler,
  Linking,
  Appearance,
  PixelRatio,
  StatusBar,
  AppState,
  InteractionManager,
  Animated,
};
