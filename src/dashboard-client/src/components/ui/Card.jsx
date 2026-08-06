import React from 'react';
import { motion, useReducedMotion } from 'framer-motion';
import { cn } from '../../lib/utils';

export function Card({ children, className = '', title, titleAction, delay = 0 }) {
  const shouldReduceMotion = useReducedMotion();
  
  return (
    <motion.div 
      initial={shouldReduceMotion ? { opacity: 1, y: 0 } : { opacity: 0, y: 15 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: shouldReduceMotion ? 0 : 0.4, delay: shouldReduceMotion ? 0 : delay, ease: [0.25, 0.46, 0.45, 0.94] }}
      className={cn(
        "bg-[var(--color-card-bg)] hover:bg-[var(--color-card-bg-hover)]",
        "border border-[var(--color-card-border)] hover:border-[var(--color-card-border-hover)]",
        "rounded-xl backdrop-blur-xl p-5 transition-colors duration-300",
        "shadow-[0_8px_30px_rgb(0,0,0,0.12)] hover:shadow-[0_8px_30px_rgba(59,130,246,0.1)]",
        className
      )}
    >
      {title && (
        <div className="flex justify-between items-center mb-4">
          <h3 className="text-xs uppercase tracking-widest text-[var(--color-text-secondary)] font-heading font-bold mb-0">{title}</h3>
          {titleAction && <div>{titleAction}</div>}
        </div>
      )}
      {children}
    </motion.div>
  );
}

export function CardValue({ children, subtitle, className = '', subtitleColor = 'text-[var(--color-text-muted)]' }) {
  return (
    <div>
      <div className={cn("text-2xl font-bold tracking-tight text-[var(--color-text-main)] font-heading", className)}>
        {children}
      </div>
      {subtitle && <div className={cn("mt-1 text-xs", subtitleColor)}>{subtitle}</div>}
    </div>
  );
}
