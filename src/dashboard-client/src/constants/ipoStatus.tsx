/* oxlint-disable react/only-export-components */
import React from 'react';

export interface StatusConfigItem {
  label: string;
  color: string;
  chartVar: string;
  chartBgVar: string;
  badgeBg: string;
  badgeBorder: string;
  accentGradient: string;
  glowShadow: string;
  icon: React.ReactNode;
}

export const STATUS_CONFIG: Record<string, StatusConfigItem> = {
  ACTIVE: {
    label: 'Talep Toplanıyor',
    color: 'var(--color-success)',
    chartVar: '--color-success',
    chartBgVar: 'color-mix(in srgb, var(--color-success) 10%, transparent)',
    badgeBg: 'color-mix(in srgb, var(--color-success) 15%, transparent)',
    badgeBorder: 'color-mix(in srgb, var(--color-success) 30%, transparent)',
    accentGradient:
      'linear-gradient(135deg, color-mix(in srgb, var(--color-success) 12%, transparent) 0%, color-mix(in srgb, var(--color-success) 3%, transparent) 100%)',
    glowShadow: '0 0 24px color-mix(in srgb, var(--color-success) 15%, transparent)',
    icon: (
      <svg
        xmlns="http://www.w3.org/2000/svg"
        width="20"
        height="20"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      >
        <polyline points="22 7 13.5 15.5 8.5 10.5 2 17" />
        <polyline points="16 7 22 7 22 13" />
      </svg>
    ),
  },
  UPCOMING: {
    label: 'Yaklaşan Halka Arz',
    color: 'var(--color-primary)',
    chartVar: '--color-primary',
    chartBgVar: 'color-mix(in srgb, var(--color-primary) 10%, transparent)',
    badgeBg: 'color-mix(in srgb, var(--color-primary) 15%, transparent)',
    badgeBorder: 'color-mix(in srgb, var(--color-primary) 30%, transparent)',
    accentGradient:
      'linear-gradient(135deg, color-mix(in srgb, var(--color-primary) 12%, transparent) 0%, color-mix(in srgb, var(--color-primary) 3%, transparent) 100%)',
    glowShadow: '0 0 24px color-mix(in srgb, var(--color-primary) 15%, transparent)',
    icon: (
      <svg
        xmlns="http://www.w3.org/2000/svg"
        width="20"
        height="20"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      >
        <circle cx="12" cy="12" r="10" />
        <polyline points="12 6 12 12 16 14" />
      </svg>
    ),
  },
  PROCESSING: {
    label: 'Dağıtım Aşamasında',
    color: 'var(--color-accent-purple)',
    chartVar: '--color-accent-purple',
    chartBgVar: 'color-mix(in srgb, var(--color-accent-purple) 10%, transparent)',
    badgeBg: 'color-mix(in srgb, var(--color-accent-purple) 15%, transparent)',
    badgeBorder: 'color-mix(in srgb, var(--color-accent-purple) 30%, transparent)',
    accentGradient:
      'linear-gradient(135deg, color-mix(in srgb, var(--color-accent-purple) 12%, transparent) 0%, color-mix(in srgb, var(--color-accent-purple) 3%, transparent) 100%)',
    glowShadow: '0 0 24px color-mix(in srgb, var(--color-accent-purple) 15%, transparent)',
    icon: (
      <svg
        xmlns="http://www.w3.org/2000/svg"
        width="20"
        height="20"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      >
        <path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z" />
      </svg>
    ),
  },
  LISTED: {
    label: 'Borsada İşlem Gören',
    color: 'var(--color-accent-neon)',
    chartVar: '--color-accent-neon',
    chartBgVar: 'color-mix(in srgb, var(--color-accent-neon) 10%, transparent)',
    badgeBg: 'color-mix(in srgb, var(--color-accent-neon) 15%, transparent)',
    badgeBorder: 'color-mix(in srgb, var(--color-accent-neon) 30%, transparent)',
    accentGradient:
      'linear-gradient(135deg, color-mix(in srgb, var(--color-accent-neon) 12%, transparent) 0%, color-mix(in srgb, var(--color-accent-neon) 3%, transparent) 100%)',
    glowShadow: '0 0 24px color-mix(in srgb, var(--color-accent-neon) 15%, transparent)',
    icon: (
      <svg
        xmlns="http://www.w3.org/2000/svg"
        width="20"
        height="20"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      >
        <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
        <polyline points="22 4 12 14.01 9 11.01" />
      </svg>
    ),
  },
  DRAFT: {
    label: 'SPK Başvurusunda',
    color: 'var(--color-warning)',
    chartVar: '--color-warning',
    chartBgVar: 'color-mix(in srgb, var(--color-warning) 10%, transparent)',
    badgeBg: 'color-mix(in srgb, var(--color-warning) 15%, transparent)',
    badgeBorder: 'color-mix(in srgb, var(--color-warning) 30%, transparent)',
    accentGradient:
      'linear-gradient(135deg, color-mix(in srgb, var(--color-warning) 10%, transparent) 0%, color-mix(in srgb, var(--color-warning) 2%, transparent) 100%)',
    glowShadow: '0 0 24px color-mix(in srgb, var(--color-warning) 12%, transparent)',
    icon: (
      <svg
        xmlns="http://www.w3.org/2000/svg"
        width="20"
        height="20"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      >
        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
        <polyline points="14 2 14 8 20 8" />
      </svg>
    ),
  },
  CANCELLED: {
    label: 'İptal / Ertelendi',
    color: 'var(--color-danger)',
    chartVar: '--color-danger',
    chartBgVar: 'color-mix(in srgb, var(--color-danger) 10%, transparent)',
    badgeBg: 'color-mix(in srgb, var(--color-danger) 15%, transparent)',
    badgeBorder: 'color-mix(in srgb, var(--color-danger) 30%, transparent)',
    accentGradient:
      'linear-gradient(135deg, color-mix(in srgb, var(--color-danger) 10%, transparent) 0%, color-mix(in srgb, var(--color-danger) 2%, transparent) 100%)',
    glowShadow: '0 0 24px color-mix(in srgb, var(--color-danger) 12%, transparent)',
    icon: (
      <svg
        xmlns="http://www.w3.org/2000/svg"
        width="20"
        height="20"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      >
        <circle cx="12" cy="12" r="10" />
        <line x1="15" y1="9" x2="9" y2="15" />
        <line x1="9" y1="9" x2="15" y2="15" />
      </svg>
    ),
  },
};

STATUS_CONFIG.COMPLETED = STATUS_CONFIG.LISTED;

export const DEFAULT_CONFIG = STATUS_CONFIG.LISTED;
