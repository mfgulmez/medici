import React from 'react';
import { ShieldAlert, ShieldCheck, Power } from 'lucide-react';
import { Button } from '../ui/Button';
import { Badge } from '../ui/Badge';

interface KillSwitchControlProps {
  isTripped: boolean;
  trippedAt?: string | null;
  trippedBy?: string | null;
  reason?: string | null;
  onToggle: (tripped: boolean, reason?: string) => Promise<void>;
  isLoading?: boolean;
}

export const KillSwitchControl: React.FC<KillSwitchControlProps> = ({
  isTripped,
  trippedAt,
  trippedBy,
  reason,
  onToggle,
  isLoading = false,
}) => {
  return (
    <div
      className={`rounded-xl border p-4 transition-all duration-300 ${
        isTripped
          ? 'border-danger-border bg-danger-muted shadow-glow-danger'
          : 'border-border-card bg-surface-card'
      }`}
    >
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          {isTripped ? (
            <ShieldAlert className="h-6 w-6 text-danger animate-pulse" />
          ) : (
            <ShieldCheck className="h-6 w-6 text-success" />
          )}
          <div>
            <h4 className="flex items-center gap-2 font-heading text-sm font-semibold text-text-main">
              <span>Kurumsal Acil Durum Kilidi (Kill-Switch)</span>
              <Badge variant={isTripped ? 'danger' : 'success'} size="sm">
                {isTripped ? 'DEVREDE (TRIPPED)' : 'NORMAL / AKTİF'}
              </Badge>
            </h4>
            <p className="mt-0.5 text-xs text-text-secondary">
              {isTripped
                ? `Acil durum sebebi: ${reason || 'Belirtilmedi'} (${trippedBy ? `Tetikleyen: ${trippedBy}, ` : ''}${trippedAt ? new Date(trippedAt).toLocaleTimeString() : ''})`
                : 'Tüm canlı emir üretim ve takas filtreleri normal limitler dahilinde çalışıyor.'}
            </p>
          </div>
        </div>

        <Button
          variant={isTripped ? 'success' : 'danger'}
          size="sm"
          isLoading={isLoading}
          onClick={() => onToggle(!isTripped, isTripped ? undefined : 'Kullanıcı acil durdurma tetikledi')}
          className="flex items-center gap-2"
        >
          <Power className="h-3.5 w-3.5" />
          <span>{isTripped ? 'Kilidi Kaldır (Reset)' : 'Acil Durdur (Kill-Switch)'}</span>
        </Button>
      </div>
    </div>
  );
};
