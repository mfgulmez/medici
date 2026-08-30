import React from 'react';
import { Card, CardValue } from '../../ui/Card';
import { TradingChart } from '../../ui/TradingChart';
import { TradeLogTable } from '../../ui/TradeLogTable';
import { Heatmap } from '../../ui/Heatmap';
import { ReturnStats } from '../../ui/ReturnStats';
import { UnderwaterChart } from '../../ui/UnderwaterChart';
import { Button } from '../../ui/Button';
import { useExportBacktest } from '../../../hooks/useBacktest';

import { motion } from 'framer-motion';

export function StandardResults({ activeResult }) {
  const exportMutation = useExportBacktest();

  if (!activeResult) return null;

  const formatMoney = (val) => parseFloat(val || 0).toLocaleString('tr-TR', { style: 'currency', currency: 'TRY' });

  const container = {
    hidden: { opacity: 0 },
    show: {
      opacity: 1,
      transition: {
        staggerChildren: 0.1
      }
    }
  };

  const item = {
    hidden: { opacity: 0, y: 20 },
    show: { opacity: 1, y: 0, transition: { duration: 0.4, ease: [0.25, 0.46, 0.45, 0.94] } }
  };

  const handleExportCsv = () => {
    if (!activeResult || !activeResult.trade_log) return;
    exportMutation.mutate({ trades: activeResult.trade_log }, {
      onSuccess: (data) => {
        const url = window.URL.createObjectURL(new Blob([data]));
        const link = document.createElement('a');
        link.href = url;
        link.setAttribute('download', 'backtest_trades.csv');
        document.body.appendChild(link);
        link.click();
        link.parentNode.removeChild(link);
      },
      onError: (err) => {
        console.error("Export failed:", err);
      }
    });
  };

  return (
    <motion.div variants={container} initial="hidden" animate="show" className="space-y-6">
      {activeResult.config && (
        <motion.div variants={item} className="p-3 rounded-lg bg-black/30 border border-white/10 flex flex-wrap items-center justify-between gap-2 text-xs">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-gray-400 font-medium">Strateji:</span>
            {activeResult.config.rsi_oversold && (
              <span className="px-2 py-0.5 rounded bg-white/5 border border-white/10 text-white font-mono">
                RSI: {activeResult.config.rsi_oversold}
              </span>
            )}
            {activeResult.config.dip_buy_atr_multiplier && (
              <span className="px-2 py-0.5 rounded bg-white/5 border border-white/10 text-white font-mono">
                Dip ATR: {activeResult.config.dip_buy_atr_multiplier}x
              </span>
            )}
            {activeResult.config.profit_take_atr_multiplier && (
              <span className="px-2 py-0.5 rounded bg-white/5 border border-white/10 text-white font-mono">
                Kâr ATR: {activeResult.config.profit_take_atr_multiplier}x
              </span>
            )}
            {activeResult.config.enable_trend_filter && (
              <span className="px-2 py-0.5 rounded bg-white/5 border border-white/10 text-white font-mono">
                SMA: {activeResult.config.sma_short ?? 50}/{activeResult.config.sma_long ?? 200}
              </span>
            )}
            {activeResult.config.enable_trailing_stop && (
              <span className="px-2 py-0.5 rounded bg-white/5 border border-white/10 text-white font-mono">
                İzleyen Stop: {activeResult.config.trailing_stop_atr_multiplier ?? 2.5}x
              </span>
            )}
            {activeResult.config.profit_take_ratio !== null && activeResult.config.profit_take_ratio !== undefined && (
              <span className="px-2 py-0.5 rounded bg-white/5 border border-white/10 text-white font-mono">
                Kâr Oranı: %{(activeResult.config.profit_take_ratio * 100).toFixed(0)}
              </span>
            )}
            {activeResult.config.cooldown_days && (
              <span className="px-2 py-0.5 rounded bg-white/5 border border-white/10 text-white font-mono">
                Bekleme: {activeResult.config.cooldown_days}g
              </span>
            )}
            {activeResult.config.risk_free_rate !== null && activeResult.config.risk_free_rate !== undefined && (
              <span className="px-2 py-0.5 rounded bg-white/5 border border-white/10 text-white font-mono">
                Faiz: %{(Number(activeResult.config.risk_free_rate) * 100).toFixed(1)} (Dinamik TCMB)
              </span>
            )}
            {activeResult.config.inflation_annual_rate !== null && activeResult.config.inflation_annual_rate !== undefined && (
              <span className="px-2 py-0.5 rounded bg-white/5 border border-white/10 text-white font-mono">
                Enflasyon: %{(Number(activeResult.config.inflation_annual_rate) * 100).toFixed(1)}
              </span>
            )}
          </div>
          {activeResult.config.source_optimization_id && (
            <span className="px-2.5 py-1 rounded bg-[var(--color-warning)]/15 border border-[var(--color-warning)]/30 text-[var(--color-warning)] font-mono font-medium flex items-center gap-1.5">
              <span>⚡</span>
              <span>Kaynak Optimizasyon: {activeResult.config.source_optimization_id}</span>
            </span>
          )}
        </motion.div>
      )}

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <motion.div variants={item}>
          <Card title="Total Return (Nominal)">
            <CardValue subtitle={formatMoney((activeResult.final_value ?? activeResult.metrics?.final_value) || 0)} className={(activeResult.return_pct ?? activeResult.total_return_pct) >= 0 ? 'text-[var(--color-success)]' : 'text-[var(--color-danger)]'}>
              {(activeResult.return_pct ?? activeResult.total_return_pct) >= 0 ? '+' : ''}{(activeResult.return_pct ?? activeResult.total_return_pct ?? 0).toFixed(2)}%
            </CardValue>
          </Card>
        </motion.div>
        <motion.div variants={item}>
          <Card title="Real Return (Inflation Adj)">
            <CardValue className={(activeResult.real_total_return_pct ?? 0) >= 0 ? 'text-[var(--color-success)]' : 'text-[var(--color-danger)]'}>
              {(activeResult.real_total_return_pct ?? 0) >= 0 ? '+' : ''}{(activeResult.real_total_return_pct ?? 0).toFixed(2)}%
            </CardValue>
          </Card>
        </motion.div>
        <motion.div variants={item}>
          <Card title="CAGR (Nominal)">
            <CardValue className={(activeResult.cagr ?? activeResult.metrics?.cagr) >= 0 ? 'text-[var(--color-success)]' : 'text-[var(--color-danger)]'}>
              {(activeResult.cagr ?? activeResult.metrics?.cagr) >= 0 ? '+' : ''}{((activeResult.cagr ?? activeResult.metrics?.cagr ?? 0) * 100).toFixed(2)}%
            </CardValue>
          </Card>
        </motion.div>
        <motion.div variants={item}>
          <Card title="Max Drawdown">
            <CardValue className="text-[var(--color-danger)]">{((activeResult.max_dd_pct ?? activeResult.max_drawdown_pct ?? 0)).toFixed(2)}%</CardValue>
          </Card>
        </motion.div>
      </div>

      {/* Performance Attribution & Friction Row (Ticket 13 / ADR 0011) */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <motion.div variants={item}>
          <Card title="Strateji Alfası (Pure Trading)">
            <CardValue className={(activeResult.pure_trading_return_pct ?? activeResult.return_pct ?? 0) >= 0 ? 'text-[var(--color-success)]' : 'text-[var(--color-danger)]'}>
              {(activeResult.pure_trading_return_pct ?? activeResult.return_pct ?? 0) >= 0 ? '+' : ''}{(activeResult.pure_trading_return_pct ?? activeResult.return_pct ?? 0).toFixed(2)}%
            </CardValue>
          </Card>
        </motion.div>
        <motion.div variants={item}>
          <Card title="Nakit Neması (PPF Overlay)">
            <CardValue className={(activeResult.cash_yield_return_pct ?? 0) >= 0 ? 'text-blue-400' : 'text-amber-400'}>
              {(activeResult.cash_yield_return_pct ?? 0) >= 0 ? '+' : ''}{(activeResult.cash_yield_return_pct ?? 0).toFixed(2)}%
            </CardValue>
          </Card>
        </motion.div>
        <motion.div variants={item}>
          <Card title="Vergi Yükü (Stopaj Drag)">
            <CardValue 
              subtitle={activeResult.total_stopaj_paid ? `Ödenen Stopaj: ${formatMoney(activeResult.total_stopaj_paid)}` : 'Stopaj Kesintisi Yok'}
              className="text-amber-400"
            >
              {activeResult.tax_drag_pct !== null && activeResult.tax_drag_pct !== undefined ? `${activeResult.tax_drag_pct.toFixed(2)}%` : '0.00%'}
            </CardValue>
          </Card>
        </motion.div>
        <motion.div variants={item}>
          <Card title="Toplam Komisyon">
            <CardValue className="text-gray-300">
              {formatMoney(activeResult.total_commissions_paid ?? 0)}
            </CardValue>
          </Card>
        </motion.div>
      </div>

      {/* Quantitative Risk Metrics & Performance Ratios Row */}
      <div className="grid grid-cols-2 md:grid-cols-6 gap-3">
        <motion.div variants={item}>
          <Card title="Sharpe">
            <CardValue className="text-[var(--color-primary)] font-bold text-base">
              {(activeResult.sharpe_ratio ?? 0).toFixed(2)}
            </CardValue>
          </Card>
        </motion.div>
        <motion.div variants={item}>
          <Card title="Sortino">
            <CardValue className="text-emerald-400 font-bold text-base">
              {(activeResult.sortino_ratio ?? 0).toFixed(2)}
            </CardValue>
          </Card>
        </motion.div>
        <motion.div variants={item}>
          <Card title="Calmar">
            <CardValue className="text-cyan-400 font-bold text-base">
              {(activeResult.calmar_ratio ?? 0).toFixed(2)}
            </CardValue>
          </Card>
        </motion.div>
        <motion.div variants={item}>
          <Card title="Profit Factor">
            <CardValue className="text-purple-400 font-bold text-base">
              {(activeResult.profit_factor ?? 0).toFixed(2)}
            </CardValue>
          </Card>
        </motion.div>
        <motion.div variants={item}>
          <Card title="Kazanma Oranı">
            <CardValue className="text-amber-400 font-bold text-base">
              %{((activeResult.win_rate ?? 0) * 100).toFixed(1)}
            </CardValue>
          </Card>
        </motion.div>
        <motion.div variants={item}>
          <Card title="Toplam İşlem">
            <CardValue className="text-white font-mono text-base">
              {activeResult.total_trades ?? activeResult.total_trades_executed ?? '-'}
            </CardValue>
          </Card>
        </motion.div>
      </div>

      <Card title="Equity Curve (Portfolio Value)" className="min-h-[400px]">
        <div className="w-full h-auto mt-4">
          {activeResult.daily_snapshots && activeResult.daily_snapshots.length > 0 ? (
            <>
              <TradingChart 
                data={activeResult.daily_snapshots} 
                trades={activeResult.trade_log || []} 
                height={350} 
              />
              <div className="mt-4 pt-4 border-t border-white/10">
                <h4 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-2">Drawdown (Underwater)</h4>
                <UnderwaterChart data={activeResult.daily_snapshots} height={150} />
              </div>
            </>
          ) : (
            <div className="w-full h-full flex items-center justify-center text-[var(--color-text-muted)]">Chart Data Unavailable</div>
          )}
        </div>
      </Card>
      
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <Card title="Aylık Getiri (Heatmap)">
          <Heatmap data={activeResult.monthly_returns} />
        </Card>
        <Card title="Getiri Dağılımı ve İstatistikler">
          <ReturnStats data={activeResult.return_distribution} />
        </Card>
      </div>
      
      <Card 
        title="İşlem Geçmişi"
        titleAction={
          <Button 
            variant="secondary" 
            onClick={handleExportCsv} 
            disabled={exportMutation.isPending || !activeResult?.trade_log?.length}
            className="text-xs py-1"
          >
            {exportMutation.isPending ? 'Dışa Aktarılıyor...' : 'CSV İndir'}
          </Button>
        }
      >
        <TradeLogTable trades={activeResult.trade_log} />
      </Card>
    </motion.div>
  );
}
