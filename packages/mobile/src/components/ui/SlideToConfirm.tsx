import React, { useState, useCallback } from 'react';
import { View, Text, StyleSheet, LayoutChangeEvent } from 'react-native';
import { GestureDetector, Gesture } from 'react-native-gesture-handler';
import Animated, {
  useSharedValue,
  useAnimatedStyle,
  withSpring,
  runOnJS,
} from 'react-native-reanimated';
import { ChevronRight, Check, AlertTriangle } from 'lucide-react-native';

export interface SlideToConfirmProps {
  onConfirm: () => Promise<void> | void;
  isLoading?: boolean;
  label?: string;
  confirmLabel?: string;
  variant?: 'danger' | 'warning' | 'primary';
  testID?: string;
}

const THUMB_SIZE = 48;
const CONTAINER_HEIGHT = 56;
const PADDING = 4;

export function SlideToConfirm({
  onConfirm,
  isLoading = false,
  label = 'Onaylamak İçin Sağa Kaydırın',
  confirmLabel = 'Onaylandı!',
  variant = 'danger',
  testID = 'slide-to-confirm',
}: SlideToConfirmProps) {
  const [containerWidth, setContainerWidth] = useState(300);
  const [confirmed, setConfirmed] = useState(false);
  const translateX = useSharedValue(0);

  const variantStyles = {
    danger: {
      border: 'rgba(239, 68, 68, 0.4)',
      bg: 'rgba(239, 68, 68, 0.12)',
      track: 'rgba(239, 68, 68, 0.25)',
      thumb: '#ef4444',
      text: '#ef4444',
    },
    warning: {
      border: 'rgba(245, 158, 11, 0.4)',
      bg: 'rgba(245, 158, 11, 0.12)',
      track: 'rgba(245, 158, 11, 0.25)',
      thumb: '#f59e0b',
      text: '#f59e0b',
    },
    primary: {
      border: 'rgba(37, 99, 235, 0.4)',
      bg: 'rgba(37, 99, 235, 0.12)',
      track: 'rgba(37, 99, 235, 0.25)',
      thumb: '#2563eb',
      text: '#2563eb',
    },
  }[variant];

  const handleLayout = (e: LayoutChangeEvent) => {
    const width = e.nativeEvent.layout.width;
    if (width > 0) {
      setContainerWidth(width);
    }
  };

  const triggerConfirm = useCallback(async () => {
    setConfirmed(true);
    try {
      await onConfirm();
    } catch {
      setConfirmed(false);
      translateX.value = withSpring(0);
    }
  }, [onConfirm, translateX]);

  const maxSlide = Math.max(0, containerWidth - THUMB_SIZE - PADDING * 2);

  const panGesture = Gesture.Pan()
    .enabled(!confirmed && !isLoading)
    .onUpdate((event) => {
      'worklet';
      const pos = Math.max(0, Math.min(event.translationX, maxSlide));
      translateX.value = pos;
    })
    .onEnd(() => {
      'worklet';
      if (translateX.value >= maxSlide * 0.8) {
        translateX.value = withSpring(maxSlide, { damping: 15 });
        runOnJS(triggerConfirm)();
      } else {
        translateX.value = withSpring(0, { damping: 15 });
      }
    });

  const animatedThumbStyle = useAnimatedStyle(() => ({
    transform: [{ translateX: translateX.value }],
  }));

  const animatedTrackStyle = useAnimatedStyle(() => ({
    width: translateX.value + THUMB_SIZE + PADDING,
  }));

  return (
    <View
      testID={testID}
      onLayout={handleLayout}
      style={[
        styles.container,
        {
          borderColor: variantStyles.border,
          backgroundColor: variantStyles.bg,
        },
      ]}
    >
      {/* Animated Track Fill */}
      <Animated.View
        style={[
          styles.track,
          { backgroundColor: variantStyles.track },
          animatedTrackStyle,
        ]}
      />

      {/* Instruction text in center */}
      <View style={styles.labelContainer} pointerEvents="none">
        <Text
          style={[styles.labelText, { color: variantStyles.text }]}
          numberOfLines={1}
        >
          {confirmed ? confirmLabel : isLoading ? 'İşleniyor...' : label}
        </Text>
      </View>

      {/* Draggable Thumb */}
      <GestureDetector gesture={panGesture}>
        <Animated.View
          testID={`${testID}-thumb`}
          style={[
            styles.thumb,
            { backgroundColor: variantStyles.thumb },
            animatedThumbStyle,
          ]}
        >
          {confirmed ? (
            <Check size={24} color="#ffffff" strokeWidth={3} />
          ) : variant === 'danger' ? (
            <AlertTriangle size={20} color="#ffffff" strokeWidth={2.5} />
          ) : (
            <ChevronRight size={24} color="#ffffff" strokeWidth={3} />
          )}
        </Animated.View>
      </GestureDetector>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    height: CONTAINER_HEIGHT,
    borderRadius: 16,
    borderWidth: 1,
    overflow: 'hidden',
    justifyContent: 'center',
    padding: PADDING,
    position: 'relative',
    minHeight: 44, // WCAG 2.5.5 touch target minimum
  },
  track: {
    position: 'absolute',
    top: 0,
    bottom: 0,
    left: 0,
    borderRadius: 15,
  },
  labelContainer: {
    position: 'absolute',
    left: THUMB_SIZE + 10,
    right: 16,
    alignItems: 'center',
    justifyContent: 'center',
  },
  labelText: {
    fontSize: 13,
    fontWeight: '700',
    letterSpacing: 0.5,
    textTransform: 'uppercase',
  },
  thumb: {
    width: THUMB_SIZE,
    height: THUMB_SIZE,
    borderRadius: 12,
    alignItems: 'center',
    justifyContent: 'center',
    elevation: 4,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.3,
    shadowRadius: 4,
  },
});
