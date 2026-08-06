import React from 'react';
import { Card, CardValue } from './Card';

export function ReturnStats({ data }) {
  if (!data) return <div className="text-gray-400 text-sm">Veri bulunamadı.</div>;

  return (
    <div className="grid grid-cols-2 md:grid-cols-3 gap-4 w-full">
      <div className="bg-black/20 p-3 rounded border border-white/5">
        <div className="text-xs text-[var(--color-text-secondary)] mb-1 uppercase">Ortalama Getiri (Günlük)</div>
        <div className={`text-lg font-bold ${data.mean >= 0 ? 'text-green-500' : 'text-red-500'}`}>
          {(data.mean * 100).toFixed(2)}%
        </div>
      </div>
      <div className="bg-black/20 p-3 rounded border border-white/5">
        <div className="text-xs text-[var(--color-text-secondary)] mb-1 uppercase">Standart Sapma</div>
        <div className="text-lg font-bold text-white">
          {(data.std * 100).toFixed(2)}%
        </div>
      </div>
      <div className="bg-black/20 p-3 rounded border border-white/5">
        <div className="text-xs text-[var(--color-text-secondary)] mb-1 uppercase">Çarpıklık (Skewness)</div>
        <div className={`text-lg font-bold ${data.skewness >= 0 ? 'text-green-500' : 'text-red-500'}`}>
          {data.skewness.toFixed(2)}
        </div>
      </div>
      <div className="bg-black/20 p-3 rounded border border-white/5">
        <div className="text-xs text-[var(--color-text-secondary)] mb-1 uppercase">Basıklık (Kurtosis)</div>
        <div className="text-lg font-bold text-white">
          {data.kurtosis.toFixed(2)}
        </div>
      </div>
      <div className="bg-black/20 p-3 rounded border border-white/5">
        <div className="text-xs text-[var(--color-text-secondary)] mb-1 uppercase">Var %5 (Kötü Senaryo)</div>
        <div className="text-lg font-bold text-red-500">
          {(data.p5 * 100).toFixed(2)}%
        </div>
      </div>
      <div className="bg-black/20 p-3 rounded border border-white/5">
        <div className="text-xs text-[var(--color-text-secondary)] mb-1 uppercase">P95 (İyi Senaryo)</div>
        <div className="text-lg font-bold text-green-500">
          {(data.p95 * 100).toFixed(2)}%
        </div>
      </div>
    </div>
  );
}
