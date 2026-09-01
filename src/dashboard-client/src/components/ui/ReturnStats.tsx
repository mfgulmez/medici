import React from 'react';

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
}

export function ReturnStats({ data }: ReturnStatsProps) {
  if (!data) return <div className="text-sm text-gray-400">Veri bulunamadı.</div>;

  const mean = data.mean ?? 0;
  const std = data.std ?? 0;
  const skewness = data.skewness ?? 0;
  const kurtosis = data.kurtosis ?? 0;
  const p5 = data.p5 ?? 0;
  const p95 = data.p95 ?? 0;

  return (
    <div className="grid w-full grid-cols-2 gap-4 md:grid-cols-3">
      <div className="rounded border border-white/5 bg-black/20 p-3">
        <div className="mb-1 text-xs text-[var(--color-text-secondary)] uppercase">
          Ortalama Getiri (Günlük)
        </div>
        <div className={`text-lg font-bold ${mean >= 0 ? 'text-green-500' : 'text-red-500'}`}>
          {(mean * 100).toFixed(2)}%
        </div>
      </div>
      <div className="rounded border border-white/5 bg-black/20 p-3">
        <div className="mb-1 text-xs text-[var(--color-text-secondary)] uppercase">
          Standart Sapma
        </div>
        <div className="text-lg font-bold text-white">{(std * 100).toFixed(2)}%</div>
      </div>
      <div className="rounded border border-white/5 bg-black/20 p-3">
        <div className="mb-1 text-xs text-[var(--color-text-secondary)] uppercase">
          Çarpıklık (Skewness)
        </div>
        <div className={`text-lg font-bold ${skewness >= 0 ? 'text-green-500' : 'text-red-500'}`}>
          {skewness.toFixed(2)}
        </div>
      </div>
      <div className="rounded border border-white/5 bg-black/20 p-3">
        <div className="mb-1 text-xs text-[var(--color-text-secondary)] uppercase">
          Basıklık (Kurtosis)
        </div>
        <div className="text-lg font-bold text-white">{kurtosis.toFixed(2)}</div>
      </div>
      <div className="rounded border border-white/5 bg-black/20 p-3">
        <div className="mb-1 text-xs text-[var(--color-text-secondary)] uppercase">
          Var %5 (Kötü Senaryo)
        </div>
        <div className="text-lg font-bold text-red-500">{(p5 * 100).toFixed(2)}%</div>
      </div>
      <div className="rounded border border-white/5 bg-black/20 p-3">
        <div className="mb-1 text-xs text-[var(--color-text-secondary)] uppercase">
          P95 (İyi Senaryo)
        </div>
        <div className="text-lg font-bold text-green-500">{(p95 * 100).toFixed(2)}%</div>
      </div>
    </div>
  );
}
