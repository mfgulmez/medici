import React from 'react';
import { Card } from '../ui/Card';
import { FileText } from 'lucide-react';
import { Skeleton } from '../ui/Skeleton';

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
  onKapClick?: (kap: KapDisclosureItem) => void;
}

export function KapDisclosures({
  kapDisclosures,
  isKapLoading = false,
  onKapClick,
}: KapDisclosuresProps) {
  if (isKapLoading) {
    return (
      <Card title="Son KAP Analizleri" className="min-h-[200px] md:col-span-3">
        <div className="space-y-4" aria-busy="true">
          <Skeleton variant="card" height="64px" />
          <Skeleton variant="card" height="64px" />
        </div>
      </Card>
    );
  }

  return (
    <Card title="Son KAP Analizleri" className="min-h-[200px] md:col-span-3">
      <div className="max-h-[300px] space-y-4 overflow-y-auto pr-2">
        {kapDisclosures?.map((kap, i) => (
          <div
            key={i}
            role="button"
            tabIndex={0}
            aria-label={`View KAP disclosure for ${kap.stock_code}`}
            className="focus-visible:ring-primary group flex cursor-pointer flex-col rounded border border-[rgba(255,255,255,0.03)] bg-[rgba(255,255,255,0.02)] p-3 transition-all duration-200 hover:-translate-y-0.5 hover:bg-[rgba(255,255,255,0.05)] hover:shadow-lg focus-visible:ring-2 focus-visible:outline-none"
            onClick={() => onKapClick?.(kap)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault();
                onKapClick?.(kap);
              }
            }}
          >
            <div className="mb-2 flex items-start justify-between">
              <div className="text-text-main group-hover:text-primary font-bold tracking-tight transition-colors">
                {kap.stock_code}
              </div>
              <span className="text-text-secondary text-xs">
                {new Date(kap.publish_date).toLocaleString('tr-TR', {
                  day: '2-digit',
                  month: 'short',
                  hour: '2-digit',
                  minute: '2-digit',
                })}
              </span>
            </div>
            {kap.sentiment && (
              <span
                className={`self-start rounded px-2 py-1 text-xs font-semibold ${
                  kap.sentiment === 'POSITIVE'
                    ? 'bg-success/10 text-success'
                    : kap.sentiment === 'NEGATIVE'
                      ? 'bg-danger/10 text-danger'
                      : 'text-text-muted bg-white/10'
                }`}
              >
                {kap.sentiment}
              </span>
            )}
            <div className="text-text-main mt-2 text-sm font-semibold">{kap.subject}</div>
            <p className="text-text-secondary mt-1 line-clamp-2 text-xs">
              {kap.summary_tr || kap.summary}
            </p>
          </div>
        ))}
        {(!kapDisclosures || kapDisclosures.length === 0) && (
          <div className="text-text-muted flex flex-col items-center justify-center space-y-3 py-8">
            <FileText size={32} className="opacity-50" aria-hidden="true" />
            <span className="text-sm">Yeni KAP analizi oluştuğunda burada görünecek.</span>
          </div>
        )}
      </div>
    </Card>
  );
}
