import React, { useState } from 'react';
import { ShieldCheck, TrendingUp, TrendingDown, AlertTriangle, RefreshCw } from 'lucide-react';
import { SlideToConfirm } from '../ui/SlideToConfirm';
import { Badge } from '../ui/Badge';
import { cn } from '../../lib/utils';

export interface ProposedActionCardProps {
  action: 'BUY' | 'SELL' | 'HALT' | 'REBALANCE';
  ticker?: string;
  amount?: number | string;
  quantity?: number | string;
  price?: number | string;
  reason?: string;
  onConfirm: () => Promise<void> | void;
  className?: string;
}

export function ProposedActionCard({
  action,
  ticker,
  amount,
  quantity,
  price,
  reason,
  onConfirm,
  className,
}: ProposedActionCardProps) {
  const [isExecuting, setIsExecuting] = useState(false);
  const [isExecuted, setIsExecuted] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const isBuy = action === 'BUY';
  const isSell = action === 'SELL';
  const isHalt = action === 'HALT';

  const actionVariant = isHalt || isSell ? 'danger' : isBuy ? 'primary' : 'warning';

  const actionTitle = isBuy
    ? `Alım Emri Önerisi: ${ticker || ''}`
    : isSell
      ? `Satım Emri Önerisi: ${ticker || ''}`
      : isHalt
        ? 'Acil Durdurma (Emergency Halt) Önerisi'
        : `Portföy Dengeleme: ${ticker || ''}`;

  const handleConfirm = async () => {
    setIsExecuting(true);
    setError(null);
    try {
      await onConfirm();
      setIsExecuted(true);
    } catch (err: any) {
      setError(err?.message || 'İşlem gerçekleştirilemedi');
    } finally {
      setIsExecuting(false);
    }
  };

  return (
    <div
      className={cn(
        'border-border-card bg-surface-card my-3 overflow-hidden rounded-2xl border p-4 shadow-md transition-all',
        isExecuted && 'border-success-border bg-success-muted/10',
        className
      )}
      data-testid="proposed-action-card"
      data-action-type={action}
      data-action-ticker={ticker}
    >
      {/* Header */}
      <div className="border-border-subtle flex items-center justify-between border-b pb-3">
        <div className="flex items-center gap-2">
          {isBuy && <TrendingUp className="text-success h-5 w-5" />}
          {isSell && <TrendingDown className="text-danger h-5 w-5" />}
          {isHalt && <AlertTriangle className="text-danger h-5 w-5" />}
          {!isBuy && !isSell && !isHalt && <RefreshCw className="text-warning h-5 w-5" />}

          <span className="font-heading text-text-main text-sm font-bold">{actionTitle}</span>
        </div>

        <Badge
          variant={isBuy ? 'success' : isSell || isHalt ? 'danger' : 'warning'}
          className="text-2xs font-bold"
        >
          {action}
        </Badge>
      </div>

      {/* Metrics / Details */}
      <div className="my-3 grid grid-cols-2 gap-2 text-xs sm:grid-cols-3">
        {ticker && (
          <div className="bg-surface-subtle rounded-lg p-2">
            <span className="text-2xs text-text-muted block">Varlık</span>
            <span className="text-text-main font-bold">{ticker}</span>
          </div>
        )}
        {quantity && (
          <div className="bg-surface-subtle rounded-lg p-2">
            <span className="text-2xs text-text-muted block">Adet</span>
            <span className="text-text-main font-bold">{quantity}</span>
          </div>
        )}
        {price && (
          <div className="bg-surface-subtle rounded-lg p-2">
            <span className="text-2xs text-text-muted block">Birim Fiyat</span>
            <span className="text-text-main font-bold">{price} ₺</span>
          </div>
        )}
        {amount && (
          <div className="bg-surface-subtle rounded-lg p-2">
            <span className="text-2xs text-text-muted block">Toplam Tutar</span>
            <span className="text-text-main font-bold">{amount} ₺</span>
          </div>
        )}
      </div>

      {/* Reason */}
      {reason && (
        <div className="text-2xs bg-surface-subtle text-text-secondary mb-3 rounded-lg p-2.5">
          <span className="text-text-muted font-semibold">Gerekçe: </span>
          {reason}
        </div>
      )}

      {/* Error display */}
      {error && (
        <div className="text-2xs bg-danger-muted border-danger-border text-danger mb-3 rounded-lg border p-2">
          {error}
        </div>
      )}

      {/* Execution Gate */}
      {isExecuted ? (
        <div className="border-success-border bg-success-muted text-success flex items-center justify-center gap-2 rounded-xl border p-3 text-xs font-bold">
          <ShieldCheck className="h-4 w-4" />
          İşlem Başarıyla Gerçekleştirildi ve İletildi
        </div>
      ) : (
        <SlideToConfirm
          onConfirm={handleConfirm}
          isLoading={isExecuting}
          variant={actionVariant}
          label="Emri İletmek İçin Sağa Kaydırın"
          confirmLabel="Emir İletildi"
        />
      )}
    </div>
  );
}
