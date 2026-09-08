import React from 'react';

export const useSharedValue = (initial: any) => ({ value: initial });
export const useAnimatedStyle = (fn: any) => fn();
export const withSpring = (to: any) => to;
export const runOnJS = (fn: any) => fn;

export const Animated = {
  View: ({ children, testID, style, ...props }: any) =>
    React.createElement('Animated.View', { testID, style, ...props }, children),
};

export default {
  View: Animated.View,
  useSharedValue,
  useAnimatedStyle,
  withSpring,
  runOnJS,
};
