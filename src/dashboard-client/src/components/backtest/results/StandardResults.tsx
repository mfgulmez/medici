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
import type { Variants } from 'framer-motion';

export interface StandardResultsProps {
  activeResult?: any;
}

export function StandardResults({ activeResult }: StandardResultsProps) {
  const exportMutation = useExportBacktest();

  if (!activeResult) return null;

  const formatMoney = (val: any) =>
    parseFloat(val || 0).toLocaleString('tr-TR', { style: 'currency', currency: 'TRY' });

  const container: Variants = {
    hidden: { opacity: 0 },
    show: {
      opacity: 1,
      transition: {
        staggerChildren: 0.1,
      },
    },
  };

  const item: Variants = {
    hidden: { opacity: 0, y: 20 },
    show: {
      opacity: 1,
      y: 0,
      transition: { duration: 0.4, ease: [0.25, 0.46, 0.45, 0.94] as any },
    },
  };

  const handleExportCsv = () => {
    if (!activeResult || !activeResult.trade_log) return;
    exportMutation.mutate(
      { trades: activeResult.trade_log },
      {
        onSuccess: (data) => {
          const url = window.URL.createObjectURL(new Blob([data as any]));
          const link = document.createElement('a');
          link.href = url;
          link.setAttribute('download', 'backtest_trades.csv');
          document.body.appendChild(link);
          link.click();
          if (link.parentNode) {
            link.parentNode.removeChild(link);
          }
        },
        onError: (err) => {
          console.error('Export failed:', err);
        },
      }
    );
  };

  const snapshots =
    activeResult.daily_snapshots ||
    activeResult.snapshots ||
    activeResult.result?.daily_snapshots ||
    activeResult.metrics?.daily_snapshots ||
    [];

  return (
    <motion.div variants={container} initial="hidden" animate="show" className="space-y-6">
      {activeResult.config && (
        <motion.div
          variants={item}
          className="border-border-card bg-surface-card flex flex-wrap items-center justify-between gap-2 rounded-xl border p-3.5 text-xs"
        >
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-text-secondary font-medium">Strateji:</span>
            {activeResult.config.rsi_oversold && (
              <span className="border-border-subtle bg-surface-subtle text-text-main rounded-md border px-2 py-0.5 font-mono">
                RSI: {activeResult.config.rsi_oversold}
              </span>
            )}
            {activeResult.config.dip_buy_atr_multiplier && (
              <span className="border-border-subtle bg-surface-subtle text-text-main rounded-md border px-2 py-0.5 font-mono">
                Dip ATR: {activeResult.config.dip_buy_atr_multiplier}x
              </span>
            )}
            {activeResult.config.profit_take_atr_multiplier && (
              <span className="border-border-subtle bg-surface-subtle text-text-main rounded-md border px-2 py-0.5 font-mono">
                Kâr ATR: {activeResult.config.profit_take_atr_multiplier}x
              </span>
            )}
            {activeResult.config.enable_trend_filter && (
              <span className="border-border-subtle bg-surface-subtle text-text-main rounded-md border px-2 py-0.5 font-mono">
                SMA: {activeResult.config.sma_short ?? 50}/{activeResult.config.sma_long ?? 200}
              </span>
            )}
            {activeResult.config.enable_trailing_stop && (
              <span className="border-border-subtle bg-surface-subtle text-text-main rounded-md border px-2 py-0.5 font-mono">
                İzleyen Stop: {activeResult.config.trailing_stop_atr_multiplier ?? 2.5}x
              </span>
            )}
            {activeResult.config.profit_take_ratio !== null &&
              activeResult.config.profit_take_ratio !== undefined && (
                <span className="border-border-subtle bg-surface-subtle text-text-main rounded-md border px-2 py-0.5 font-mono">
                  Kâr Oranı: %{(activeResult.config.profit_take_ratio * 100).toFixed(0)}
                </span>
              )}
            {activeResult.config.cooldown_days && (
              <span className="border-border-subtle bg-surface-subtle text-text-main rounded-md border px-2 py-0.5 font-mono">
                Bekleme: {activeResult.config.cooldown_days}g
              </span>
            )}
            {activeResult.config.risk_free_rate !== null &&
              activeResult.config.risk_free_rate !== undefined && (
                <span className="border-border-subtle bg-surface-subtle text-text-main rounded-md border px-2 py-0.5 font-mono">
                  Faiz: %{(Number(activeResult.config.risk_free_rate) * 100).toFixed(1)} (Dinamik
                  TCMB)
                </span>
              )}
            {activeResult.config.inflation_annual_rate !== null &&
              activeResult.config.inflation_annual_rate !== undefined && (
                <span className="border-border-subtle bg-surface-subtle text-text-main rounded-md border px-2 py-0.5 font-mono">
                  Enflasyon: %{(Number(activeResult.config.inflation_annual_rate) * 100).toFixed(1)}
                </span>
              )}
          </div>
          {activeResult.config.source_optimization_id && (
            <span className="border-warning-border bg-warning-muted text-warning flex items-center gap-1.5 rounded-md border px-2.5 py-1 font-mono font-medium">
              <span>⚡</span>
              <span>Kaynak Optimizasyon: {activeResult.config.source_optimization_id}</span>
            </span>
          )}
        </motion.div>
      )}

      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <motion.div variants={item}>
          <Card title="Total Return (Nominal)">
            <CardValue
              subtitle={formatMoney(
                (activeResult.final_value ?? activeResult.metrics?.final_value) || 0
              )}
              className={
                (activeResult.return_pct ?? activeResult.total_return_pct) >= 0
                  ? 'text-success'
                  : 'text-danger'
              }
            >
              {(activeResult.return_pct ?? activeResult.total_return_pct) >= 0 ? '+' : ''}
              {(activeResult.return_pct ?? activeResult.total_return_pct ?? 0).toFixed(2)}%
            </CardValue>
          </Card>
        </motion.div>
        <motion.div variants={item}>
          <Card title="Real Return (Inflation Adj)">
            <CardValue
              className={
                (activeResult.real_total_return_pct ?? 0) >= 0 ? 'text-success' : 'text-danger'
              }
            >
              {(activeResult.real_total_return_pct ?? 0) >= 0 ? '+' : ''}
              {(activeResult.real_total_return_pct ?? 0).toFixed(2)}%
            </CardValue>
          </Card>
        </motion.div>
        <motion.div variants={item}>
          <Card title="CAGR (Nominal)">
            <CardValue
              className={
                (activeResult.cagr ?? activeResult.metrics?.cagr) >= 0
                  ? 'text-success'
                  : 'text-danger'
              }
            >
              {(activeResult.cagr ?? activeResult.metrics?.cagr) >= 0 ? '+' : ''}
              {((activeResult.cagr ?? activeResult.metrics?.cagr ?? 0) * 100).toFixed(2)}%
            </CardValue>
          </Card>
        </motion.div>
        <motion.div variants={item}>
          <Card title="Max Drawdown">
            <CardValue className="text-danger">
              {(activeResult.max_dd_pct ?? activeResult.max_drawdown_pct ?? 0).toFixed(2)}%
            </CardValue>
          </Card>
        </motion.div>
      </div>

      {/* Performance Attribution & Friction Row */}
      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <motion.div variants={item}>
          <Card title="Strateji Alfası (Pure Trading)">
            <CardValue
              className={
                (activeResult.pure_trading_return_pct ?? activeResult.return_pct ?? 0) >= 0
                  ? 'text-success'
                  : 'text-danger'
              }
            >
              {(activeResult.pure_trading_return_pct ?? activeResult.return_pct ?? 0) >= 0
                ? '+'
                : ''}
              {(activeResult.pure_trading_return_pct ?? activeResult.return_pct ?? 0).toFixed(2)}%
            </CardValue>
          </Card>
        </motion.div>
        <motion.div variants={item}>
          <Card title="Nakit Neması (PPF Overlay)">
            <CardValue
              className={
                (activeResult.cash_yield_return_pct ?? 0) >= 0 ? 'text-primary' : 'text-warning'
              }
            >
              {(activeResult.cash_yield_return_pct ?? 0) >= 0 ? '+' : ''}
              {(activeResult.cash_yield_return_pct ?? 0).toFixed(2)}%
            </CardValue>
          </Card>
        </motion.div>
        <motion.div variants={item}>
          <Card title="Vergi Yükü (Stopaj Drag)">
            <CardValue
              subtitle={
                activeResult.total_stopaj_paid
                  ? `Ödenen Stopaj: ${formatMoney(activeResult.total_stopaj_paid)}`
                  : 'Stopaj Kesintisi Yok'
              }
              className="text-warning"
            >
              {activeResult.tax_drag_pct !== null && activeResult.tax_drag_pct !== undefined
                ? `${activeResult.tax_drag_pct.toFixed(2)}%`
                : '0.00%'}
            </CardValue>
          </Card>
        </motion.div>
        <motion.div variants={item}>
          <Card title="Toplam Komisyon">
            <CardValue className="text-text-secondary">
              {formatMoney(activeResult.total_commissions_paid ?? 0)}
            </CardValue>
          </Card>
        </motion.div>
      </div>

      {/* Quantitative Risk Metrics & Performance Ratios Row */}
      <div className="grid grid-cols-2 gap-3 md:grid-cols-6">
        <motion.div variants={item}>
          <Card title="Sharpe">
            <CardValue className="text-primary text-base font-bold">
              {(activeResult.sharpe_ratio ?? 0).toFixed(2)}
            </CardValue>
          </Card>
        </motion.div>
        <motion.div variants={item}>
          <Card title="Sortino">
            <CardValue className="text-success text-base font-bold">
              {(activeResult.sortino_ratio ?? 0).toFixed(2)}
            </CardValue>
          </Card>
        </motion.div>
        <motion.div variants={item}>
          <Card title="Calmar">
            <CardValue className="text-info text-base font-bold">
              {(activeResult.calmar_ratio ?? 0).toFixed(2)}
            </CardValue>
          </Card>
        </motion.div>
        <motion.div variants={item}>
          <Card title="Profit Factor">
            <CardValue className="text-accent-purple text-base font-bold">
              {(activeResult.profit_factor ?? 0).toFixed(2)}
            </CardValue>
          </Card>
        </motion.div>
        <motion.div variants={item}>
          <Card title="Kazanma Oranı">
            <CardValue className="text-warning text-base font-bold">
              %{((activeResult.win_rate ?? 0) * 100).toFixed(1)}
            </CardValue>
          </Card>
        </motion.div>
        <motion.div variants={item}>
          <Card title="Toplam İşlem">
            <CardValue className="text-text-main font-mono text-base">
              {activeResult.total_trades ?? activeResult.total_trades_executed ?? '-'}
            </CardValue>
          </Card>
        </motion.div>
      </div>

      <Card title="Equity Curve (Portfolio Value)" className="min-h-[400px]">
        <div className="mt-4 h-auto w-full">
          {snapshots && snapshots.length > 0 ? (
            <>
              <TradingChart data={snapshots} trades={activeResult.trade_log || []} height={350} />
              <div className="border-border-subtle mt-4 border-t pt-4">
                <h4 className="text-2xs text-text-secondary mb-2 font-semibold tracking-wider uppercase">
                  Drawdown (Underwater)
                </h4>
                <UnderwaterChart data={snapshots} height={150} />
              </div>
            </>
          ) : (
            <div className="text-text-muted flex h-full w-full items-center justify-center text-xs">
              Grafik verisi bulunamadı
            </div>
          )}
        </div>
      </Card>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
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
            className="py-1 text-xs"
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
