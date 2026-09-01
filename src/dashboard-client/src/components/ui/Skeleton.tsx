import React from 'react';
import { useReducedMotion } from 'framer-motion';
import { cn } from '../../lib/utils';

export interface SkeletonProps {
  /** Variant shape */
  variant?: 'line' | 'circle' | 'card' | 'table-row';
  /** Explicit width override */
  width?: string | number;
  /** Explicit height override */
  height?: string | number;
  className?: string;
}

export function Skeleton({ variant = 'line', width, height, className }: SkeletonProps) {
  const shouldReduceMotion = useReducedMotion();

  const baseStyles = 'bg-white/5';
  const animation = shouldReduceMotion ? '' : 'animate-pulse';

  const variants = {
    line: 'rounded h-4 w-full',
    circle: 'rounded-full h-10 w-10',
    card: 'rounded-xl h-32 w-full',
    'table-row': 'rounded h-8 w-full',
  };

  return (
    <div
      data-testid="skeleton"
      className={cn(baseStyles, animation, variants[variant], className)}
      style={{
        width: width || undefined,
        height: height || undefined,
      }}
      aria-hidden="true"
    />
  );
}
