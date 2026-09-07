import React, { useState, useRef } from 'react';
import { motion, useMotionValue, useTransform } from 'framer-motion';
import { ChevronRight, ShieldAlert, CheckCircle2 } from 'lucide-react';

export interface SlideToConfirmProps {
  onConfirm: () => Promise<void> | void;
  isLoading?: boolean;
  label?: string;
  confirmLabel?: string;
  variant?: 'danger' | 'warning' | 'primary';
  className?: string;
}

/**
 * Slide-To-Confirm safety primitive to prevent fat-finger trips on critical operations.
 * Compliant with ADR 0026 (Institutional Ergonomics).
 */
export function SlideToConfirm({
  onConfirm,
  isLoading = false,
  label = 'Acil Durdurmak İçin Sağa Kaydırın',
  confirmLabel = 'Durduruldu!',
  variant = 'danger',
  className = '',
}: SlideToConfirmProps) {
  const [confirmed, setConfirmed] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const x = useMotionValue(0);

  const variantStyles = {
    danger: {
      bg: 'bg-danger-muted border-danger-border',
      thumb: 'bg-danger text-white shadow-glow-danger',
      text: 'text-danger',
      track: 'bg-danger/20',
    },
    warning: {
      bg: 'bg-warning-muted border-warning-border',
      thumb: 'bg-warning text-black shadow-glow-warning',
      text: 'text-warning',
      track: 'bg-warning/20',
    },
    primary: {
      bg: 'bg-primary-muted border-primary/40',
      thumb: 'bg-primary text-white shadow-glow-primary',
      text: 'text-primary',
      track: 'bg-primary/20',
    },
  }[variant];

  const handleDragEnd = async () => {
    if (!containerRef.current) return;
    const containerWidth = containerRef.current.offsetWidth;
    const dragDistance = x.get();
    const threshold = containerWidth - 56 - 10; // thumb width is 48px + margin

    if (dragDistance >= threshold && !confirmed && !isLoading) {
      setConfirmed(true);
      try {
        await onConfirm();
      } catch {
        setConfirmed(false);
        x.set(0);
      }
    } else {
      x.set(0);
    }
  };

  return (
    <div className={`space-y-2 select-none ${className}`}>
      <div
        ref={containerRef}
        className={`relative flex h-14 w-full items-center justify-center overflow-hidden rounded-2xl border ${variantStyles.bg} p-1`}
      >
        {/* Fill track as user slides */}
        <motion.div
          className={`absolute top-0 bottom-0 left-0 ${variantStyles.track}`}
          style={{ width: useTransform(x, (val) => `${val + 56}px`) }}
        />

        {/* Instruction Label */}
        <span
          className={`pointer-events-none z-10 text-xs font-bold tracking-wider uppercase transition-opacity ${
            confirmed ? 'opacity-0' : 'opacity-80'
          } ${variantStyles.text}`}
        >
          {isLoading ? 'İşleniyor...' : label}
        </span>

        {/* Sliding Thumb */}
        <motion.div
          drag="x"
          dragConstraints={containerRef}
          dragElastic={0.05}
          dragMomentum={false}
          onDragEnd={handleDragEnd}
          style={{ x }}
          className={`absolute left-1 z-20 flex h-12 w-12 cursor-grab items-center justify-center rounded-xl active:cursor-grabbing ${variantStyles.thumb}`}
        >
          {confirmed ? (
            <CheckCircle2 className="h-6 w-6 animate-pulse" />
          ) : (
            <ChevronRight className="h-6 w-6" />
          )}
        </motion.div>
      </div>

      {/* Accessibility Keyboard Fallback */}
      <div className="text-2xs text-text-muted flex items-center justify-between">
        <span className="flex items-center gap-1">
          <ShieldAlert className="h-3 w-3" />
          Kasıtsız tetiklemelere karşı korumalıdır
        </span>
        <button
          type="button"
          disabled={isLoading || confirmed}
          onClick={async () => {
            setConfirmed(true);
            await onConfirm();
          }}
          className="text-text-secondary hover:text-text-main cursor-pointer underline focus-visible:outline-none"
        >
          (Tek tıkla onayla)
        </button>
      </div>
    </div>
  );
}
