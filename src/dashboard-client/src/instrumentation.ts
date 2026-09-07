import * as Sentry from '@sentry/react';

export function initInstrumentation(customDsn?: string) {
  const dsn = customDsn !== undefined ? customDsn : import.meta.env.VITE_SENTRY_DSN;
  if (dsn) {
    Sentry.init({
      dsn,
      environment: import.meta.env.MODE || 'production',
      integrations: [
        Sentry.browserTracingIntegration(),
        Sentry.replayIntegration({
          maskAllText: true,
          blockAllMedia: true,
        }),
      ],
      tracesSampleRate: import.meta.env.PROD ? 0.1 : 1.0,
      replaysSessionSampleRate: 0.1,
      replaysOnErrorSampleRate: 1.0,
      beforeSend(event) {
        // Privacy: Strip sensitive headers and authorization credentials
        if (event.request?.headers) {
          delete event.request.headers['Authorization'];
          delete event.request.headers['X-CSRF-Token'];
          delete event.request.headers['Cookie'];
        }
        return event;
      },
    });
  }
}

initInstrumentation();

export { Sentry };
