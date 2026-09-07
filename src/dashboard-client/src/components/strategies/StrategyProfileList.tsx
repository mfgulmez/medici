import React from 'react';
import { RotateCcw, CheckCircle2 } from 'lucide-react';
import { Button } from '../ui/Button';
import { Badge } from '../ui/Badge';

export interface StrategyProfileItem {
  id: string;
  name: string;
  taxonomy: string;
  status: 'STAGED' | 'ACTIVE' | 'ARCHIVED';
  params: Record<string, any>;
  source_study_id?: string | null;
  dsr_p_value?: number | null;
  plateau_breadth?: number | null;
  cliff_risk?: number | null;
  created_at: string;
  promoted_at?: string | null;
  promoted_by?: string | null;
}

interface StrategyProfileListProps {
  profiles: StrategyProfileItem[];
  onActivate: (profileId: string) => Promise<void>;
  onRollback: (taxonomy: string) => Promise<void>;
  isLoading?: boolean;
}

export const StrategyProfileList: React.FC<StrategyProfileListProps> = ({
  profiles,
  onActivate,
  onRollback,
  isLoading = false,
}) => {
  if (!profiles || profiles.length === 0) {
    return (
      <div className="border-border-card bg-surface-card text-text-muted rounded-xl border p-6 text-center text-xs">
        Kayıtlı strateji profili bulunamadı. Optimizasyon sonuçlarından 4-Gate onaylı bir çalışmayı
        terfi ettirebilirsiniz.
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {profiles.map((p) => {
        const isActive = p.status === 'ACTIVE';
        const isStaged = p.status === 'STAGED';

        const statusVariant = isActive ? 'success' : isStaged ? 'warning' : 'neutral';

        return (
          <div
            key={p.id}
            className={`rounded-xl border p-4 transition-all duration-200 ${
              isActive
                ? 'border-primary/40 bg-primary-muted'
                : isStaged
                  ? 'border-warning-border bg-warning-subtle'
                  : 'border-border-card bg-surface-card opacity-75'
            }`}
          >
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <span className="font-heading text-text-main text-sm font-semibold">
                    {p.name}
                  </span>
                  <Badge variant={statusVariant} size="sm">
                    {p.status}
                  </Badge>
                  <span className="border-border-subtle bg-surface-subtle text-2xs text-text-muted rounded-md border px-1.5 py-0.5 font-mono">
                    {p.taxonomy}
                  </span>
                </div>

                <div className="text-2xs text-text-muted flex flex-wrap items-center gap-3">
                  {p.plateau_breadth !== undefined && p.plateau_breadth !== null && (
                    <span>🏔️ Plato: %{(p.plateau_breadth * 100).toFixed(0)}</span>
                  )}
                  {p.dsr_p_value !== undefined && p.dsr_p_value !== null && (
                    <span>📊 DSR p: {p.dsr_p_value.toFixed(3)}</span>
                  )}
                  {p.cliff_risk !== undefined && p.cliff_risk !== null && (
                    <span>⚠️ Uçurum Riski: {p.cliff_risk.toFixed(2)}</span>
                  )}
                  {p.promoted_at && (
                    <span>Terfi: {new Date(p.promoted_at).toLocaleDateString()}</span>
                  )}
                </div>
              </div>

              <div className="flex items-center gap-2">
                {isStaged && (
                  <Button
                    variant="success"
                    size="sm"
                    isLoading={isLoading}
                    onClick={() => onActivate(p.id)}
                    className="flex items-center gap-1.5"
                  >
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    <span>Canlıya Al (Activate)</span>
                  </Button>
                )}
                {isActive && (
                  <Button
                    variant="secondary"
                    size="sm"
                    isLoading={isLoading}
                    onClick={() => onRollback(p.taxonomy)}
                    className="text-warning border-warning-border bg-warning-muted hover:bg-warning-subtle flex items-center gap-1.5"
                  >
                    <RotateCcw className="h-3.5 w-3.5" />
                    <span>Geri Al (Rollback)</span>
                  </Button>
                )}
              </div>
            </div>

            {/* Parameter snippet */}
            <div className="border-border-subtle mt-3 flex flex-wrap gap-1.5 border-t pt-2">
              {Object.entries(p.params || {})
                .slice(0, 6)
                .map(([k, v]) => (
                  <span
                    key={k}
                    className="border-border-subtle bg-surface-input text-2xs text-text-secondary rounded-md border px-1.5 py-0.5 font-mono"
                  >
                    {k}: {typeof v === 'number' ? Number(v.toFixed(2)) : String(v)}
                  </span>
                ))}
            </div>
          </div>
        );
      })}
    </div>
  );
};
