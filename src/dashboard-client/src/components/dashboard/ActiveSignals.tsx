import React from 'react';
import { Card } from '../ui/Card';
import { TrendingUp, TrendingDown, Zap, Sparkles } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { Skeleton } from '../ui/Skeleton';
import { StateView } from '../ui/StateView';
import { Badge } from '../ui/Badge';
import { Button } from '../ui/Button';
import { useModalStore } from '../../stores/useModalStore';
import type { Signal } from '../../types/signals';

export interface ActiveSignalsProps {
  signals?: Signal[] | null;
  isSignalsLoading?: boolean;
  isError?: boolean;
  error?: Error | string | null;
  onRetry?: () => void;
  onSignalClick?: (sig: Signal) => void;
}

export function ActiveSignals({
  signals,
  isSignalsLoading = false,
  isError = false,
  error = null,
  onRetry,
  onSignalClick,
}: ActiveSignalsProps) {
  const { t, i18n } = useTranslation(['common', 'portfolio']);
  const openModal = useModalStore((state) => state.openModal);
  const activeSignals = signals?.filter((s) => s.is_active !== false) || [];

  const rebalanceSigs = activeSignals.filter(
    (s) => s.signal_type === 'REBALANCE' || (s.message && s.message.includes('Hedef:'))
  );
  const oppSigs = activeSignals.filter((s) => !rebalanceSigs.includes(s));

  const renderSig = (sig: Signal, i: number) => {
    let msg: React.ReactNode = sig.message || sig.signal_type;
    const match = (sig.message || '').match(/(~₺?[0-9.,]+)/);
    if (match) {
      msg = (
        <>
          {(sig.message || '').split(match[1])[0]}
          <span className={`font-bold ${sig.action === 'BUY' ? 'text-success' : 'text-danger'}`}>
            {match[1]}
          </span>
          {(sig.message || '').split(match[1])[1]}
        </>
      );
    }

    const isBuy = sig.action === 'BUY';
    const hoverClass = isBuy
      ? 'hover:border-success-border hover:shadow-glow-success'
      : 'hover:border-danger-border hover:shadow-glow-danger';

    return (
      <div
        key={i}
        role="button"
        tabIndex={0}
        aria-label={t('common:aria.signalCard', {
          action: sig.action,
          assetCode: sig.asset_code,
          defaultValue: `${sig.action} signal for ${sig.asset_code}`,
        })}
        className={`group border-border-card bg-surface-card hover:bg-surface-card-hover focus-visible:ring-primary relative flex cursor-pointer flex-col justify-between overflow-hidden rounded-xl border p-4 transition-all duration-300 focus-visible:ring-2 focus-visible:outline-none ${hoverClass}`}
        onClick={() => onSignalClick?.(sig)}
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            onSignalClick?.(sig);
          }
        }}
      >
        <div
          className={`absolute top-0 bottom-0 left-0 w-1 opacity-50 transition-opacity duration-300 group-hover:opacity-100 ${
            isBuy ? 'bg-success' : 'bg-danger'
          }`}
        />

        <div className="mb-3 flex items-start justify-between pl-1">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-heading text-text-main text-lg font-bold tracking-tight transition-colors group-hover:text-white">
                {sig.asset_code || t('common:signals.unknown', 'BİLİNMEYEN')}
              </span>
              {sig.confidence && (
                <span
                  className="border-border-subtle bg-surface-subtle-hover text-2xs text-text-muted flex items-center gap-1 rounded border px-1.5 py-0.5"
                  title={t('common:signals.confidenceScore', 'Güven Skoru')}
                >
                  <Zap size={11} className="text-primary" aria-hidden="true" />%{sig.confidence}
                </span>
              )}
              {sig.strategy_profile_id ? (
                <span
                  className="border-primary/30 bg-primary-muted text-2xs text-primary rounded border px-1.5 py-0.5 font-mono"
                  title={t('common:signals.model', {
                    id: sig.strategy_profile_id,
                    defaultValue: `Model: ${sig.strategy_profile_id}`,
                  })}
                >
                  🛡️ {sig.strategy_profile_id.replace('strat_', '').slice(0, 10)}
                </span>
              ) : sig.signal_type === 'REBALANCE' ? (
                <span
                  className="border-warning/30 bg-warning-muted text-2xs text-warning rounded border px-1.5 py-0.5 font-mono"
                  title={t('common:signals.targetAllocationSapma', 'Portföy hedef dağılım sapması')}
                >
                  ⚖️ {t('common:signals.targetAllocation', 'Hedef Dağılım')}
                </span>
              ) : null}
            </div>
            <div className="text-2xs text-text-secondary mt-0.5 font-medium tracking-wider uppercase">
              {new Date(sig.created_at || Date.now()).toLocaleString(
                i18n.language === 'en' ? 'en-US' : 'tr-TR'
              )}
            </div>
          </div>

          <Badge
            variant={isBuy ? 'success' : 'danger'}
            icon={
              isBuy ? (
                <TrendingUp size={13} aria-hidden="true" />
              ) : (
                <TrendingDown size={13} aria-hidden="true" />
              )
            }
          >
            {sig.action}
          </Badge>
        </div>

        <div className="text-text-muted mb-4 line-clamp-3 pl-1 text-xs leading-relaxed">{msg}</div>

        <div className="mt-auto flex items-center justify-between">
          <Button
            variant="ghost"
            size="sm"
            className="text-primary hover:bg-primary/10 h-7 gap-1.5 px-2 text-xs"
            aria-label={t('common:aria.explainWidget', {
              name: sig.asset_code,
              defaultValue: `${sig.asset_code} Hakkında AI Analizi Al`,
            })}
            onClick={(e) => {
              e.stopPropagation();
              openModal('agent', {
                contextTicker: sig.asset_code,
                initialPrompt: `${sig.asset_code} için üretilen ${sig.action} sinyalinin teknik göstergelerini, ATR risk seviyesini ve gerekçesini açıkla.`,
              });
            }}
          >
            <Sparkles className="h-3.5 w-3.5" />
            <span className="hidden sm:inline">{t('common:actions.analyze', 'Analiz Et')}</span>
          </Button>

          <div className="border-border-subtle bg-surface-subtle text-text-secondary group-hover:bg-surface-subtle-hover group-hover:text-text-main flex items-center gap-1.5 rounded-md border px-2.5 py-1 text-xs font-semibold transition-colors">
            <Zap size={13} aria-hidden="true" />
            {t('common:signals.quickAction', 'Hızlı İşlem')}
          </div>
        </div>
      </div>
    );
  };

  return (
    <Card
      title={t('common:signals.title', 'Aktif Sinyaller')}
      className="min-h-[200px] md:col-span-3"
    >
      <StateView
        isLoading={isSignalsLoading}
        loadingSkeleton={
          <div className="space-y-4" aria-busy="true">
            <Skeleton variant="card" height="56px" />
            <Skeleton variant="card" height="56px" />
          </div>
        }
        isError={isError}
        error={error}
        onRetry={onRetry}
        isEmpty={!isSignalsLoading && !isError && activeSignals.length === 0}
        emptyTitle={t('common:signals.emptyTitle', 'Aktif Sinyal Yok')}
        emptyMessage={t(
          'common:signals.emptyMessage',
          'Yeni teknik sinyaller oluştuğunda burada listelenecektir.'
        )}
      >
        <div className="space-y-6">
          {rebalanceSigs.length > 0 && (
            <section
              aria-label={t('common:aria.rebalancingSignals', 'Portföy Dengeleme Sinyalleri')}
            >
              <h4 className="border-border-subtle text-danger mb-3 border-b pb-1 text-xs font-semibold">
                {t('common:signals.rebalancing', '🚨 Portföy Dengeleme')}
              </h4>
              <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
                {rebalanceSigs.map(renderSig)}
              </div>
            </section>
          )}
          {oppSigs.length > 0 && (
            <section aria-label={t('common:aria.marketOpportunities', 'Piyasa Fırsat Sinyalleri')}>
              <h4 className="border-border-subtle text-primary mb-3 border-b pb-1 text-xs font-semibold">
                {t('common:signals.opportunities', '💡 Piyasa Fırsatları')}
              </h4>
              <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
                {oppSigs.map(renderSig)}
              </div>
            </section>
          )}
        </div>
      </StateView>
    </Card>
  );
}
