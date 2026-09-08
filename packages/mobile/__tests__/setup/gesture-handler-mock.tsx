import React from 'react';

export const Gesture = {
  Pan: () => {
    const pan = {
      enabled: () => pan,
      onUpdate: () => pan,
      onEnd: () => pan,
    };
    return pan;
  },
};

export const GestureDetector = ({ children }: any) => children;
export const GestureHandlerRootView = ({ children }: any) => children;

export default {
  Gesture,
  GestureDetector,
  GestureHandlerRootView,
};
