import React from 'react';
import { AlertTriangle, CheckCircle } from 'lucide-react';

export interface ModelDriftReportData {
  is_drift_detected: boolean;
  current_tracking_error: number;
  max_tracking_error_threshold: number;
  average_slippage_pct: number;
  days_evaluated: number;
  recommendation: string;
}

export interface ShadowSnapshotData {
  id: string;
  snapshot_date: string;
  portfolio_value: number;
  cash_balance: number;
  daily_return: number;
  tracking_error: number;
  is_drift_detected: boolean;
}

interface ShadowTelemetryViewProps {
  driftReport?: ModelDriftReportData | null;
  snapshots?: ShadowSnapshotData[];
}

export const ShadowTelemetryView: React.FC<ShadowTelemetryViewProps> = ({
  driftReport,
  snapshots = [],
}) => {
  if (!driftReport) {
    return (
      <div className="border-border-card bg-surface-card text-text-muted rounded-xl border p-6 text-center text-xs">
        Gölge işlem telemetri verisi henüz oluşmadı.
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Drift Status Banner */}
      <div
        className={`rounded-xl border p-4 transition-all duration-200 ${
          driftReport.is_drift_detected
            ? 'border-warning-border bg-warning-subtle text-warning'
            : 'border-success-border bg-success-muted text-success'
        }`}
      >
        <div className="flex items-start gap-3">
          {driftReport.is_drift_detected ? (
            <AlertTriangle className="text-warning mt-0.5 h-5 w-5 shrink-0" />
          ) : (
            <CheckCircle className="text-success mt-0.5 h-5 w-5 shrink-0" />
          )}
          <div className="space-y-1">
            <h4 className="font-heading text-text-main text-sm font-semibold">
              {driftReport.is_drift_detected
                ? 'Model Sapma Uyarısı (Drift Alert)'
                : 'Gölge İşlem Uyumlu (Healthy Model)'}
            </h4>
            <p className="text-text-secondary text-xs leading-relaxed">
              {driftReport.recommendation}
            </p>
          </div>
        </div>
      </div>

      {/* Metric Cards Grid */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div className="border-border-card bg-surface-card rounded-xl border p-3">
          <span className="text-2xs text-text-secondary block font-medium">Takip Hatası (TE)</span>
          <span className="text-text-main font-mono text-base font-bold">
            {(driftReport.current_tracking_error * 100).toFixed(2)}%
          </span>
          <span className="text-2xs text-text-muted mt-0.5 block">
            Eşik: &le; {(driftReport.max_tracking_error_threshold * 100).toFixed(2)}%
          </span>
        </div>

        <div className="border-border-card bg-surface-card rounded-xl border p-3">
          <span className="text-2xs text-text-secondary block font-medium">
            Ort. Kayma (Slippage)
          </span>
          <span className="text-text-main font-mono text-base font-bold">
            {(driftReport.average_slippage_pct * 100).toFixed(2)}%
          </span>
          <span className="text-2xs text-text-muted mt-0.5 block">Tolerans: &le; 1.50%</span>
        </div>

        <div className="border-border-card bg-surface-card rounded-xl border p-3">
          <span className="text-2xs text-text-secondary block font-medium">
            Değerlendirilen Gün
          </span>
          <span className="text-text-main font-mono text-base font-bold">
            {driftReport.days_evaluated}
          </span>
          <span className="text-2xs text-text-muted mt-0.5 block">Kuluçka: Min 14 gün</span>
        </div>

        <div className="border-border-card bg-surface-card rounded-xl border p-3">
          <span className="text-2xs text-text-secondary block font-medium">Son Gölge Değer</span>
          <span className="text-text-main font-mono text-base font-bold">
            {snapshots.length > 0
              ? `₺${snapshots[snapshots.length - 1].portfolio_value.toLocaleString()}`
              : '₺100,000'}
          </span>
          <span className="text-2xs text-success mt-0.5 block font-medium">
            Canlı veri beslemesi
          </span>
        </div>
      </div>
    </div>
  );
};
