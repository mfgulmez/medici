/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ['./App.{js,jsx,ts,tsx}', './src/**/*.{js,jsx,ts,tsx}'],
  presets: [require('nativewind/preset')],
  theme: {
    extend: {
      colors: {
        // 1. Core Brand & Accents
        primary: {
          DEFAULT: '#2563eb',
          hover: '#1d4ed8',
          active: '#1e40af',
          muted: 'rgba(37, 99, 235, 0.15)',
          subtle: 'rgba(37, 99, 235, 0.08)',
        },
        'accent-blue': {
          DEFAULT: '#2563eb',
          hover: '#1d4ed8',
          muted: 'rgba(37, 99, 235, 0.15)',
        },
        'accent-purple': {
          DEFAULT: '#9333ea',
          hover: '#7e22ce',
          muted: 'rgba(147, 51, 234, 0.15)',
        },
        'accent-neon': {
          DEFAULT: '#2dd4bf',
          muted: 'rgba(45, 212, 191, 0.15)',
        },
        'accent-gold': {
          DEFAULT: '#f59e0b',
          muted: 'rgba(245, 158, 11, 0.15)',
        },
        'accent-indigo': {
          DEFAULT: '#6366f1',
          muted: 'rgba(99, 102, 241, 0.15)',
        },

        // 2. Semantic Feedback & Status
        success: {
          DEFAULT: '#10b981',
          hover: '#059669',
          muted: 'rgba(16, 185, 129, 0.15)',
          subtle: 'rgba(16, 185, 129, 0.08)',
          border: 'rgba(16, 185, 129, 0.3)',
        },
        danger: {
          DEFAULT: '#ef4444',
          hover: '#dc2626',
          muted: 'rgba(239, 68, 68, 0.15)',
          subtle: 'rgba(239, 68, 68, 0.08)',
          border: 'rgba(239, 68, 68, 0.3)',
        },
        warning: {
          DEFAULT: '#f59e0b',
          hover: '#d97706',
          muted: 'rgba(245, 158, 11, 0.15)',
          subtle: 'rgba(245, 158, 11, 0.08)',
          border: 'rgba(245, 158, 11, 0.3)',
        },
        info: {
          DEFAULT: '#3b82f6',
          muted: 'rgba(59, 130, 246, 0.15)',
          border: 'rgba(59, 130, 246, 0.3)',
        },

        // 3. Surfaces & Backgrounds
        'bg-app': '#0a0e17',
        'bg-subtle': '#0d131f',
        'bg-color': '#0a0e17',
        'surface-card': 'rgba(17, 24, 39, 0.4)',
        'surface-card-hover': 'rgba(31, 41, 55, 0.6)',
        'card-bg': 'rgba(17, 24, 39, 0.4)',
        'card-bg-hover': 'rgba(31, 41, 55, 0.6)',
        'surface-elevated': '#111827',
        'surface-overlay': 'rgba(0, 0, 0, 0.7)',
        'surface-subtle': 'rgba(255, 255, 255, 0.02)',
        'surface-subtle-hover': 'rgba(255, 255, 255, 0.05)',
        'surface-input': 'rgba(0, 0, 0, 0.35)',
        'surface-input-hover': 'rgba(0, 0, 0, 0.5)',

        // 4. Borders & Dividers
        'border-card': 'rgba(255, 255, 255, 0.08)',
        'border-card-hover': 'rgba(255, 255, 255, 0.15)',
        'card-border': 'rgba(255, 255, 255, 0.08)',
        'card-border-hover': 'rgba(255, 255, 255, 0.15)',
        'border-subtle': 'rgba(255, 255, 255, 0.05)',
        'border-subtle-hover': 'rgba(255, 255, 255, 0.1)',
        'border-focus': '#2563eb',

        // 5. Typography
        'text-main': '#f8fafc',
        'text-secondary': '#cbd5e1',
        'text-muted': '#8896ab',
        'text-inverse': '#0a0e17',

        // 6. Chart Color Tokens
        'chart-text': '#cbd5e1',
        'chart-grid': 'rgba(255, 255, 255, 0.05)',
        'chart-grid-subtle': 'rgba(255, 255, 255, 0.03)',
        'chart-primary': '#2563eb',
        'chart-primary-fill': 'rgba(37, 99, 235, 0.2)',
        'chart-purple': '#9333ea',
        'chart-purple-fill': 'rgba(147, 51, 234, 0.2)',
        'chart-danger': '#ef4444',
        'chart-danger-fill': 'rgba(239, 68, 68, 0.2)',
        'chart-success': '#10b981',
        'chart-success-fill': 'rgba(16, 185, 129, 0.2)',
      },
      borderRadius: {
        sm: '0.375rem',
        md: '0.5rem',
        lg: '0.75rem',
        xl: '1rem',
        '2xl': '1.25rem',
        full: '9999px',
      },
      fontFamily: {
        heading: ['Outfit', 'sans-serif'],
        main: ['Inter', 'sans-serif'],
        mono: ['JetBrains Mono', 'monospace'],
      },
    },
  },
  plugins: [],
};
