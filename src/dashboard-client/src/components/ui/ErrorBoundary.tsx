import React, { ErrorInfo } from 'react';
import { AlertTriangle } from 'lucide-react';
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
    this.setState({ error, errorInfo });
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="flex min-h-screen flex-col items-center justify-center bg-bg-app p-6">
          <div className="w-full max-w-2xl rounded-2xl border border-danger-border bg-surface-elevated p-8 shadow-card">
            <div className="mb-4 flex items-center gap-3 text-danger">
              <AlertTriangle className="h-8 w-8 shrink-0" />
              <h1 className="font-heading text-2xl font-bold text-text-main">
                Something went wrong
              </h1>
            </div>

            <p className="mb-6 text-sm text-text-muted">
              The application encountered an unexpected runtime error.
            </p>

            {this.state.error && (
              <div className="mb-6 max-h-48 overflow-auto rounded-lg border border-border-subtle bg-black/50 p-4">
                <pre className="font-mono text-xs whitespace-pre-wrap text-danger">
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
