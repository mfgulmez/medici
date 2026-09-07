import React, { ErrorInfo } from 'react';
import { AlertTriangle } from 'lucide-react';
import * as Sentry from '@sentry/react';
import { Button } from './Button';

export interface ErrorBoundaryProps {
  children: React.ReactNode;
}

export interface ErrorBoundaryState {
  hasError: boolean;
  error: Error | null;
  errorInfo: ErrorInfo | null;
}

export class ErrorBoundary extends React.Component<ErrorBoundaryProps, ErrorBoundaryState> {
  constructor(props: ErrorBoundaryProps) {
    super(props);
    this.state = { hasError: false, error: null, errorInfo: null };
  }

  static getDerivedStateFromError(_error: Error): Partial<ErrorBoundaryState> {
    return { hasError: true };
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error('ErrorBoundary caught an error:', error, errorInfo);
    Sentry.captureException(error, {
      extra: {
        componentStack: errorInfo.componentStack,
      },
    });
    this.setState({ error, errorInfo });
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="bg-bg-app flex min-h-screen flex-col items-center justify-center p-6">
          <div className="border-danger-border bg-surface-elevated shadow-card w-full max-w-2xl rounded-2xl border p-8">
            <div className="text-danger mb-4 flex items-center gap-3">
              <AlertTriangle className="h-8 w-8 shrink-0" />
              <h1 className="font-heading text-text-main text-2xl font-bold">
                Something went wrong
              </h1>
            </div>

            <p className="text-text-muted mb-6 text-sm">
              The application encountered an unexpected runtime error.
            </p>

            {this.state.error && (
              <div className="border-border-subtle mb-6 max-h-48 overflow-auto rounded-lg border bg-black/50 p-4">
                <pre className="text-danger font-mono text-xs whitespace-pre-wrap">
                  {this.state.error.toString()}
                  {'\n'}
                  {this.state.errorInfo?.componentStack}
                </pre>
              </div>
            )}

            <div className="flex gap-4">
              <Button variant="danger" onClick={() => window.location.reload()}>
                Reload Page
              </Button>
              <Button variant="secondary" onClick={() => window.location.assign('/')}>
                Go to Dashboard
              </Button>
            </div>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}
