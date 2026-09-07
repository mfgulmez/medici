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
          <div key={i} className="border-border-subtle bg-surface-card rounded-xl border p-3.5">
            <Skeleton variant="line" className="mb-2 h-3 w-3/4" />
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
      <div className="border-border-card bg-surface-card hover:bg-surface-card-hover rounded-xl border p-3.5 transition-colors">
        <div className="text-2xs text-text-secondary mb-1 font-bold tracking-wider uppercase">
          Ortalama Getiri (Günlük)
        </div>
        <div
          className={`font-heading text-lg font-bold ${mean >= 0 ? 'text-success' : 'text-danger'}`}
        >
          {(mean * 100).toFixed(2)}%
        </div>
      </div>
      <div className="border-border-card bg-surface-card hover:bg-surface-card-hover rounded-xl border p-3.5 transition-colors">
        <div className="text-2xs text-text-secondary mb-1 font-bold tracking-wider uppercase">
          Standart Sapma
        </div>
        <div className="font-heading text-text-main text-lg font-bold">
          {(std * 100).toFixed(2)}%
        </div>
      </div>
      <div className="border-border-card bg-surface-card hover:bg-surface-card-hover rounded-xl border p-3.5 transition-colors">
        <div className="text-2xs text-text-secondary mb-1 font-bold tracking-wider uppercase">
          Çarpıklık (Skewness)
        </div>
        <div
          className={`font-heading text-lg font-bold ${skewness >= 0 ? 'text-success' : 'text-danger'}`}
        >
          {skewness.toFixed(2)}
        </div>
      </div>
      <div className="border-border-card bg-surface-card hover:bg-surface-card-hover rounded-xl border p-3.5 transition-colors">
        <div className="text-2xs text-text-secondary mb-1 font-bold tracking-wider uppercase">
          Basıklık (Kurtosis)
        </div>
        <div className="font-heading text-text-main text-lg font-bold">{kurtosis.toFixed(2)}</div>
      </div>
      <div className="border-border-card bg-surface-card hover:bg-surface-card-hover rounded-xl border p-3.5 transition-colors">
        <div className="text-2xs text-text-secondary mb-1 font-bold tracking-wider uppercase">
          VaR %5 (Kötü Senaryo)
        </div>
        <div className="font-heading text-danger text-lg font-bold">{(p5 * 100).toFixed(2)}%</div>
      </div>
      <div className="border-border-card bg-surface-card hover:bg-surface-card-hover rounded-xl border p-3.5 transition-colors">
        <div className="text-2xs text-text-secondary mb-1 font-bold tracking-wider uppercase">
          P95 (İyi Senaryo)
        </div>
        <div className="font-heading text-success text-lg font-bold">{(p95 * 100).toFixed(2)}%</div>
      </div>
    </div>
  );
}
