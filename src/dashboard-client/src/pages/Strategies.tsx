import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import { Activity, Layers, PieChart, RefreshCw, Shield } from 'lucide-react';

import { KillSwitchControl } from '../components/strategies/KillSwitchControl';
import { ModelPortfolioManager } from '../components/strategies/ModelPortfolioManager';
import {
  ModelDriftReportData,
  ShadowSnapshotData,
  ShadowTelemetryView,
} from '../components/strategies/ShadowTelemetryView';
import {
  StrategyProfileItem,
  StrategyProfileList,
} from '../components/strategies/StrategyProfileList';
import { Button } from '../components/ui/Button';
import { Tabs } from '../components/ui/Tabs';
import { portfolioApi, shadowApi, strategyApi } from '../services/api';

export default function Strategies() {
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState<'signals' | 'portfolios'>('signals');
  const [selectedProfileId, setSelectedProfileId] = useState<string | null>(null);

  // 1. Fetch Kill-Switch Status
  const { data: killSwitchData } = useQuery({
    queryKey: ['killSwitchStatus'],
    queryFn: async () => {
      const res: any = await portfolioApi.getKillSwitch();
      return res;
    },
    refetchInterval: 10000,
  });

  // 2. Fetch Strategy Profiles
  const { data: profiles = [], isLoading: _isProfilesLoading } = useQuery<StrategyProfileItem[]>({
    queryKey: ['strategyProfiles'],
    queryFn: async () => {
      const res: any = await strategyApi.getProfiles();
      return (res || []) as StrategyProfileItem[];
    },
  });

  // Default selected profile for shadow telemetry (first staged or first active)
  const activeSelectedId =
    selectedProfileId ||
    profiles.find((p) => p.status === 'STAGED')?.id ||
    profiles[0]?.id ||
    '';

  // 3. Fetch Shadow Telemetry for selected profile
  const { data: telemetryData, isLoading: _isTelemetryLoading } = useQuery<{
    drift_report: ModelDriftReportData;
    snapshots: ShadowSnapshotData[];
  }>({
    queryKey: ['shadowTelemetry', activeSelectedId],
    queryFn: async () => {
      if (!activeSelectedId) return null;
      const res: any = await shadowApi.getTelemetry(activeSelectedId);
      return res;
    },
    enabled: Boolean(activeSelectedId),
  });

  // Mutations
  const toggleKillSwitchMutation = useMutation({
    mutationFn: async ({ tripped, reason }: { tripped: boolean; reason?: string }) => {
      return portfolioApi.setKillSwitch(tripped, reason);
    },
    onSuccess: (_, vars) => {
      queryClient.invalidateQueries({ queryKey: ['killSwitchStatus'] });
      if (vars.tripped) {
        toast.error('Acil Durum Kilidi (Kill-Switch) DEVREYE ALINDI! Tüm alış emirleri durduruldu.');
      } else {
        toast.success('Acil Durum Kilidi kaldırıldı. Normal emir akışı aktif.');
      }
    },
    onError: (err: any) => {
      toast.error(`İşlem başarısız: ${err?.response?.data?.detail || err.message}`);
    },
  });

  const activateProfileMutation = useMutation({
    mutationFn: async (profileId: string) => {
      return strategyApi.activateProfile(profileId);
    },
    onSuccess: (data: any) => {
      queryClient.invalidateQueries({ queryKey: ['strategyProfiles'] });
      toast.success(data?.message || 'Strateji profili başarıyla CANLIYA alındı.');
    },
    onError: (err: any) => {
      toast.error(`Aktivasyon başarısız: ${err?.response?.data?.detail || err.message}`);
    },
  });

  const rollbackProfileMutation = useMutation({
    mutationFn: async (taxonomy: string) => {
      return strategyApi.rollbackProfile(taxonomy);
    },
    onSuccess: (data: any) => {
      queryClient.invalidateQueries({ queryKey: ['strategyProfiles'] });
      toast.success(data?.message || 'Strateji profili önceki sürüme geri alındı (Rollback).');
    },
    onError: (err: any) => {
      toast.error(`Geri alma başarısız: ${err?.response?.data?.detail || err.message}`);
    },
  });

  const runShadowCycleMutation = useMutation({
    mutationFn: async () => {
      return shadowApi.runCycle();
    },
    onSuccess: (data: any) => {
      queryClient.invalidateQueries({ queryKey: ['shadowTelemetry'] });
      toast.success(`Gölge değerleme döngüsü tamamlandı (${data?.snapshots_recorded || 0} profil).`);
    },
  });

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="font-heading text-2xl font-bold tracking-tight text-text-main flex items-center gap-2.5">
            <Shield className="h-6 w-6 text-primary" />
            <span>Strateji Yönetimi & Model Kaydı</span>
          </h2>
          <p className="text-xs text-text-secondary mt-1">
            4-Gate onaylı optimizasyon çalışmalarını gölge işlemde test edin, canlıya alın veya tek tıkla geri alın.
          </p>
        </div>

        <Button
          variant="secondary"
          size="sm"
          isLoading={runShadowCycleMutation.isPending}
          onClick={() => runShadowCycleMutation.mutate()}
          className="flex items-center gap-1.5 text-xs"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${runShadowCycleMutation.isPending ? 'animate-spin' : ''}`} />
          <span>Gölge Döngü Çalıştır</span>
        </Button>
      </div>

      {/* Kill-Switch Banner */}
      <KillSwitchControl
        isTripped={Boolean(killSwitchData?.is_tripped)}
        trippedAt={killSwitchData?.tripped_at}
        trippedBy={killSwitchData?.tripped_by}
        reason={killSwitchData?.reason}
        onToggle={async (tripped, reason) => {
          await toggleKillSwitchMutation.mutateAsync({ tripped, reason });
        }}
        isLoading={toggleKillSwitchMutation.isPending}
      />

      {/* Navigation Tabs */}
      <Tabs
        value={activeTab}
        onValueChange={(val) => setActiveTab(val as 'signals' | 'portfolios')}
        tabs={[
          {
            id: 'signals',
            label: 'Sinyal Modelleri & Gölge Defter',
            icon: <Layers className="h-4 w-4" />,
            count: profiles.length,
          },
          {
            id: 'portfolios',
            label: 'Model Portföyler (Varlık Dağılımı)',
            icon: <PieChart className="h-4 w-4" />,
          },
        ]}
      />

      {activeTab === 'signals' ? (
        /* Main Grid: Profiles List + Shadow Telemetry */
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          {/* Left Column: Model Registry List */}
          <div className="lg:col-span-7 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="font-heading text-sm font-semibold text-text-main flex items-center gap-2">
                <Layers className="h-4 w-4 text-primary" />
                <span>Model Kayıt Defteri (Model Registry)</span>
              </h3>
              <span className="text-2xs font-mono text-text-muted">
                Toplam: {profiles.length} Profil
              </span>
            </div>

            <StrategyProfileList
              profiles={profiles}
              onActivate={async (id) => {
                await activateProfileMutation.mutateAsync(id);
              }}
              onRollback={async (tax) => {
                await rollbackProfileMutation.mutateAsync(tax);
              }}
              isLoading={activateProfileMutation.isPending || rollbackProfileMutation.isPending}
            />
          </div>

          {/* Right Column: Shadow Execution Telemetry */}
          <div className="lg:col-span-5 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="font-heading text-sm font-semibold text-text-main flex items-center gap-2">
                <Activity className="h-4 w-4 text-success" />
                <span>Gölge İşlem Telemetrisi (Canary Drift)</span>
              </h3>
            </div>

            {profiles.length > 0 && (
              <div className="flex flex-wrap gap-1.5">
                {profiles.map((p) => (
                  <button
                    key={p.id}
                    type="button"
                    onClick={() => setSelectedProfileId(p.id)}
                    className={`cursor-pointer rounded-lg border px-2.5 py-1 text-2xs font-mono transition-colors ${
                      activeSelectedId === p.id
                        ? 'border-primary bg-primary text-white font-bold shadow-sm'
                        : 'border-border-subtle bg-surface-subtle text-text-secondary hover:bg-surface-subtle-hover hover:text-text-main'
                    }`}
                  >
                    {p.name.slice(0, 20)}...
                  </button>
                ))}
              </div>
            )}

            <ShadowTelemetryView
              driftReport={telemetryData?.drift_report}
              snapshots={telemetryData?.snapshots}
            />
          </div>
        </div>
      ) : (
        <ModelPortfolioManager />
      )}
    </div>
  );
}
