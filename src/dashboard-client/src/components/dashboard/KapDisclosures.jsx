import React from 'react';
import { Card } from '../ui/Card';
import { FileText } from 'lucide-react';
import { Skeleton } from '../ui/Skeleton';

export function KapDisclosures({ kapDisclosures, isKapLoading, onKapClick }) {
  if (isKapLoading) {
    return (
      <Card title="Son KAP Analizleri" className="md:col-span-3 min-h-[200px]">
        <div className="space-y-4" aria-busy="true">
          <Skeleton variant="card" height="64px" />
          <Skeleton variant="card" height="64px" />
        </div>
      </Card>
    );
  }

  return (
    <Card title="Son KAP Analizleri" className="md:col-span-3 min-h-[200px]">
      <div className="space-y-4 max-h-[300px] overflow-y-auto pr-2">
        {kapDisclosures?.map((kap, i) => (
          <div 
            key={i} 
            role="button"
            tabIndex={0}
            aria-label={`View KAP disclosure for ${kap.stock_code}`}
            className="p-3 bg-[rgba(255,255,255,0.02)] border border-[rgba(255,255,255,0.03)] rounded flex flex-col cursor-pointer hover:bg-[rgba(255,255,255,0.05)] transition-all duration-200 group hover:-translate-y-0.5 hover:shadow-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]" 
            onClick={() => onKapClick(kap)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault();
                onKapClick(kap);
              }
            }}
          >
            <div className="flex justify-between items-start mb-2">
              <div className="font-bold text-[var(--color-text-main)] group-hover:text-[var(--color-primary)] transition-colors tracking-tight">{kap.stock_code}</div>
              <span className="text-xs text-[var(--color-text-secondary)]">{new Date(kap.publish_date).toLocaleString('tr-TR', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' })}</span>
            </div>
            {kap.sentiment && (
              <span className={`text-xs px-2 py-1 rounded font-semibold self-start ${
                kap.sentiment === 'POSITIVE' ? 'bg-[var(--color-success)]/10 text-[var(--color-success)]' : 
                kap.sentiment === 'NEGATIVE' ? 'bg-[var(--color-danger)]/10 text-[var(--color-danger)]' : 
                'bg-white/10 text-[var(--color-text-muted)]'
              }`}>
                {kap.sentiment}
              </span>
            )}
            <div className="text-sm font-semibold text-[var(--color-text-main)] mt-2">{kap.subject}</div>
            <p className="text-xs text-[var(--color-text-secondary)] line-clamp-2 mt-1">{kap.summary_tr || kap.summary}</p>
          </div>
        ))}
        {(!kapDisclosures || kapDisclosures.length === 0) && (
          <div className="flex flex-col items-center justify-center py-8 text-[var(--color-text-muted)] space-y-3">
            <FileText size={32} className="opacity-50" aria-hidden="true" />
            <span className="text-sm">Yeni KAP analizi oluştuğunda burada görünecek.</span>
          </div>
        )}
      </div>
    </Card>
  );
}
