import React from 'react';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';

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
  const bgClass = isBuy ? 'bg-success' : 'bg-danger';
  const textClass = isBuy ? 'text-success' : 'text-danger';
  const borderClass = isBuy ? 'border-success/20' : 'border-danger/20';
  const glowClass = isBuy
    ? 'shadow-[0_0_20px_rgba(8,153,129,0.15)]'
    : 'shadow-[0_0_20px_rgba(242,54,69,0.15)]';

  const details = signalData.details || {};

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Sinyal Detayı & Analiz">
      <div className="space-y-5">
        <div
          className={`relative border bg-[rgba(255,255,255,0.02)] p-5 ${borderClass} overflow-hidden rounded-xl ${glowClass}`}
        >
          <div className={`absolute top-0 bottom-0 left-0 w-1 ${bgClass}`}></div>

          <div className="mb-4 flex items-start justify-between">
            <div>
              <div className="mb-1 flex items-center gap-3">
                <h3 className="text-2xl font-bold tracking-tight text-white">
                  {signalData.asset_code || signalData.asset || 'BİLİNMEYEN'}
                </h3>
                {signalData.confidence && (
                  <span className="text-text-main flex items-center gap-1 rounded border border-white/20 bg-white/10 px-2 py-0.5 text-xs font-bold">
                    <svg
                      className="text-primary h-3.5 w-3.5"
                      fill="none"
                      stroke="currentColor"
                      viewBox="0 0 24 24"
                    >
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth="2"
                        d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
                      ></path>
                    </svg>
                    Güven Skoru: %{signalData.confidence}
                  </span>
                )}
              </div>
              <p className="text-text-secondary text-[11px] font-medium tracking-wider uppercase">
                {new Date(signalData.created_at || Date.now()).toLocaleString('tr-TR')}
              </p>
            </div>

            <div
              className={`flex items-center gap-1.5 rounded-md border px-3 py-1.5 text-sm font-bold tracking-widest uppercase ${textClass} ${borderClass} ${bgClass}/10`}
            >
              {isBuy ? (
                <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth="3"
                    d="M5 15l7-7 7 7"
                  ></path>
                </svg>
              ) : (
                <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth="3"
                    d="M19 9l-7 7-7-7"
                  ></path>
                </svg>
              )}
              {signalData.action}
            </div>
          </div>

          <div className="text-text-main rounded-lg border border-white/5 bg-black/20 p-4 text-[13px] leading-relaxed">
            {signalData.message || signalData.signal_type}

            {details.reasons &&
              details.reasons.length > 0 &&
              (details.reasons.length > 1 || details.reasons[0] !== signalData.message) && (
                <div className="mt-3 border-t border-white/10 pt-3">
                  <span className="text-text-muted mb-2 block text-[10px] font-semibold tracking-widest uppercase">
                    Tetiklenme Nedenleri
                  </span>
                  <ul className="space-y-1">
                    {details.reasons.map((reason: string, idx: number) => (
                      <li key={idx} className="text-text-secondary flex items-start gap-2 text-xs">
                        <span className={`mt-0.5 ${textClass}`}>•</span>
                        {reason}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
          </div>
        </div>

        {Object.keys(details).length > 0 && (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <div className="rounded-lg border border-white/5 bg-black/20 p-4">
              <h4 className="text-primary mb-3 flex items-center gap-2 text-[10px] font-bold tracking-widest uppercase">
                <svg className="h-3.5 w-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth="2"
                    d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6"
                  ></path>
                </svg>
                İşlem Parametreleri
              </h4>
              <div className="flex flex-col space-y-1">
                {details.suggested_amount !== undefined && (
                  <div className="flex items-center justify-between border-b border-white/5 py-1.5">
                    <span className="text-text-secondary text-xs">Önerilen Tutar</span>
                    <span className={`font-mono text-sm font-bold ${textClass}`}>
                      {parseFloat(details.suggested_amount).toLocaleString('tr-TR', {
                        style: 'currency',
                        currency: 'TRY',
                      })}
                    </span>
                  </div>
                )}
                {details.suggested_qty !== undefined && (
                  <div className="flex items-center justify-between border-b border-white/5 py-1.5">
                    <span className="text-text-secondary text-xs">Önerilen Adet</span>
                    <span className="text-text-main font-mono text-sm font-semibold">
                      {parseFloat(details.suggested_qty).toLocaleString('tr-TR', {
                        maximumFractionDigits: 4,
                      })}
                    </span>
                  </div>
                )}
                {details.buy_valor_days !== undefined && (
                  <div className="flex items-center justify-between border-b border-white/5 py-1.5">
                    <span className="text-text-secondary text-xs">Alış Valörü</span>
                    <span className="rounded bg-white/10 px-1.5 py-0.5 font-mono text-xs font-semibold text-white">
                      T+{details.buy_valor_days}
                    </span>
                  </div>
                )}
                {details.sell_valor_days !== undefined && (
                  <div className="flex items-center justify-between border-b border-white/5 py-1.5">
                    <span className="text-text-secondary text-xs">Satış Valörü</span>
                    <span className="rounded bg-white/10 px-1.5 py-0.5 font-mono text-xs font-semibold text-white">
                      T+{details.sell_valor_days}
                    </span>
                  </div>
                )}
                {details.stopaj_rate !== undefined && (
                  <div className="flex items-center justify-between border-b border-white/5 border-b-transparent py-1.5">
                    <span className="text-text-secondary text-xs">Stopaj Oranı</span>
                    <span className="text-text-main font-mono text-sm">
                      %{parseFloat(String(details.stopaj_rate * 100)).toFixed(1)}
                    </span>
                  </div>
                )}
              </div>
            </div>

            <div className="rounded-lg border border-white/5 bg-black/20 p-4">
              <h4 className="text-text-secondary mb-3 flex items-center gap-2 text-[10px] font-bold tracking-widest uppercase">
                <svg className="h-3.5 w-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth="2"
                    d="M3 10h18M7 15h1m4 0h1m-7 4h12a3 3 0 003-3V8a3 3 0 00-3-3H6a3 3 0 00-3 3v8a3 3 0 003 3z"
                  ></path>
                </svg>
                Mevcut Pozisyon Durumu
              </h4>
              <div className="flex flex-col space-y-1">
                {details.holding_value !== undefined && (
                  <div className="flex items-center justify-between border-b border-white/5 py-1.5">
                    <span className="text-text-secondary text-xs">Portföydeki Tutar</span>
                    <span className="text-text-main font-mono text-sm font-semibold">
                      {parseFloat(details.holding_value).toLocaleString('tr-TR', {
                        style: 'currency',
                        currency: 'TRY',
                      })}
                    </span>
                  </div>
                )}
                {details.holding_qty !== undefined && (
                  <div className="flex items-center justify-between border-b border-white/5 py-1.5">
                    <span className="text-text-secondary text-xs">Mevcut Adet</span>
                    <span className="text-text-main font-mono text-sm">{details.holding_qty}</span>
                  </div>
                )}
                {details.holding_weight !== undefined && (
                  <div className="flex items-center justify-between border-b border-white/5 border-b-transparent py-1.5">
                    <span className="text-text-secondary text-xs">Portföy Ağırlığı</span>
                    <span className="text-text-main font-mono text-sm">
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
            className="flex w-full items-center justify-center gap-2 py-4 text-base font-bold tracking-wider uppercase shadow-lg transition-all hover:brightness-110"
            onClick={() => {
              onClose();
              onTrade(
                signalData.asset_code || signalData.asset,
                signalData.action,
                details.nav_price || details.current_price || signalData.current_price
              );
            }}
          >
            <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth="2"
                d="M13 10V3L4 14h7v7l9-11h-7z"
              ></path>
            </svg>
            Piyasa Emri İle {isBuy ? 'Alım' : 'Satım'} Yap
          </Button>
        </div>
      </div>
    </Modal>
  );
}
