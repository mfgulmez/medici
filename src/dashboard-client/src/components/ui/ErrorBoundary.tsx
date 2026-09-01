import React, { ErrorInfo } from 'react';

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
        <div className="flex min-h-screen flex-col items-center justify-center bg-[var(--color-bg-color)] p-6">
          <div className="w-full max-w-2xl rounded-2xl border border-[var(--color-danger)] bg-[var(--color-card-bg)] p-8 shadow-[var(--shadow-card)]">
            <div className="mb-4 flex items-center gap-3 text-[var(--color-danger)]">
              <svg
                xmlns="http://www.w3.org/2000/svg"
                width="32"
                height="32"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <circle cx="12" cy="12" r="10"></circle>
                <line x1="12" y1="8" x2="12" y2="12"></line>
                <line x1="12" y1="16" x2="12.01" y2="16"></line>
              </svg>
              <h1 className="font-['Outfit'] text-2xl font-bold">Something went wrong</h1>
            </div>

            <p className="mb-6 text-[var(--color-text-muted)]">
              The application encountered an unexpected error.
            </p>

            {this.state.error && (
              <div className="mb-6 max-h-48 overflow-auto rounded-lg border border-white/5 bg-black/50 p-4">
                <pre className="font-mono text-xs whitespace-pre-wrap text-red-400">
                  {this.state.error.toString()}
                  {'\n'}
                  {this.state.errorInfo?.componentStack}
                </pre>
              </div>
            )}

            <div className="flex gap-4">
              <button
                onClick={() => window.location.reload()}
                className="rounded-md bg-[var(--color-danger)] px-4 py-2 font-semibold text-white shadow-[0_0_15px_rgba(239,68,68,0.3)] transition-colors hover:bg-[#dc2626]"
              >
                Reload Page
              </button>
              <button
                onClick={() => window.location.assign('/')}
                className="rounded-md border border-[rgba(255,255,255,0.08)] bg-[rgba(255,255,255,0.06)] px-4 py-2 font-semibold text-white transition-colors hover:bg-[rgba(255,255,255,0.12)]"
              >
                Go to Dashboard
              </button>
            </div>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}
