import React from 'react';
import { Skeleton } from './Skeleton';
import { StateView } from './StateView';

export interface ReturnStatsData {
  mean?: number;
  std?: number;
  skewness?: number;
  kurtosis?: number;
  p5?: number;
  p95?: number;
}

export interface ReturnStatsProps {
  data?: ReturnStatsData | null;
  isLoading?: boolean;
}

export function ReturnStats({ data, isLoading = false }: ReturnStatsProps) {
  if (isLoading) {
    return (
      <div className="grid w-full grid-cols-2 gap-4 md:grid-cols-3">
        {Array.from({ length: 6 }).map((_, i) => (
          <div key={i} className="rounded-xl border border-border-subtle bg-surface-card p-3.5">
            <Skeleton variant="line" className="h-3 w-3/4 mb-2" />
            <Skeleton variant="line" className="h-6 w-1/2" />
          </div>
        ))}
      </div>
    );
  }

  if (!data) {
    return (
      <StateView
        isEmpty
        emptyTitle="İstatistik Bulunamadı"
        emptyMessage="Hesaplanan getiri istatistiği mevcut değil."
      >
        <div />
      </StateView>
    );
  }

  const mean = data.mean ?? 0;
  const std = data.std ?? 0;
  const skewness = data.skewness ?? 0;
  const kurtosis = data.kurtosis ?? 0;
  const p5 = data.p5 ?? 0;
  const p95 = data.p95 ?? 0;

  return (
    <div className="grid w-full grid-cols-2 gap-4 md:grid-cols-3">
      <div className="rounded-xl border border-border-card bg-surface-card hover:bg-surface-card-hover p-3.5 transition-colors">
        <div className="mb-1 text-2xs font-bold tracking-wider text-text-secondary uppercase">
          Ortalama Getiri (Günlük)
        </div>
        <div className={`font-heading text-lg font-bold ${mean >= 0 ? 'text-success' : 'text-danger'}`}>
          {(mean * 100).toFixed(2)}%
        </div>
      </div>
      <div className="rounded-xl border border-border-card bg-surface-card hover:bg-surface-card-hover p-3.5 transition-colors">
        <div className="mb-1 text-2xs font-bold tracking-wider text-text-secondary uppercase">
          Standart Sapma
        </div>
        <div className="font-heading text-lg font-bold text-text-main">{(std * 100).toFixed(2)}%</div>
      </div>
      <div className="rounded-xl border border-border-card bg-surface-card hover:bg-surface-card-hover p-3.5 transition-colors">
        <div className="mb-1 text-2xs font-bold tracking-wider text-text-secondary uppercase">
          Çarpıklık (Skewness)
        </div>
        <div className={`font-heading text-lg font-bold ${skewness >= 0 ? 'text-success' : 'text-danger'}`}>
          {skewness.toFixed(2)}
        </div>
      </div>
      <div className="rounded-xl border border-border-card bg-surface-card hover:bg-surface-card-hover p-3.5 transition-colors">
        <div className="mb-1 text-2xs font-bold tracking-wider text-text-secondary uppercase">
          Basıklık (Kurtosis)
        </div>
        <div className="font-heading text-lg font-bold text-text-main">{kurtosis.toFixed(2)}</div>
      </div>
      <div className="rounded-xl border border-border-card bg-surface-card hover:bg-surface-card-hover p-3.5 transition-colors">
        <div className="mb-1 text-2xs font-bold tracking-wider text-text-secondary uppercase">
          VaR %5 (Kötü Senaryo)
        </div>
        <div className="font-heading text-lg font-bold text-danger">{(p5 * 100).toFixed(2)}%</div>
      </div>
      <div className="rounded-xl border border-border-card bg-surface-card hover:bg-surface-card-hover p-3.5 transition-colors">
        <div className="mb-1 text-2xs font-bold tracking-wider text-text-secondary uppercase">
          P95 (İyi Senaryo)
        </div>
        <div className="font-heading text-lg font-bold text-success">{(p95 * 100).toFixed(2)}%</div>
      </div>
    </div>
  );
}
