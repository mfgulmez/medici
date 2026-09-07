import React from 'react';
import { TrendingUp, TrendingDown, Zap, CreditCard, BarChart2, Shield } from 'lucide-react';
import { Modal } from '../ui/Modal';

import { Button } from '../ui/Button';
import { Badge } from '../ui/Badge';

export interface SignalDetailModalProps {
  isOpen: boolean;
  onClose: () => void;
  signalData?: any | null;
  onTrade: (assetCode: string, action: 'BUY' | 'SELL', price: any) => void;
}

export function SignalDetailModal({
  isOpen,
  onClose,
  signalData,
  onTrade,
}: SignalDetailModalProps) {
  if (!signalData) return null;

  const isBuy = signalData.action === 'BUY';
  const details = signalData.details || {};

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Sinyal Detayı & Analiz" maxWidth="max-w-xl">
      <div className="space-y-4">
        <div
          className={`relative overflow-hidden rounded-xl border p-4 transition-all duration-300 ${
            isBuy
              ? 'border-success-border bg-surface-card shadow-glow-success'
              : 'border-danger-border bg-surface-card shadow-glow-danger'
          }`}
        >
          <div
            className={`absolute top-0 bottom-0 left-0 w-1 ${isBuy ? 'bg-success' : 'bg-danger'}`}
          />

          <div className="mb-4 flex items-start justify-between pl-1">
            <div>
              <div className="mb-1 flex items-center gap-2.5">
                <h3 className="font-heading text-text-main text-2xl font-bold tracking-tight">
                  {signalData.asset_code || signalData.asset || 'BİLİNMEYEN'}
                </h3>
                {signalData.confidence && (
                  <Badge variant="primary" size="sm" icon={<Zap size={11} />}>
                    Güven Skoru: %{signalData.confidence}
                  </Badge>
                )}
              </div>
              <p className="text-2xs text-text-muted font-medium tracking-wider uppercase">
                {new Date(signalData.created_at || Date.now()).toLocaleString('tr-TR')}
              </p>
            </div>

            <Badge
              variant={isBuy ? 'success' : 'danger'}
              size="md"
              icon={isBuy ? <TrendingUp size={14} /> : <TrendingDown size={14} />}
            >
              {signalData.action}
            </Badge>
          </div>

          <div className="border-border-subtle bg-surface-subtle text-text-main rounded-lg border p-3.5 text-xs leading-relaxed">
            {signalData.message || signalData.signal_type}

            {details.reasons &&
              details.reasons.length > 0 &&
              (details.reasons.length > 1 || details.reasons[0] !== signalData.message) && (
                <div className="border-border-subtle mt-3 border-t pt-3">
                  <span className="text-2xs text-text-muted mb-2 block font-semibold tracking-widest uppercase">
                    Tetiklenme Nedenleri
                  </span>
                  <ul className="space-y-1">
                    {details.reasons.map((reason: string, idx: number) => (
                      <li key={idx} className="text-2xs text-text-secondary flex items-start gap-2">
                        <span className={`mt-0.5 ${isBuy ? 'text-success' : 'text-danger'}`}>
                          •
                        </span>
                        {reason}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
          </div>
        </div>

        {/* Model Provenance & Cryptographic Parameter Audit (MiFID II / SR 11-7) */}
        {(signalData.strategy_profile_id ||
          signalData.parameter_hash ||
          signalData.trigger_metrics) && (
          <div className="border-primary/20 bg-surface-card rounded-xl border p-3.5">
            <h4 className="text-2xs text-primary mb-2.5 flex items-center gap-1.5 font-bold tracking-widest uppercase">
              <Shield className="text-primary h-3.5 w-3.5" />
              Model Kökeni & Kriptografik Denetim İzi (SR 11-7)
            </h4>
            <div className="space-y-2 text-xs">
              {signalData.strategy_profile_id && (
                <div className="border-border-subtle flex items-center justify-between border-b pb-1.5">
                  <span className="text-text-secondary">Strateji Modeli</span>
                  <span className="text-primary font-mono font-semibold">
                    {signalData.strategy_profile_id}
                  </span>
                </div>
              )}
              {signalData.parameter_hash && (
                <div className="border-border-subtle flex items-center justify-between border-b pb-1.5">
                  <span className="text-text-secondary">SHA-256 Parametre Özeti</span>
                  <span
                    className="text-2xs text-text-muted hover:text-text-main cursor-pointer font-mono transition-colors"
                    title={signalData.parameter_hash}
                    onClick={() => {
                      navigator.clipboard?.writeText(signalData.parameter_hash);
                    }}
                  >
                    🛡️ {signalData.parameter_hash.slice(0, 12)}...
                    {signalData.parameter_hash.slice(-8)}
                  </span>
                </div>
              )}
              {signalData.trigger_metrics && Object.keys(signalData.trigger_metrics).length > 0 && (
                <div className="pt-1">
                  <span className="text-2xs text-text-muted mb-1.5 block font-semibold tracking-wider uppercase">
                    Tetiklenme Anı Gösterge Değerleri
                  </span>
                  <div className="bg-surface-subtle text-2xs grid grid-cols-2 gap-2 rounded-lg p-2 font-mono">
                    {Object.entries(signalData.trigger_metrics).map(([key, val]) => (
                      <div key={key} className="flex justify-between">
                        <span className="text-text-secondary">{key}:</span>
                        <span className="text-text-main font-bold">
                          {typeof val === 'number' ? val.toFixed(2) : String(val)}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        )}

        {Object.keys(details).length > 0 && (
          <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
            <div className="border-border-card bg-surface-card rounded-xl border p-3.5">
              <h4 className="text-2xs text-primary mb-3 flex items-center gap-1.5 font-bold tracking-widest uppercase">
                <BarChart2 className="h-3.5 w-3.5" />
                İşlem Parametreleri
              </h4>
              <div className="flex flex-col space-y-1">
                {details.suggested_amount !== undefined && (
                  <div className="border-border-subtle flex items-center justify-between border-b py-1.5">
                    <span className="text-text-secondary text-xs">Önerilen Tutar</span>
                    <span
                      className={`font-mono text-xs font-bold ${
                        isBuy ? 'text-success' : 'text-danger'
                      }`}
                    >
                      {parseFloat(details.suggested_amount).toLocaleString('tr-TR', {
                        style: 'currency',
                        currency: 'TRY',
                      })}
                    </span>
                  </div>
                )}
                {details.suggested_qty !== undefined && (
                  <div className="border-border-subtle flex items-center justify-between border-b py-1.5">
                    <span className="text-text-secondary text-xs">Önerilen Adet</span>
                    <span className="text-text-main font-mono text-xs font-semibold">
                      {parseFloat(details.suggested_qty).toLocaleString('tr-TR', {
                        maximumFractionDigits: 4,
                      })}
                    </span>
                  </div>
                )}
                {details.buy_valor_days !== undefined && (
                  <div className="border-border-subtle flex items-center justify-between border-b py-1.5">
                    <span className="text-text-secondary text-xs">Alış Valörü</span>
                    <Badge variant="primary" size="sm">
                      T+{details.buy_valor_days}
                    </Badge>
                  </div>
                )}
                {details.sell_valor_days !== undefined && (
                  <div className="border-border-subtle flex items-center justify-between border-b py-1.5">
                    <span className="text-text-secondary text-xs">Satış Valörü</span>
                    <Badge variant="primary" size="sm">
                      T+{details.sell_valor_days}
                    </Badge>
                  </div>
                )}
                {details.stopaj_rate !== undefined && (
                  <div className="border-border-subtle flex items-center justify-between border-b border-b-transparent py-1.5">
                    <span className="text-text-secondary text-xs">Stopaj Oranı</span>
                    <span className="text-text-main font-mono text-xs">
                      %{parseFloat(String(details.stopaj_rate * 100)).toFixed(1)}
                    </span>
                  </div>
                )}
              </div>
            </div>

            <div className="border-border-card bg-surface-card rounded-xl border p-3.5">
              <h4 className="text-2xs text-text-secondary mb-3 flex items-center gap-1.5 font-bold tracking-widest uppercase">
                <CreditCard className="text-text-muted h-3.5 w-3.5" />
                Mevcut Pozisyon Durumu
              </h4>
              <div className="flex flex-col space-y-1">
                {details.holding_value !== undefined && (
                  <div className="border-border-subtle flex items-center justify-between border-b py-1.5">
                    <span className="text-text-secondary text-xs">Portföydeki Tutar</span>
                    <span className="text-text-main font-mono text-xs font-semibold">
                      {parseFloat(details.holding_value).toLocaleString('tr-TR', {
                        style: 'currency',
                        currency: 'TRY',
                      })}
                    </span>
                  </div>
                )}
                {details.holding_qty !== undefined && (
                  <div className="border-border-subtle flex items-center justify-between border-b py-1.5">
                    <span className="text-text-secondary text-xs">Mevcut Adet</span>
                    <span className="text-text-main font-mono text-xs">{details.holding_qty}</span>
                  </div>
                )}
                {details.holding_weight !== undefined && (
                  <div className="border-border-subtle flex items-center justify-between border-b border-b-transparent py-1.5">
                    <span className="text-text-secondary text-xs">Portföy Ağırlığı</span>
                    <span className="text-text-main font-mono text-xs">
                      %{parseFloat(String(details.holding_weight * 100)).toFixed(2)}
                    </span>
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        <div className="pt-2">
          <Button
            variant={isBuy ? 'success' : 'danger'}
            className="flex w-full items-center justify-center gap-2 py-3 text-sm font-bold tracking-wider uppercase"
            onClick={() => {
              onClose();
              onTrade(
                signalData.asset_code || signalData.asset,
                signalData.action,
                details.nav_price || details.current_price || signalData.current_price
              );
            }}
          >
            <Zap className="h-4 w-4" />
            Piyasa Emri İle {isBuy ? 'Alım' : 'Satım'} Yap
          </Button>
        </div>
      </div>
    </Modal>
  );
}
