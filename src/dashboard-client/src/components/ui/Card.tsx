import React from 'react';
import { motion, useReducedMotion } from 'framer-motion';
import { cn } from '../../lib/utils';

export interface CardProps extends React.HTMLAttributes<HTMLDivElement> {
  children: React.ReactNode;
  className?: string;
  title?: string;
  titleAction?: React.ReactNode;
  delay?: number;
}

export function Card({
  children,
  className = '',
  title,
  titleAction,
  delay = 0,
  ...props
}: CardProps) {
  const shouldReduceMotion = useReducedMotion();

  return (
    <motion.div
      initial={shouldReduceMotion ? { opacity: 1, y: 0 } : { opacity: 0, y: 15 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{
        duration: shouldReduceMotion ? 0 : 0.4,
        delay: shouldReduceMotion ? 0 : delay,
        ease: [0.25, 0.46, 0.45, 0.94],
      }}
      className={cn(
        'rounded-xl border border-border-card bg-surface-card p-5 backdrop-blur-xl transition-colors duration-300',
        'hover:border-border-card-hover hover:bg-surface-card-hover hover:shadow-card-hover shadow-card',
        className
      )}
      {...(props as any)}
    >
      {title && (
        <CardHeader>
          <CardTitle>{title}</CardTitle>
          {titleAction && <div>{titleAction}</div>}
        </CardHeader>
      )}
      {children}
    </motion.div>
  );
}

export interface CardHeaderProps extends React.HTMLAttributes<HTMLDivElement> {
  children: React.ReactNode;
  className?: string;
}

export function CardHeader({ children, className = '', ...props }: CardHeaderProps) {
  return (
    <div className={cn('mb-4 flex items-center justify-between', className)} {...props}>
      {children}
    </div>
  );
}

export interface CardTitleProps extends React.HTMLAttributes<HTMLHeadingElement> {
  children: React.ReactNode;
  className?: string;
}

export function CardTitle({ children, className = '', ...props }: CardTitleProps) {
  return (
    <h3
      className={cn(
        'font-heading text-xs font-bold tracking-widest text-text-secondary uppercase',
        className
      )}
      {...props}
    >
      {children}
    </h3>
  );
}

export interface CardDescriptionProps extends React.HTMLAttributes<HTMLParagraphElement> {
  children: React.ReactNode;
  className?: string;
}

export function CardDescription({ children, className = '', ...props }: CardDescriptionProps) {
  return (
    <p className={cn('mt-1 text-xs text-text-muted', className)} {...props}>
      {children}
    </p>
  );
}

export interface CardContentProps extends React.HTMLAttributes<HTMLDivElement> {
  children: React.ReactNode;
  className?: string;
}

export function CardContent({ children, className = '', ...props }: CardContentProps) {
  return (
    <div className={cn('w-full', className)} {...props}>
      {children}
    </div>
  );
}

export interface CardFooterProps extends React.HTMLAttributes<HTMLDivElement> {
  children: React.ReactNode;
  className?: string;
}

export function CardFooter({ children, className = '', ...props }: CardFooterProps) {
  return (
    <div
      className={cn('mt-4 flex items-center justify-between border-t border-border-subtle pt-3', className)}
      {...props}
    >
      {children}
    </div>
  );
}

export interface CardValueProps {
  children: React.ReactNode;
  subtitle?: string;
  className?: string;
  subtitleColor?: string;
}

export function CardValue({
  children,
  subtitle,
  className = '',
  subtitleColor = 'text-text-muted',
}: CardValueProps) {
  return (
    <div>
      <div
        className={cn(
          'font-heading text-2xl font-bold tracking-tight text-text-main',
          className
        )}
      >
        {children}
      </div>
      {subtitle && <div className={cn('mt-1 text-xs', subtitleColor)}>{subtitle}</div>}
    </div>
  );
}
