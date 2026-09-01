import React from 'react';
import { Button } from '../../ui/Button';

export interface OptimizerResultsProps {
  optResult?: any;
  onApplyOptParams?: (params: any, studyId?: any) => void;
}

export function OptimizerResults({ optResult, onApplyOptParams }: OptimizerResultsProps) {
  if (!optResult) return null;

  return (
    <>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="font-bold text-white">
            {optResult.message || 'Optimizasyon Sonuçları'}
          </span>
          {optResult.id && (
            <span className="rounded bg-white/10 px-2 py-0.5 font-mono text-[10px] text-gray-300">
              ID: {optResult.id}
            </span>
          )}
        </div>
        <span
          className={
            optResult.is_statistically_significant
              ? 'text-[var(--color-success)]'
              : 'text-[var(--color-warning)]'
          }
        >
          {optResult.is_statistically_significant ? '🟢 Anlamlı Sonuç' : '🟡 Olasılık Faktörü'} (p=
          {optResult.p_value?.toFixed(4) || 'N/A'})
        </span>
      </div>

      {optResult.optimal_weights && (
        <div className="mb-6 rounded-lg border border-white/10 bg-black/30 p-4">
          <h4 className="mb-3 flex items-center gap-2 text-sm font-semibold text-white">
            <span>⚖️</span> HRP Optimal Portföy Ağırlıkları (Hierarchical Risk Parity)
          </h4>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4">
            {Object.entries((optResult.optimal_weights || {}) as Record<string, number>).map(
              ([asset, weight]) => (
                <div
                  key={asset}
                  className="flex flex-col justify-between rounded border border-white/5 bg-white/5 p-2.5"
                >
                  <div className="mb-1.5 flex items-center justify-between text-xs">
                    <span className="font-mono font-bold text-white">{asset}</span>
                    <span className="font-mono font-bold text-[var(--color-primary)]">
                      %{(Number(weight) * 100).toFixed(1)}
                    </span>
                  </div>
                  <div className="h-1.5 w-full overflow-hidden rounded-full bg-black/40">
                    <div
                      className="h-1.5 rounded-full bg-[var(--color-primary)]"
                      style={{ width: `${Math.min(100, Math.max(0, Number(weight) * 100))}%` }}
                    />
                  </div>
                </div>
              )
            )}
          </div>
        </div>
      )}

      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="bg-black/20 text-xs text-[var(--color-text-secondary)] uppercase">
            <tr>
              <th className="px-4 py-2">Sıra</th>
              <th className="px-4 py-2">Strateji Parametreleri</th>
              <th className="px-4 py-2">Getiri</th>
              <th className="px-4 py-2">Hedef Skor ({optResult.objective || 'Sharpe'})</th>
              <th className="px-4 py-2">Maks DD</th>
              <th className="px-4 py-2">İşlem Sayısı</th>
              <th className="px-4 py-2">İşlem</th>
            </tr>
          </thead>
          <tbody>
            {optResult.top_candidates?.map((cand: any, idx: number) => {
              const p = cand.params || {};
              const scoreVal =
                cand.score !== undefined ? cand.score : (cand.sharpe_ratio ?? cand.sharpe ?? 0);
              const returnVal = cand.return_pct ?? 0;
              const maxDdVal = cand.max_drawdown_pct ?? cand.max_dd_pct ?? 0;
              const tradesVal =
                cand.total_trades ?? cand.total_trades_executed ?? cand.trades_count ?? '-';
              return (
                <tr key={idx} className="border-b border-white/5 hover:bg-white/5">
                  <td className="px-4 py-2 font-bold text-[var(--color-success)]">#{idx + 1}</td>
                  <td className="px-4 py-2 text-white">
                    <div className="flex flex-col font-mono text-xs">
                      <span>
                        RSI: {p.rsi_oversold ?? 30} | Dip: {p.dip_buy_atr_multiplier ?? 2.0}x | Kar:{' '}
                        {p.profit_take_atr_multiplier ?? 3.0}x
                      </span>
                      <span className="text-[11px] text-gray-400">
                        Kar Oranı: %{((p.profit_take_ratio ?? 0.5) * 100).toFixed(0)} | Bekleme:{' '}
                        {p.cooldown_days ?? 3}g | Trend:{' '}
                        {p.enable_trend_filter !== false ? 'Açık' : 'Kapalı'}
                      </span>
                    </div>
                  </td>
                  <td className="px-4 py-2 font-bold text-[var(--color-success)]">
                    %{returnVal.toFixed(1)}
                  </td>
                  <td className="px-4 py-2 font-bold text-[var(--color-primary)]">
                    {Number(scoreVal).toFixed(2)}
                  </td>
                  <td className="px-4 py-2 text-[var(--color-danger)]">%{maxDdVal.toFixed(1)}</td>
                  <td className="px-4 py-2 font-mono text-gray-300">{tradesVal}</td>
                  <td className="px-4 py-2">
                    <Button
                      size="sm"
                      variant="primary"
                      className="py-1 text-xs"
                      onClick={() => onApplyOptParams?.(p, optResult.id)}
                    >
                      Uygula & Test Et
                    </Button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </>
  );
}
