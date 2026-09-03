import React from 'react';
import { cn } from '../../lib/utils';

export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  variant?: 'primary' | 'success' | 'danger' | 'warning' | 'info' | 'purple' | 'neon' | 'neutral';
  size?: 'sm' | 'md';
  children: React.ReactNode;
  icon?: React.ReactNode;
  className?: string;
}

export function Badge({
  variant = 'neutral',
  size = 'md',
  children,
  icon,
  className = '',
  ...props
}: BadgeProps) {
  const variants = {
    primary: 'border border-primary/30 bg-primary-muted text-primary shadow-glow-primary',
    success: 'border border-success-border bg-success-muted text-success shadow-glow-success',
    danger: 'border border-danger-border bg-danger-muted text-danger shadow-glow-danger',
    warning: 'border border-warning-border bg-warning-muted text-warning shadow-glow-warning',
    info: 'border border-info-border bg-info-muted text-info shadow-glow-primary',
    purple: 'border border-accent-purple/30 bg-accent-purple-muted text-accent-purple',
    neon: 'border border-accent-neon/30 bg-accent-neon-muted text-accent-neon',
    neutral: 'border border-border-subtle bg-surface-subtle-hover text-text-muted',
  };

  const sizes = {
    sm: 'px-1.5 py-0.5 text-2xs',
    md: 'px-2 py-0.5 text-xs',
  };

  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 rounded font-semibold tracking-wide select-none',
        variants[variant],
        sizes[size],
        className
      )}
      {...props}
    >
      {icon && <span className="shrink-0">{icon}</span>}
      {children}
    </span>
  );
}
