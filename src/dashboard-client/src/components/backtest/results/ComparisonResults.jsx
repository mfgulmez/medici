import React from 'react';

export function ComparisonResults({ compareResult }) {
  if (!compareResult) return null;

  return (
    <div className="flex gap-4">
      <div className="flex-1 bg-black/20 p-4 border border-[var(--color-primary)] rounded">
        <h3 className="font-bold text-white mb-2">Backtest A</h3>
        <div className="space-y-1 text-sm">
          <div className="flex justify-between"><span className="text-gray-400">Return:</span> <span className="text-green-400">{compareResult.result_a?.total_return_pct?.toFixed(2)}%</span></div>
          <div className="flex justify-between"><span className="text-gray-400">Sharpe:</span> <span>{compareResult.result_a?.sharpe_ratio?.toFixed(2)}</span></div>
          <div className="flex justify-between"><span className="text-gray-400">Max DD:</span> <span className="text-red-400">{compareResult.result_a?.max_drawdown_pct?.toFixed(2)}%</span></div>
        </div>
      </div>
      <div className="flex-1 bg-black/20 p-4 border border-purple-500 rounded">
        <h3 className="font-bold text-white mb-2">Backtest B</h3>
        <div className="space-y-1 text-sm">
          <div className="flex justify-between"><span className="text-gray-400">Return:</span> <span className="text-green-400">{compareResult.result_b?.total_return_pct?.toFixed(2)}%</span></div>
          <div className="flex justify-between"><span className="text-gray-400">Sharpe:</span> <span>{compareResult.result_b?.sharpe_ratio?.toFixed(2)}</span></div>
          <div className="flex justify-between"><span className="text-gray-400">Max DD:</span> <span className="text-red-400">{compareResult.result_b?.max_drawdown_pct?.toFixed(2)}%</span></div>
        </div>
      </div>
    </div>
  );
}
