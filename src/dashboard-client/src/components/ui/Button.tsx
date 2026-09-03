import React from 'react';
import { motion, useReducedMotion } from 'framer-motion';
import { cn } from '../../lib/utils';

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  /** Visual variant style */
  variant?: 'primary' | 'secondary' | 'success' | 'danger' | 'warning' | 'ghost';
  /** Button sizing token */
  size?: 'sm' | 'md' | 'lg';
  /** Loading state showing spinner and disabling interaction */
  isLoading?: boolean;
  /** Disables micro-hover scale animation */
  noScale?: boolean;
  children: React.ReactNode;
}

export function Button({
  children,
  variant = 'primary',
  size = 'md',
  className = '',
  onClick,
  type = 'button',
  disabled = false,
  isLoading = false,
  noScale = false,
  ...props
}: ButtonProps) {
  const shouldReduceMotion = useReducedMotion();
  const isFullWidth = className.includes('w-full') || noScale;

  const baseStyles =
    'inline-flex items-center justify-center font-semibold rounded-md transition-all duration-150 cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 focus-visible:ring-primary focus-visible:ring-offset-bg-app';

  const variants = {
    primary:
      'bg-primary hover:bg-primary-hover text-white shadow-glow-primary hover:shadow-[0_0_25px_rgba(37,99,235,0.45)]',
    success:
      'bg-success hover:bg-success-hover text-white shadow-glow-success hover:shadow-[0_0_25px_rgba(16,185,129,0.45)]',
    secondary:
      'bg-surface-subtle-hover hover:bg-white/10 text-text-main border border-border-card hover:border-border-card-hover backdrop-blur-sm',
    danger:
      'bg-danger hover:bg-danger-hover text-white shadow-glow-danger hover:shadow-[0_0_25px_rgba(239,68,68,0.45)]',
    warning:
      'bg-warning hover:bg-warning-hover text-white shadow-glow-warning hover:shadow-[0_0_25px_rgba(245,158,11,0.45)]',
    ghost:
      'bg-transparent hover:bg-surface-subtle-hover text-text-muted hover:text-text-main',
  };

  const sizes = {
    sm: 'px-3 py-1.5 text-xs min-h-[44px] min-w-[44px] sm:min-h-0 sm:min-w-0',
    md: 'px-4 py-2 text-sm',
    lg: 'px-6 py-3 text-base',
  };

  return (
    <motion.button
      whileHover={
        !disabled && !isLoading && !shouldReduceMotion && !isFullWidth ? { scale: 1.02 } : {}
      }
      whileTap={!disabled && !isLoading && !shouldReduceMotion ? { scale: 0.98 } : {}}
      type={type}
      className={cn(baseStyles, variants[variant], sizes[size], className)}
      onClick={onClick}
      disabled={disabled || isLoading}
      aria-busy={isLoading}
      {...(props as any)}
    >
      {isLoading && (
        <span
          data-testid="loading-spinner"
          className="mr-2 inline-block h-3.5 w-3.5 animate-spin rounded-full border-2 border-white border-t-transparent"
        />
      )}
      {children}
    </motion.button>
  );
}
