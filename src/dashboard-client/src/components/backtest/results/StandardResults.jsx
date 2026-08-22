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
