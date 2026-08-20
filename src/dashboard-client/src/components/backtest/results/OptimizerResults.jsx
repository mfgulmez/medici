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
      <div className="overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="text-xs text-[var(--color-text-secondary)] uppercase bg-black/20">
            <tr>
              <th className="px-4 py-2">Sıra</th>
              <th className="px-4 py-2">RSI / Dip ATR / Kar Al ATR</th>
              <th className="px-4 py-2">Getiri</th>
              <th className="px-4 py-2">Sharpe</th>
              <th className="px-4 py-2">Maks DD</th>
              <th className="px-4 py-2">İşlem</th>
            </tr>
          </thead>
          <tbody>
            {optResult.top_candidates?.map((cand, idx) => {
              const p = cand.params || {};
              return (
                <tr key={idx} className="border-b border-white/5 hover:bg-white/5">
                  <td className="px-4 py-2 font-bold text-[var(--color-success)]">#{idx + 1}</td>
                  <td className="px-4 py-2 text-white">{p.rsi_oversold || 25} / {p.dip_buy_atr_multiplier || 2.0}x / {p.profit_take_atr_multiplier || 3.0}x</td>
                  <td className="px-4 py-2 text-[var(--color-success)] font-bold">%{(cand.return_pct || 0).toFixed(1)}</td>
                  <td className="px-4 py-2 text-[var(--color-primary)] font-bold">{(cand.sharpe_ratio || cand.sharpe || 0).toFixed(2)}</td>
                  <td className="px-4 py-2 text-[var(--color-danger)]">%{(cand.max_drawdown_pct || cand.max_dd_pct || 0).toFixed(1)}</td>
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
