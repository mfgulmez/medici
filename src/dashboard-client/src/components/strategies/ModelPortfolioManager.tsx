import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import { PieChart, CheckCircle, Plus, Trash2, ShieldAlert, Sliders } from 'lucide-react';
import { modelPortfolioApi } from '../../services/api';
import { Card } from '../ui/Card';
import { Button } from '../ui/Button';
import { Badge } from '../ui/Badge';
import { Modal } from '../ui/Modal';
import type { ModelPortfolio } from '../../types/portfolio';

export function ModelPortfolioManager() {
  const queryClient = useQueryClient();
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);
  const [name, setName] = useState('');
  const [driftThreshold, setDriftThreshold] = useState(0.05);
  const [assetWeightsRaw, setAssetWeightsRaw] = useState(
    '{"GLD": 0.40, "THYAO": 0.30, "TIV": 0.30}'
  );

  // 1. Fetch all model portfolios
  const { data: portfoliosData, isLoading } = useQuery<{
    items: ModelPortfolio[];
    active_portfolio_id: string | null;
  }>({
    queryKey: ['modelPortfolios'],
    queryFn: async () => {
      const res: any = await modelPortfolioApi.list();
      return res;
    },
  });

  const portfolios = portfoliosData?.items || [];
  const activeId = portfoliosData?.active_portfolio_id;
  const activePortfolio = portfolios.find((p) => p.id === activeId || p.is_active);

  // Mutations
  const activateMutation = useMutation({
    mutationFn: async (portfolioId: string) => {
      return modelPortfolioApi.activate(portfolioId);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['modelPortfolios'] });
      queryClient.invalidateQueries({ queryKey: ['signals'] });
      toast.success('Model Portföy başarıyla aktif edildi.');
    },
    onError: (err: any) => {
      toast.error(`Aktivasyon başarısız: ${err?.response?.data?.detail || err.message}`);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: async (portfolioId: string) => {
      return modelPortfolioApi.delete(portfolioId);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['modelPortfolios'] });
      toast.success('Model Portföy silindi.');
    },
    onError: (err: any) => {
      toast.error(`Silme başarısız: ${err?.response?.data?.detail || err.message}`);
    },
  });

  const createMutation = useMutation({
    mutationFn: async (payload: any) => {
      return modelPortfolioApi.create(payload);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['modelPortfolios'] });
      toast.success('Yeni Model Portföy kaydedildi.');
      setIsCreateModalOpen(false);
      setName('');
      setAssetWeightsRaw('{"GLD": 0.40, "THYAO": 0.30, "TIV": 0.30}');
    },
    onError: (err: any) => {
      toast.error(`Kayıt başarısız: ${err?.response?.data?.detail || err.message}`);
    },
  });

  const handleCreateSubmit = () => {
    if (!name.trim()) {
      toast.error('Lütfen portföy ismi giriniz.');
      return;
    }
    try {
      const parsedWeights = JSON.parse(assetWeightsRaw);
      const formattedWeights: Record<string, any> = {};
      for (const [code, w] of Object.entries(parsedWeights)) {
        formattedWeights[code] = {
          target_weight: Number(w),
          min_weight: Math.max(0, Number(w) - driftThreshold),
          max_weight: Math.min(1, Number(w) + driftThreshold),
        };
      }
      createMutation.mutate({
        name: name.trim(),
        asset_weights: formattedWeights,
        rebalance_drift_threshold: driftThreshold,
        is_active: false,
      });
    } catch {
      toast.error('Geçerli bir JSON formatında ağırlık giriniz.');
    }
  };

  return (
    <div className="space-y-6">
      {/* Active Model Portfolio Banner */}
      <Card title="Aktif Model Portföy (Strategic Asset Allocation)">
        {activePortfolio ? (
          <div className="space-y-4">
            <div className="border-border-subtle flex flex-wrap items-center justify-between gap-3 border-b pb-3">
              <div>
                <div className="flex items-center gap-2">
                  <h4 className="font-heading text-text-main text-base font-bold">
                    {activePortfolio.name}
                  </h4>
                  <Badge variant="success" size="sm">
                    <CheckCircle className="mr-1 h-3 w-3" />
                    Aktif
                  </Badge>
                </div>
                <p className="text-2xs text-text-muted mt-0.5 font-mono">
                  ID: {activePortfolio.id}{' '}
                  {activePortfolio.source_study_id
                    ? `• Kaynak: ${activePortfolio.source_study_id}`
                    : ''}
                </p>
              </div>

              <div className="flex items-center gap-2">
                <span className="border-border-subtle bg-surface-subtle text-text-secondary flex items-center gap-1 rounded border px-2 py-1 font-mono text-xs">
                  <Sliders className="text-primary h-3.5 w-3.5" />
                  Sapma Eşiği: %
                  {(Number(activePortfolio.rebalance_drift_threshold || 0.05) * 100).toFixed(0)}
                </span>
              </div>
            </div>

            {/* Asset weights distribution */}
            <div>
              <h5 className="text-2xs text-text-secondary mb-2 font-semibold tracking-wider uppercase">
                Hedef Varlık Dağılımı
              </h5>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6">
                {Object.entries(activePortfolio.asset_weights || {}).map(
                  ([ticker, data]: [string, any]) => {
                    const targetW =
                      typeof data === 'number' ? data : Number(data.target_weight || 0);
                    const minW =
                      typeof data === 'object'
                        ? Number(data.min_weight || 0)
                        : Math.max(0, targetW - 0.05);
                    const maxW =
                      typeof data === 'object'
                        ? Number(data.max_weight || 0)
                        : Math.min(1, targetW + 0.05);
                    return (
                      <div
                        key={ticker}
                        className="border-border-subtle bg-surface-subtle flex flex-col justify-between rounded-lg border p-2.5"
                      >
                        <div className="mb-1 flex items-center justify-between text-xs">
                          <span className="text-text-main font-mono font-bold">{ticker}</span>
                          <span className="text-primary font-mono font-bold">
                            %{(targetW * 100).toFixed(1)}
                          </span>
                        </div>
                        <div className="bg-surface-input mb-1.5 h-1.5 w-full overflow-hidden rounded-full">
                          <div
                            className="bg-primary h-1.5 rounded-full"
                            style={{ width: `${Math.min(100, targetW * 100)}%` }}
                          />
                        </div>
                        <div className="text-3xs text-text-muted flex justify-between font-mono">
                          <span>Min: %{(minW * 100).toFixed(0)}</span>
                          <span>Maks: %{(maxW * 100).toFixed(0)}</span>
                        </div>
                      </div>
                    );
                  }
                )}
              </div>
            </div>
          </div>
        ) : (
          <div className="border-success/30 bg-success-muted/30 flex items-start gap-3 rounded-xl border p-4">
            <CheckCircle className="text-success mt-0.5 h-5 w-5 shrink-0" />
            <div>
              <h4 className="text-text-main text-sm font-semibold">
                Zero-State Drift Invariance Aktif (Salt Taktik Mod)
              </h4>
              <p className="text-text-secondary mt-1 text-xs">
                Şu an aktif bir Model Portföy hedef dağılımı tanımlı değil. Sistem portföyünüzü
                zoraki rebalancing satışlarına maruz bırakmaz ve tamamen fırsatçı (alfa) alım-satım
                sinyallerine odaklanır.
              </p>
            </div>
          </div>
        )}
      </Card>

      {/* Model Portfolios List */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="font-heading text-text-main flex items-center gap-2 text-sm font-semibold">
            <PieChart className="text-primary h-4 w-4" />
            <span>Kayıtlı Model Portföyler ({portfolios.length})</span>
          </h3>

          <Button
            size="sm"
            variant="secondary"
            onClick={() => setIsCreateModalOpen(true)}
            className="flex items-center gap-1.5 text-xs"
          >
            <Plus className="h-3.5 w-3.5" />
            <span>Yeni Model Portföy</span>
          </Button>
        </div>

        {isLoading ? (
          <div className="text-text-muted text-xs">Portföyler yükleniyor...</div>
        ) : portfolios.length === 0 ? (
          <div className="border-border-card bg-surface-card text-text-muted rounded-xl border p-6 text-center text-xs">
            Henüz kayıtlı bir model portföy bulunmuyor. Optimizasyon ekranından HRP sonuçlarını
            terfi edebilir veya yeni bir model oluşturabilirsiniz.
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
            {portfolios.map((p) => {
              const isActive = p.id === activeId || p.is_active;
              const assetCount = Object.keys(p.asset_weights || {}).length;

              return (
                <div
                  key={p.id}
                  className={`rounded-xl border p-4 transition-all ${
                    isActive
                      ? 'border-primary/50 bg-primary/5 shadow-sm'
                      : 'border-border-card bg-surface-card hover:border-border-subtle'
                  }`}
                >
                  <div className="mb-2 flex items-start justify-between gap-2">
                    <div>
                      <h4 className="font-heading text-text-main text-sm font-bold">{p.name}</h4>
                      <p className="text-3xs text-text-muted font-mono">{p.id}</p>
                    </div>
                    {isActive ? (
                      <Badge variant="success" size="sm">
                        Aktif
                      </Badge>
                    ) : (
                      <Badge variant="neutral" size="sm">
                        Pasif
                      </Badge>
                    )}
                  </div>

                  <div className="text-text-secondary border-border-subtle my-3 flex items-center justify-between border-t border-b py-2 text-xs">
                    <span>
                      Varlık Sayısı: <strong>{assetCount}</strong>
                    </span>
                    <span>
                      Sapma:{' '}
                      <strong>
                        %{(Number(p.rebalance_drift_threshold || 0.05) * 100).toFixed(0)}
                      </strong>
                    </span>
                  </div>

                  <div className="flex items-center justify-end gap-2 pt-1">
                    {!isActive && (
                      <Button
                        size="sm"
                        variant="primary"
                        isLoading={activateMutation.isPending}
                        onClick={() => activateMutation.mutate(p.id)}
                        className="text-2xs"
                      >
                        Aktifleştir
                      </Button>
                    )}
                    <Button
                      size="sm"
                      variant="danger"
                      isLoading={deleteMutation.isPending}
                      onClick={() => deleteMutation.mutate(p.id)}
                      className="text-2xs"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </Button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Create Model Portfolio Modal */}
      <Modal
        isOpen={isCreateModalOpen}
        onClose={() => setIsCreateModalOpen(false)}
        title="Yeni Model Portföy Oluştur"
      >
        <div className="space-y-4">
          <div>
            <label className="text-text-secondary mb-1 block text-xs font-semibold">
              Portföy Adı
            </label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Örn: 2026 Makro Dengeli Portföy"
              className="border-border-input bg-surface-input text-text-main focus:border-primary w-full rounded-lg border px-3 py-2 text-xs focus:outline-none"
            />
          </div>

          <div>
            <label className="text-text-secondary mb-1 block text-xs font-semibold">
              Rebalance Sapma Eşiği (Drift Threshold)
            </label>
            <select
              value={driftThreshold}
              onChange={(e) => setDriftThreshold(Number(e.target.value))}
              className="border-border-input bg-surface-input text-text-main focus:border-primary w-full rounded-lg border px-3 py-2 text-xs focus:outline-none"
            >
              <option value={0.03}>%3 (Hassas Rebalance)</option>
              <option value={0.05}>%5 (Standart - Önerilen)</option>
              <option value={0.07}>%7 (Gevşek Rebalance)</option>
              <option value={0.1}>%10 (Geniş Bant)</option>
            </select>
          </div>

          <div>
            <label className="text-text-secondary mb-1 block text-xs font-semibold">
              Varlık Ağırlıkları (JSON Formatında)
            </label>
            <textarea
              rows={4}
              value={assetWeightsRaw}
              onChange={(e) => setAssetWeightsRaw(e.target.value)}
              className="border-border-input bg-surface-input text-text-main focus:border-primary w-full rounded-lg border p-2.5 font-mono text-xs focus:outline-none"
            />
            <p className="text-3xs text-text-muted mt-1">
              Örnek: {'{"GLD": 0.40, "THYAO": 0.30, "TIV": 0.30}'}
            </p>
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <Button variant="secondary" size="sm" onClick={() => setIsCreateModalOpen(false)}>
              İptal
            </Button>
            <Button
              variant="primary"
              size="sm"
              isLoading={createMutation.isPending}
              onClick={handleCreateSubmit}
            >
              Kaydet
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
