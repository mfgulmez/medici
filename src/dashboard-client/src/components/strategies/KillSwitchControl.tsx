import React, { useState } from 'react';
import { ShieldAlert, ShieldCheck, Power, AlertOctagon } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { Button } from '../ui/Button';
import { Badge } from '../ui/Badge';
import { Modal } from '../ui/Modal';
import { SlideToConfirm } from '../ui/SlideToConfirm';

export interface KillSwitchControlProps {
  isTripped: boolean;
  trippedAt?: string | null;
  trippedBy?: string | null;
  reason?: string | null;
  onToggle: (tripped: boolean, reason?: string) => Promise<void>;
  isLoading?: boolean;
  variant?: 'pill' | 'banner' | 'card';
  className?: string;
}

/**
 * Institutional Kill-Switch Control.
 * Supports Persistent Safety Pill, Global Emergency Banner, and Full Card.
 * Compliant with ADR 0026 & MiFID II RTS 6 emergency halt standards.
 */
export const KillSwitchControl: React.FC<KillSwitchControlProps> = ({
  isTripped,
  trippedAt,
  trippedBy,
  reason,
  onToggle,
  isLoading = false,
  variant = 'card',
  className = '',
}) => {
  const { t } = useTranslation();
  const [modalOpen, setModalOpen] = useState(false);

  // 1. Persistent Header Safety Pill
  if (variant === 'pill') {
    return (
      <>
        <button
          type="button"
          onClick={() => setModalOpen(true)}
          className={`text-2xs inline-flex cursor-pointer items-center gap-1.5 rounded-full border px-2.5 py-1 font-semibold transition-all duration-200 ${
            isTripped
              ? 'border-danger-border bg-danger-muted text-danger shadow-glow-danger animate-pulse'
              : 'border-border-card bg-surface-subtle text-text-secondary hover:border-success-border hover:bg-success-muted hover:text-success'
          } ${className}`}
          title="Algoritmik Emniyet Kilidi Durumu"
          aria-label={t('common:aria.killSwitchTrigger', 'Acil Durum Kill-Switch Kontrolü')}
        >
          {isTripped ? (
            <>
              <ShieldAlert className="text-danger h-3.5 w-3.5" />
              <span className="font-bold">KİLİTLENDİ (HALTED)</span>
            </>
          ) : (
            <>
              <span className="bg-success h-2 w-2 animate-pulse rounded-full" />
              <span>Sistem Nominal</span>
            </>
          )}
        </button>

        <Modal
          isOpen={modalOpen}
          onClose={() => setModalOpen(false)}
          title="Kurumsal Acil Durum Kilidi (Kill-Switch)"
          description="Algoritmik emir akışını ve risk filtrelerini yönetin"
        >
          <div className="space-y-4 py-2">
            <div className="border-warning-border bg-warning-muted text-warning flex items-start gap-3 rounded-xl border p-3.5 text-xs">
              <AlertOctagon className="mt-0.5 h-5 w-5 shrink-0" />
              <div>
                <span className="block font-bold">MiFID II RTS 6 Acil Durdurma Koruması</span>
                Bu kilit devreye alındığında, platformdaki tüm otonom alım emirleri ve sinyal akışı
                anında dondurulur.
              </div>
            </div>

            {isTripped ? (
              <div className="space-y-3">
                <p className="text-text-secondary text-xs">
                  Emniyet kilidi şu anda{' '}
                  <strong className="text-danger">AKTİF (DURDURULMUŞ)</strong>. Normal emir akışına
                  dönmek için aşağıdaki butondan kilidi kaldırabilirsiniz.
                </p>
                <Button
                  variant="success"
                  isLoading={isLoading}
                  onClick={async () => {
                    await onToggle(false);
                    setModalOpen(false);
                  }}
                  className="w-full gap-2 py-3"
                >
                  <Power className="h-4 w-4" />
                  Normal Akışa Dön (Kilidi Kaldır)
                </Button>
              </div>
            ) : (
              <div className="space-y-3">
                <p className="text-text-secondary text-xs">
                  Beklenmeyen bir piyasa şoku veya model anomalisinde tüm emir üretimini durdurmak
                  için sağa kaydırın:
                </p>
                <SlideToConfirm
                  variant="danger"
                  isLoading={isLoading}
                  label="Acil Durdurmak İçin Kaydırın"
                  confirmLabel="Durduruldu!"
                  onConfirm={async () => {
                    await onToggle(true, 'Kullanıcı acil durdurma tetikledi');
                    setModalOpen(false);
                  }}
                />
              </div>
            )}
          </div>
        </Modal>
      </>
    );
  }

  // 2. Global Emergency Banner (When tripped across all pages)
  if (variant === 'banner') {
    if (!isTripped) return null;
    return (
      <div
        role="alert"
        className={`border-danger-border bg-danger-muted shadow-glow-danger text-danger flex flex-wrap items-center justify-between gap-3 rounded-xl border px-4 py-3 ${className}`}
      >
        <div className="flex items-center gap-2.5">
          <ShieldAlert className="h-5 w-5 shrink-0 animate-pulse" />
          <span className="text-xs font-bold">
            ACİL DURUM KİLİDİ DEVREDE: Tüm canlı emir üretim ve alım sinyalleri durduruldu!
          </span>
        </div>
        <Button
          variant="success"
          size="sm"
          isLoading={isLoading}
          onClick={() => onToggle(false)}
          className="min-h-[36px] gap-1.5 py-1.5 text-xs"
        >
          <Power className="h-3.5 w-3.5" />
          Kilidi Kaldır (Normal Akış)
        </Button>
      </div>
    );
  }

  // 3. Full Settings Card (e.g. for Strategies & Risk page)
  return (
    <div
      className={`rounded-xl border p-4 transition-all duration-300 ${
        isTripped
          ? 'border-danger-border bg-danger-muted/30 shadow-glow-danger'
          : 'border-border-card bg-surface-card'
      } ${className}`}
    >
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          {isTripped ? (
            <ShieldAlert className="text-danger h-6 w-6 animate-pulse" />
          ) : (
            <ShieldCheck className="text-success h-6 w-6" />
          )}
          <div>
            <h4 className="font-heading text-text-main flex items-center gap-2 text-sm font-semibold">
              <span>Kurumsal Acil Durum Kilidi (Kill-Switch)</span>
              {isTripped ? (
                <Badge variant="danger" size="sm">
                  DURDURULDU / TRIPPED
                </Badge>
              ) : (
                <Badge variant="success" size="sm">
                  NORMAL / AKTİF
                </Badge>
              )}
            </h4>
            <p className="text-text-secondary mt-0.5 text-xs">
              {isTripped
                ? 'Acil durum kilidi devrede. Canlı emir üretim ve risk filtreleri durduruldu.'
                : 'Tüm canlı emir üretim ve takas filtreleri normal limitler dahilinde çalışıyor.'}
            </p>
            {isTripped && trippedAt && (
              <p className="text-2xs text-danger mt-1">
                Tetiklenme: {trippedAt} {trippedBy ? `(${trippedBy})` : ''}{' '}
                {reason ? `- ${reason}` : ''}
              </p>
            )}
          </div>
        </div>

        {isTripped ? (
          <Button
            variant="success"
            size="sm"
            isLoading={isLoading}
            onClick={() => onToggle(false)}
            className="flex min-h-[40px] items-center gap-2"
          >
            <Power className="h-3.5 w-3.5" />
            <span>Normal Akışa Dön</span>
          </Button>
        ) : (
          <Button
            variant="danger"
            size="sm"
            isLoading={isLoading}
            onClick={() => setModalOpen(true)}
            className="flex min-h-[40px] items-center gap-2"
          >
            <Power className="h-3.5 w-3.5" />
            <span>Acil Durdur (Kill-Switch)</span>
          </Button>
        )}
      </div>

      <Modal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        title="Kurumsal Acil Durum Kilidi (Kill-Switch)"
      >
        <div className="space-y-4 py-2">
          <p className="text-text-secondary text-xs">
            Otonom emir akışını ve risk filtrelerini anında dondurmak için kaydırın:
          </p>
          <SlideToConfirm
            variant="danger"
            isLoading={isLoading}
            label="Acil Durdurmak İçin Kaydırın"
            onConfirm={async () => {
              await onToggle(true, 'Kullanıcı acil durdurma tetikledi');
              setModalOpen(false);
            }}
          />
        </div>
      </Modal>
    </div>
  );
};
