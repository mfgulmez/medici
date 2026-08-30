import React from 'react';
import { Button } from '../../ui/Button';

export function OptimizerResults({ optResult, onApplyOptParams }) {
  if (!optResult) return null;

  return (
    <>
      <div className="mb-4 flex flex-wrap justify-between items-center gap-2">
        <div className="flex items-center gap-2">
          <span className="text-white font-bold">{optResult.message || 'Optimizasyon Sonuçları'}</span>
          {optResult.id && (
            <span className="text-[10px] bg-white/10 text-gray-300 font-mono px-2 py-0.5 rounded">
              ID: {optResult.id}
            </span>
          )}
        </div>
        <span className={optResult.is_statistically_significant ? 'text-[var(--color-success)]' : 'text-[var(--color-warning)]'}>
          {optResult.is_statistically_significant ? '🟢 Anlamlı Sonuç' : '🟡 Olasılık Faktörü'} (p={optResult.p_value?.toFixed(4) || 'N/A'})
        </span>
      </div>

      {optResult.optimal_weights && (
        <div className="mb-6 p-4 rounded-lg bg-black/30 border border-white/10">
          <h4 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
            <span>⚖️</span> HRP Optimal Portföy Ağırlıkları (Hierarchical Risk Parity)
          </h4>
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-3">
            {Object.entries(optResult.optimal_weights).map(([asset, weight]) => (
              <div key={asset} className="p-2.5 rounded bg-white/5 border border-white/5 flex flex-col justify-between">
                <div className="flex justify-between items-center text-xs mb-1.5">
                  <span className="font-bold text-white font-mono">{asset}</span>
                  <span className="text-[var(--color-primary)] font-bold font-mono">%{(weight * 100).toFixed(1)}</span>
                </div>
                <div className="w-full bg-black/40 rounded-full h-1.5 overflow-hidden">
                  <div
                    className="bg-[var(--color-primary)] h-1.5 rounded-full"
                    style={{ width: `${Math.min(100, Math.max(0, weight * 100))}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="text-xs text-[var(--color-text-secondary)] uppercase bg-black/20">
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
            {optResult.top_candidates?.map((cand, idx) => {
              const p = cand.params || {};
              const scoreVal = cand.score !== undefined ? cand.score : (cand.sharpe_ratio ?? cand.sharpe ?? 0);
              const returnVal = cand.return_pct ?? 0;
              const maxDdVal = cand.max_drawdown_pct ?? cand.max_dd_pct ?? 0;
              const tradesVal = cand.total_trades ?? cand.total_trades_executed ?? cand.trades_count ?? '-';
              return (
                <tr key={idx} className="border-b border-white/5 hover:bg-white/5">
                  <td className="px-4 py-2 font-bold text-[var(--color-success)]">#{idx + 1}</td>
                  <td className="px-4 py-2 text-white">
                    <div className="flex flex-col text-xs font-mono">
                      <span>RSI: {p.rsi_oversold ?? 30} | Dip: {p.dip_buy_atr_multiplier ?? 2.0}x | Kar: {p.profit_take_atr_multiplier ?? 3.0}x</span>
                      <span className="text-gray-400 text-[11px]">
                        Kar Oranı: %{((p.profit_take_ratio ?? 0.50) * 100).toFixed(0)} | Bekleme: {p.cooldown_days ?? 3}g | Trend: {p.enable_trend_filter !== false ? 'Açık' : 'Kapalı'}
                      </span>
                    </div>
                  </td>
                  <td className="px-4 py-2 text-[var(--color-success)] font-bold">%{returnVal.toFixed(1)}</td>
                  <td className="px-4 py-2 text-[var(--color-primary)] font-bold">{Number(scoreVal).toFixed(2)}</td>
                  <td className="px-4 py-2 text-[var(--color-danger)]">%{maxDdVal.toFixed(1)}</td>
                  <td className="px-4 py-2 text-gray-300 font-mono">{tradesVal}</td>
                  <td className="px-4 py-2">
                    <Button
                      size="sm"
                      variant="primary"
                      className="text-xs py-1"
                      onClick={() => onApplyOptParams(p, optResult.id)}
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
