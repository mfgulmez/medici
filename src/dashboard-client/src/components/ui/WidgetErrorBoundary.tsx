import React, { Component, ErrorInfo, ReactNode } from 'react';
import { AlertCircle, RefreshCw } from 'lucide-react';
import * as Sentry from '@sentry/react';
import { Button } from './Button';

export interface WidgetErrorBoundaryProps {
  children: ReactNode;
  title?: string;
  onRetry?: () => void;
  className?: string;
  resetKeys?: any[];
}

export interface WidgetErrorBoundaryState {
  hasError: boolean;
  error: Error | null;
}

/**
 * Localized Widget Fault Domain Error Boundary.
 * Prevents isolated widget failures from crashing the global dashboard tree.
 * Compliant with ADR 0027.
 */
export class WidgetErrorBoundary extends Component<
  WidgetErrorBoundaryProps,
  WidgetErrorBoundaryState
> {
  constructor(props: WidgetErrorBoundaryProps) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error: Error): WidgetErrorBoundaryState {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error(
      `[WidgetFaultDomain] Error in "${this.props.title || 'Widget'}":`,
      error,
      errorInfo
    );
    Sentry.captureException(error, {
      tags: {
        widget: this.props.title || 'Widget',
      },
      extra: {
        componentStack: errorInfo.componentStack,
      },
    });
  }

  componentDidUpdate(prevProps: WidgetErrorBoundaryProps) {
    if (this.state.hasError && this.props.resetKeys && prevProps.resetKeys) {
      const hasChanged = this.props.resetKeys.some((key, i) => key !== prevProps.resetKeys?.[i]);
      if (hasChanged) {
        this.setState({ hasError: false, error: null });
      }
    }
  }

  handleRetry = () => {
    this.setState({ hasError: false, error: null });
    this.props.onRetry?.();
  };

  render() {
    if (this.state.hasError) {
      return (
        <div
          role="alert"
          className={`border-danger-border bg-surface-card shadow-card flex min-h-[160px] flex-col items-center justify-center rounded-2xl border p-6 text-center ${
            this.props.className || ''
          }`}
        >
          <div className="bg-danger-muted text-danger mb-2 flex h-10 w-10 items-center justify-center rounded-full">
            <AlertCircle className="h-5 w-5" />
          </div>
          <h3 className="font-heading text-text-main text-sm font-semibold">
            {this.props.title ? `${this.props.title} Yüklenemedi` : 'Bileşen Hatası'}
          </h3>
          <p className="text-text-muted mt-1 max-w-xs text-xs">
            Veri işleme veya ağ hatası oluştu. Diğer modüller çalışmaya devam ediyor.
          </p>
          <Button
            variant="secondary"
            size="sm"
            onClick={this.handleRetry}
            className="mt-4 gap-1.5 text-xs"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Yeniden Dene
          </Button>
        </div>
      );
    }

    return this.props.children;
  }
}
