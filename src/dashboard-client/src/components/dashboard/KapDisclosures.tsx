import React from 'react';
import { Card } from '../ui/Card';
import { Skeleton } from '../ui/Skeleton';
import { StateView } from '../ui/StateView';
import { Badge } from '../ui/Badge';
import { useTranslation } from 'react-i18next';

export interface KapDisclosureItem {
  stock_code: string;
  publish_date: string;
  sentiment?: string;
  subject: string;
  summary_tr?: string;
  summary?: string;
}

export interface KapDisclosuresProps {
  kapDisclosures?: KapDisclosureItem[] | null;
  isKapLoading?: boolean;
  isError?: boolean;
  error?: Error | string | null;
  onRetry?: () => void;
  onKapClick?: (kap: KapDisclosureItem) => void;
}

export function KapDisclosures({
  kapDisclosures,
  isKapLoading = false,
  isError = false,
  error = null,
  onRetry,
  onKapClick,
}: KapDisclosuresProps) {
  const { t, i18n } = useTranslation(['common']);
  const hasDisclosures = kapDisclosures && kapDisclosures.length > 0;

  return (
    <Card
      title={t('common:kap.title', 'Son KAP Analizleri')}
      className="min-h-[200px] md:col-span-3"
    >
      <StateView
        isLoading={isKapLoading}
        loadingSkeleton={
          <div className="space-y-4" aria-busy="true">
            <Skeleton variant="card" height="64px" />
            <Skeleton variant="card" height="64px" />
          </div>
        }
        isError={isError}
        error={error}
        onRetry={onRetry}
        isEmpty={!isKapLoading && !isError && !hasDisclosures}
        emptyTitle={t('common:kap.emptyTitle', 'KAP Bildirimi Yok')}
        emptyMessage={t(
          'common:kap.emptyMessage',
          'Yeni KAP analizi oluştuğunda burada listelenecektir.'
        )}
      >
        <div className="max-h-[300px] space-y-3 overflow-y-auto overscroll-contain pr-2">
          {kapDisclosures?.map((kap, i) => {
            const sentimentVariant =
              kap.sentiment === 'POSITIVE'
                ? 'success'
                : kap.sentiment === 'NEGATIVE'
                  ? 'danger'
                  : 'neutral';

            return (
              <div
                key={i}
                role="button"
                tabIndex={0}
                aria-label={t('common:aria.viewKapDisclosure', {
                  stockCode: kap.stock_code,
                  defaultValue: `${kap.stock_code} KAP Bildirimini Görüntüle`,
                })}
                className="group border-border-card bg-surface-card hover:border-border-card-hover hover:bg-surface-card-hover focus-visible:ring-primary flex cursor-pointer flex-col rounded-xl border p-3.5 transition-all duration-200 hover:-translate-y-0.5 focus-visible:ring-2 focus-visible:outline-none"
                onClick={() => onKapClick?.(kap)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    onKapClick?.(kap);
                  }
                }}
              >
                <div className="mb-2 flex items-start justify-between">
                  <div className="font-heading text-text-main group-hover:text-primary font-bold tracking-tight transition-colors">
                    {kap.stock_code}
                  </div>
                  <span className="text-2xs text-text-muted">
                    {new Date(kap.publish_date).toLocaleString(
                      i18n.language === 'en' ? 'en-US' : 'tr-TR',
                      {
                        day: '2-digit',
                        month: 'short',
                        hour: '2-digit',
                        minute: '2-digit',
                      }
                    )}
                  </span>
                </div>
                {kap.sentiment && (
                  <Badge variant={sentimentVariant} size="sm" className="self-start">
                    {kap.sentiment}
                  </Badge>
                )}
                <div className="text-text-main mt-2 text-sm font-semibold">{kap.subject}</div>
                <p className="text-text-muted mt-1 line-clamp-2 text-xs">
                  {kap.summary_tr || kap.summary}
                </p>
              </div>
            );
          })}
        </div>
      </StateView>
    </Card>
  );
}
