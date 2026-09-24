import crypto from 'node:crypto';
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';
import { sentryVitePlugin } from '@sentry/vite-plugin';
import { VitePWA } from 'vite-plugin-pwa';

function cspNoncePlugin() {
  return {
    name: 'medici-csp-nonce-plugin',
    enforce: 'post',
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        const nonce = crypto.randomBytes(16).toString('base64');
        const connectSources = [
          "'self'",
          'ws://localhost:*',
          'ws://127.0.0.1:*',
          'http://localhost:*',
          'http://127.0.0.1:*',
          'https://*.sentry.io',
        ];
        const csp = [
          "default-src 'self'",
          `script-src 'self' 'nonce-${nonce}' 'sha256-Z2/iFzh9VMlVkEOar1f/oSHWwQk3ve1qk/C2WdsC4Xk=' https://browser.sentry-cdn.com`,
          "style-src 'self' 'unsafe-inline'",
          "font-src 'self' data:",
          "img-src 'self' data: https:",
          `connect-src ${connectSources.join(' ')}`,
          "frame-ancestors 'none'",
          "object-src 'none'",
          "base-uri 'self'",
          "form-action 'self'",
          'report-uri https://o0.ingest.sentry.io/api/000000/security/?sentry_key=000000',
        ].join('; ');

        res.setHeader('Content-Security-Policy', csp);

        const origSetHeader = res.setHeader.bind(res);
        res.setHeader = function (name, value) {
          if (name.toLowerCase() === 'content-security-policy') {
            return origSetHeader(name, csp);
          }
          return origSetHeader(name, value);
        };

        next();
      });
    },
    transformIndexHtml: {
      order: 'post',
      handler(html) {
        return html;
      },
    },
  };
}

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    cspNoncePlugin(),
    react({
      babel: {
        plugins: [['babel-plugin-react-compiler', { target: '19' }]],
      },
    }),
    tailwindcss(),
    VitePWA({
      registerType: 'autoUpdate',
      includeAssets: ['favicon.svg', 'hero.png', 'robots.txt'],
      manifest: {
        name: 'Medici — Institutional Investment Platform',
        short_name: 'Medici',
        description: 'Investment tracking and quantitative backtesting dashboard',
        theme_color: '#0A0E17',
        background_color: '#0A0E17',
        display: 'standalone',
        icons: [
          {
            src: '/favicon.svg',
            sizes: 'any',
            type: 'image/svg+xml',
            purpose: 'any maskable',
          },
        ],
      },
      workbox: {
        globPatterns: ['**/*.{js,css,html,ico,png,svg,woff2}'],
      },
    }),
    process.env.SENTRY_AUTH_TOKEN
      ? sentryVitePlugin({
          org: process.env.SENTRY_ORG || 'medici',
          project: process.env.SENTRY_PROJECT || 'medici-dashboard',
          authToken: process.env.SENTRY_AUTH_TOKEN,
          sourcemaps: {
            filesToDeleteAfterUpload: ['**/*.map'],
          },
        })
      : null,
  ].filter(Boolean),
  build: {
    sourcemap: true,
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.includes('node_modules')) {
            if (
              id.includes('lightweight-charts') ||
              id.includes('chart.js') ||
              id.includes('react-chartjs-2')
            ) {
              return 'vendor-charts';
            }
            if (id.includes('framer-motion')) {
              return 'vendor-motion';
            }
            if (
              id.includes('react-hook-form') ||
              id.includes('@hookform/resolvers') ||
              id.includes('zod')
            ) {
              return 'vendor-forms';
            }
            if (id.includes('@tanstack/')) {
              return 'vendor-query';
            }
            if (id.includes('@radix-ui/')) {
              return 'vendor-radix';
            }
            if (id.includes('@sentry/')) {
              return 'vendor-sentry';
            }
          }
        },
      },
    },
  },
  server: {
    host: true,
    headers: {
      'Content-Security-Policy':
        "default-src 'self'; script-src 'self' https://browser.sentry-cdn.com; style-src 'self' 'unsafe-inline'; font-src 'self' data:; img-src 'self' data: https:; connect-src 'self' ws://localhost:* ws://127.0.0.1:* http://localhost:* http://127.0.0.1:* https://*.sentry.io; frame-ancestors 'none'; object-src 'none'; base-uri 'self'; form-action 'self'; report-uri https://o0.ingest.sentry.io/api/000000/security/?sentry_key=000000",
      'X-Frame-Options': 'DENY',
      'X-Content-Type-Options': 'nosniff',
      'Referrer-Policy': 'strict-origin-when-cross-origin',
    },
    watch: {
      usePolling: true,
    },
    proxy: {
      '/api': {
        target: process.env.VITE_API_PROXY_TARGET || 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
});
