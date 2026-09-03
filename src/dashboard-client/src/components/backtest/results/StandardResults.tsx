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
          className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-border-card bg-surface-card p-3.5 text-xs"
        >
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-medium text-text-secondary">Strateji:</span>
            {activeResult.config.rsi_oversold && (
              <span className="rounded-md border border-border-subtle bg-surface-subtle px-2 py-0.5 font-mono text-text-main">
                RSI: {activeResult.config.rsi_oversold}
              </span>
            )}
            {activeResult.config.dip_buy_atr_multiplier && (
              <span className="rounded-md border border-border-subtle bg-surface-subtle px-2 py-0.5 font-mono text-text-main">
                Dip ATR: {activeResult.config.dip_buy_atr_multiplier}x
              </span>
            )}
            {activeResult.config.profit_take_atr_multiplier && (
              <span className="rounded-md border border-border-subtle bg-surface-subtle px-2 py-0.5 font-mono text-text-main">
                Kâr ATR: {activeResult.config.profit_take_atr_multiplier}x
              </span>
            )}
            {activeResult.config.enable_trend_filter && (
              <span className="rounded-md border border-border-subtle bg-surface-subtle px-2 py-0.5 font-mono text-text-main">
                SMA: {activeResult.config.sma_short ?? 50}/{activeResult.config.sma_long ?? 200}
              </span>
            )}
            {activeResult.config.enable_trailing_stop && (
              <span className="rounded-md border border-border-subtle bg-surface-subtle px-2 py-0.5 font-mono text-text-main">
                İzleyen Stop: {activeResult.config.trailing_stop_atr_multiplier ?? 2.5}x
              </span>
            )}
            {activeResult.config.profit_take_ratio !== null &&
              activeResult.config.profit_take_ratio !== undefined && (
                <span className="rounded-md border border-border-subtle bg-surface-subtle px-2 py-0.5 font-mono text-text-main">
                  Kâr Oranı: %{(activeResult.config.profit_take_ratio * 100).toFixed(0)}
                </span>
              )}
            {activeResult.config.cooldown_days && (
              <span className="rounded-md border border-border-subtle bg-surface-subtle px-2 py-0.5 font-mono text-text-main">
                Bekleme: {activeResult.config.cooldown_days}g
              </span>
            )}
            {activeResult.config.risk_free_rate !== null &&
              activeResult.config.risk_free_rate !== undefined && (
                <span className="rounded-md border border-border-subtle bg-surface-subtle px-2 py-0.5 font-mono text-text-main">
                  Faiz: %{(Number(activeResult.config.risk_free_rate) * 100).toFixed(1)} (Dinamik
                  TCMB)
                </span>
              )}
            {activeResult.config.inflation_annual_rate !== null &&
              activeResult.config.inflation_annual_rate !== undefined && (
                <span className="rounded-md border border-border-subtle bg-surface-subtle px-2 py-0.5 font-mono text-text-main">
                  Enflasyon: %{(Number(activeResult.config.inflation_annual_rate) * 100).toFixed(1)}
                </span>
              )}
          </div>
          {activeResult.config.source_optimization_id && (
            <span className="flex items-center gap-1.5 rounded-md border border-warning-border bg-warning-muted px-2.5 py-1 font-mono font-medium text-warning">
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
                (activeResult.real_total_return_pct ?? 0) >= 0
                  ? 'text-success'
                  : 'text-danger'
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
            <CardValue className="text-base font-bold text-primary">
              {(activeResult.sharpe_ratio ?? 0).toFixed(2)}
            </CardValue>
          </Card>
        </motion.div>
        <motion.div variants={item}>
          <Card title="Sortino">
            <CardValue className="text-base font-bold text-success">
              {(activeResult.sortino_ratio ?? 0).toFixed(2)}
            </CardValue>
          </Card>
        </motion.div>
        <motion.div variants={item}>
          <Card title="Calmar">
            <CardValue className="text-base font-bold text-info">
              {(activeResult.calmar_ratio ?? 0).toFixed(2)}
            </CardValue>
          </Card>
        </motion.div>
        <motion.div variants={item}>
          <Card title="Profit Factor">
            <CardValue className="text-base font-bold text-accent-purple">
              {(activeResult.profit_factor ?? 0).toFixed(2)}
            </CardValue>
          </Card>
        </motion.div>
        <motion.div variants={item}>
          <Card title="Kazanma Oranı">
            <CardValue className="text-base font-bold text-warning">
              %{((activeResult.win_rate ?? 0) * 100).toFixed(1)}
            </CardValue>
          </Card>
        </motion.div>
        <motion.div variants={item}>
          <Card title="Toplam İşlem">
            <CardValue className="font-mono text-base text-text-main">
              {activeResult.total_trades ?? activeResult.total_trades_executed ?? '-'}
            </CardValue>
          </Card>
        </motion.div>
      </div>

      <Card title="Equity Curve (Portfolio Value)" className="min-h-[400px]">
        <div className="mt-4 h-auto w-full">
          {snapshots && snapshots.length > 0 ? (
            <>
              <TradingChart
                data={snapshots}
                trades={activeResult.trade_log || []}
                height={350}
              />
              <div className="mt-4 border-t border-border-subtle pt-4">
                <h4 className="mb-2 text-2xs font-semibold tracking-wider text-text-secondary uppercase">
                  Drawdown (Underwater)
                </h4>
                <UnderwaterChart data={snapshots} height={150} />
              </div>
            </>
          ) : (
            <div className="flex h-full w-full items-center justify-center text-xs text-text-muted">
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
