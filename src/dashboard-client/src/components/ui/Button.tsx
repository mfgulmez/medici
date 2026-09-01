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
    'inline-flex items-center justify-center font-semibold rounded-md transition-all duration-150 cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 focus-visible:ring-[var(--color-primary)] focus-visible:ring-offset-[var(--color-bg-color)]';

  const variants = {
    primary:
      'bg-[var(--color-primary)] hover:bg-[var(--color-primary-hover)] text-white shadow-[0_0_15px_rgba(59,130,246,0.3)] hover:shadow-[0_0_20px_rgba(59,130,246,0.5)]',
    success:
      'bg-[var(--color-success)] hover:bg-[#059669] text-white shadow-[0_0_15px_rgba(16,185,129,0.3)] hover:shadow-[0_0_20px_rgba(16,185,129,0.5)]',
    secondary:
      'bg-[rgba(255,255,255,0.06)] hover:bg-[rgba(255,255,255,0.12)] text-white border border-[rgba(255,255,255,0.08)] hover:border-[rgba(255,255,255,0.15)] backdrop-blur-sm',
    danger:
      'bg-[var(--color-danger)] hover:bg-[#dc2626] text-white shadow-[0_0_15px_rgba(239,68,68,0.3)] hover:shadow-[0_0_20px_rgba(239,68,68,0.5)]',
    warning:
      'bg-[var(--color-warning)] hover:bg-[#d97706] text-white shadow-[0_0_15px_rgba(245,158,11,0.3)] hover:shadow-[0_0_20px_rgba(245,158,11,0.5)]',
    ghost:
      'bg-transparent hover:bg-[rgba(255,255,255,0.05)] text-[var(--color-text-muted)] hover:text-white',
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
