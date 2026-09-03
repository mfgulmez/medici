import React from 'react';
import { AlertCircle, Inbox, RefreshCw } from 'lucide-react';
import { Button } from './Button';
import { Skeleton } from './Skeleton';
import { cn } from '../../lib/utils';

export interface StateViewProps {
  isLoading?: boolean;
  loadingSkeleton?: React.ReactNode;
  isError?: boolean;
  error?: Error | string | null;
  onRetry?: () => void;
  isEmpty?: boolean;
  emptyTitle?: string;
  emptyMessage?: string;
  emptyIcon?: React.ReactNode;
  emptyAction?: React.ReactNode;
  children: React.ReactNode;
  className?: string;
}

export function StateView({
  isLoading = false,
  loadingSkeleton,
  isError = false,
  error,
  onRetry,
  isEmpty = false,
  emptyTitle = 'Veri Bulunamadı',
  emptyMessage = 'Görüntülenecek herhangi bir kayıt mevcut değil.',
  emptyIcon,
  emptyAction,
  children,
  className = '',
}: StateViewProps) {
  if (isLoading) {
    return (
      <div className={cn('w-full', className)} aria-busy="true">
        {loadingSkeleton || (
          <div className="space-y-3 p-4">
            <Skeleton variant="line" className="h-5 w-1/3" />
            <Skeleton variant="card" className="h-32 w-full" />
          </div>
        )}
      </div>
    );
  }

  if (isError) {
    const errorMessage =
      typeof error === 'string'
        ? error
        : error?.message || 'Veri yüklenirken beklenmeyen bir hata oluştu.';

    return (
      <div
        className={cn(
          'flex flex-col items-center justify-center rounded-xl border border-danger-border bg-danger-subtle p-6 text-center text-danger',
          className
        )}
        role="alert"
      >
        <AlertCircle className="mb-2 h-8 w-8 text-danger" />
        <h4 className="font-heading text-sm font-bold text-text-main">
          Veri Yüklenemedi
        </h4>
        <p className="mt-1 max-w-md text-xs text-text-muted">{errorMessage}</p>
        {onRetry && (
          <Button
            variant="secondary"
            size="sm"
            onClick={onRetry}
            className="mt-4 flex items-center gap-1.5"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            <span>Yeniden Dene</span>
          </Button>
        )}
      </div>
    );
  }

  if (isEmpty) {
    return (
      <div
        className={cn(
          'flex flex-col items-center justify-center rounded-xl border border-border-subtle bg-surface-subtle p-8 text-center',
          className
        )}
      >
        {emptyIcon || <Inbox className="mb-3 h-10 w-10 text-text-muted/60" />}
        <h4 className="font-heading text-sm font-semibold text-text-secondary">
          {emptyTitle}
        </h4>
        <p className="mt-1 max-w-sm text-xs text-text-muted">{emptyMessage}</p>
        {emptyAction && <div className="mt-4">{emptyAction}</div>}
      </div>
    );
  }

  return <>{children}</>;
}
