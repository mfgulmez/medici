import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { toast } from 'sonner';
import { Shield } from 'lucide-react';
import { Button } from '../../ui/Button';
import { Badge } from '../../ui/Badge';
import { Modal } from '../../ui/Modal';
import { modelPortfolioApi, strategyApi } from '../../../services/api';

export interface OptimizerResultsProps {
  optResult?: any;
  onApplyOptParams?: (params: any, studyId?: any) => void;
}

export function OptimizerResults({ optResult, onApplyOptParams }: OptimizerResultsProps) {
  const navigate = useNavigate();
  const [isPromoteModalOpen, setIsPromoteModalOpen] = useState(false);
  const [profileName, setProfileName] = useState('');
  const [taxonomy, setTaxonomy] = useState('DEFENSIVE_MACRO');
  const [selectedParams, setSelectedParams] = useState<Record<string, any> | null>(null);
  const [isPromoting, setIsPromoting] = useState(false);
  const [isPromotingMp, setIsPromotingMp] = useState(false);

  if (!optResult) return null;

  const effectiveStudyId =
    optResult.id ||
    optResult.study_id ||
    (typeof window !== 'undefined'
      ? new URLSearchParams(window.location.search).get('historyId')
      : null) ||
    'opt_study';

  const handlePromote = async () => {
    if (!profileName.trim()) {
      toast.error('Lütfen strateji profili için bir isim girin.');
      return;
    }

    const targetParams =
      selectedParams ||
      optResult.best_params ||
      optResult.top_candidates?.[0]?.params ||
      {};

    try {
      setIsPromoting(true);
      await strategyApi.promoteStudy(
        effectiveStudyId,
        profileName.trim(),
        taxonomy,
        targetParams,
        optResult.p_value ?? optResult.dsr_p_value,
        optResult.plateau_breadth,
        optResult.cliff_risk
      );
      toast.success(
        <div>
          <p className="font-semibold">Strateji Staging'e Terfi Edildi! 🛡️</p>
          <p className="mt-0.5 text-xs text-text-secondary">
            Model Registry ve Gölge İşlem ekranında test edebilirsiniz.
          </p>
          <button
            onClick={() => navigate('/strategies')}
            className="mt-2 text-xs font-bold text-success underline cursor-pointer"
          >
            Strateji Yönetimine Git &rarr;
          </button>
        </div>
      );
      setIsPromoteModalOpen(false);
      setProfileName('');
      setSelectedParams(null);
    } catch (err: any) {
      toast.error(`Terfi başarısız: ${err?.response?.data?.detail || err.message}`);
    } finally {
      setIsPromoting(false);
    }
  };

  const handlePromoteModelPortfolio = async () => {
    if (!optResult?.optimal_weights) return;
    try {
      setIsPromotingMp(true);
      const formattedWeights: Record<string, any> = {};
      for (const [code, w] of Object.entries(optResult.optimal_weights as Record<string, number>)) {
        formattedWeights[code] = {
          target_weight: Number(w),
          min_weight: Math.max(0, Number(w) - 0.05),
          max_weight: Math.min(1, Number(w) + 0.05),
        };
      }
      await modelPortfolioApi.create({
        name: `HRP Portföy ${effectiveStudyId.slice(-8)}`,
        source_study_id: effectiveStudyId,
        asset_weights: formattedWeights,
        rebalance_drift_threshold: 0.05,
        is_active: false,
      });
      toast.success(
        <div>
          <p className="font-semibold">Model Portföy Kaydedildi! ⚖️</p>
          <p className="mt-0.5 text-xs text-text-secondary">
            Strateji Yönetimi ekranından aktif edebilirsiniz.
          </p>
          <button
            onClick={() => navigate('/strategies')}
            className="mt-2 text-xs font-bold text-success underline cursor-pointer"
          >
            Strateji Yönetimine Git &rarr;
          </button>
        </div>
      );
    } catch (err: any) {
      toast.error(`Model portföy kaydı başarısız: ${err?.response?.data?.detail || err.message}`);
    } finally {
      setIsPromotingMp(false);
    }
  };

  return (
    <>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <span className="font-heading font-bold text-text-main">
            {optResult.message || 'Optimizasyon Sonuçları'}
          </span>
          <span className="rounded-md border border-border-subtle bg-surface-subtle px-2 py-0.5 font-mono text-2xs text-text-muted">
            ID: {effectiveStudyId}
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Badge variant={optResult.is_statistically_significant ? 'success' : 'warning'} size="sm">
            {optResult.is_statistically_significant ? '🟢 Anlamlı Sonuç' : '🟡 Olasılık Faktörü'} (p=
            {optResult.p_value !== undefined && optResult.p_value !== null
              ? optResult.p_value.toFixed(4)
              : 'N/A'}
            )
          </Badge>

          {optResult.plateau_breadth !== undefined && optResult.plateau_breadth !== null && (
            <span
              className="rounded-md border border-primary/30 bg-primary-muted px-2 py-0.5 font-mono text-2xs font-semibold text-primary"
              title="Plato Genişliği: Parametre uzayında optimal performansın >=%50'sini koruyan konfigürasyon oranı"
            >
              🏔️ Plato: %{(Number(optResult.plateau_breadth) * 100).toFixed(0)}
            </span>
          )}

          {optResult.cliff_risk !== undefined && optResult.cliff_risk !== null && (
            <span
              className={`rounded-md border px-2 py-0.5 font-mono text-2xs font-semibold ${
                Number(optResult.cliff_risk) > 0.3
                  ? 'border-danger-border bg-danger-muted text-danger'
                  : 'border-success-border bg-success-muted text-success'
              }`}
              title="Uçurum Riski: Optimal parametre noktasının komşu değişimlerine duyarlılığı (1 - stabilite skoru)"
            >
              ⚠️ Uçurum Riski: %{(Number(optResult.cliff_risk) * 100).toFixed(0)}
            </span>
          )}

          {optResult.deflated_sharpe_ratio !== undefined &&
            optResult.deflated_sharpe_ratio !== null && (
              <span
                className="rounded-md border border-purple-500/30 bg-purple-500/15 px-2 py-0.5 font-mono text-2xs font-semibold text-purple-300"
                title="Deflated Sharpe Ratio (DSR): Çoklu test seçim yanlılığı düzeltilmiş Sharpe güven düzeyi"
              >
                DSR: %{(Number(optResult.deflated_sharpe_ratio) * 100).toFixed(1)}
              </span>
            )}

          <Button
            size="sm"
            variant="success"
            onClick={() => {
              setProfileName(`Model ${effectiveStudyId.slice(-12)}`);
              setSelectedParams(optResult.best_params || optResult.top_candidates?.[0]?.params || null);
              setIsPromoteModalOpen(true);
            }}
            className="flex items-center gap-1.5"
          >
            <Shield className="h-3.5 w-3.5" />
            <span>🛡️ Staging'e Terfi Et</span>
          </Button>
        </div>
      </div>

      {optResult.optimal_weights && (
        <div className="mb-6 rounded-xl border border-border-card bg-surface-card p-4">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <h4 className="flex items-center gap-2 font-heading text-sm font-semibold text-text-main">
              <span>⚖️</span> HRP Optimal Portföy Ağırlıkları (Hierarchical Risk Parity)
            </h4>
            <Button
              size="sm"
              variant="primary"
              isLoading={isPromotingMp}
              onClick={handlePromoteModelPortfolio}
              className="flex items-center gap-1.5 text-2xs"
            >
              <span>⚖️ Model Portföy Olarak Terfi Et</span>
            </Button>
          </div>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4">
            {Object.entries((optResult.optimal_weights || {}) as Record<string, number>).map(
              ([asset, weight]) => (
                <div
                  key={asset}
                  className="flex flex-col justify-between rounded-lg border border-border-subtle bg-surface-subtle p-2.5"
                >
                  <div className="mb-1.5 flex items-center justify-between text-xs">
                    <span className="font-mono font-bold text-text-main">{asset}</span>
                    <span className="font-mono font-bold text-primary">
                      %{(Number(weight) * 100).toFixed(1)}
                    </span>
                  </div>
                  <div className="h-1.5 w-full overflow-hidden rounded-full bg-surface-input">
                    <div
                      className="h-1.5 rounded-full bg-primary"
                      style={{ width: `${Math.min(100, Math.max(0, Number(weight) * 100))}%` }}
                    />
                  </div>
                </div>
              )
            )}
          </div>
        </div>
      )}

      <div className="overflow-x-auto rounded-xl border border-border-subtle">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-border-card bg-surface-subtle text-2xs font-semibold tracking-wider text-text-secondary uppercase">
            <tr>
              <th className="px-4 py-2.5">Sıra</th>
              <th className="px-4 py-2.5">Strateji Parametreleri</th>
              <th className="px-4 py-2.5">Getiri</th>
              <th className="px-4 py-2.5">Hedef Skor ({optResult.objective || 'Sharpe'})</th>
              <th className="px-4 py-2.5">Maks DD</th>
              <th className="px-4 py-2.5">İşlem Sayısı</th>
              <th className="px-4 py-2.5 text-right">İşlemler</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border-subtle">
            {optResult.top_candidates?.map((cand: any, idx: number) => {
              const p = cand.params || {};
              const scoreVal =
                cand.score !== undefined ? cand.score : (cand.sharpe_ratio ?? cand.sharpe ?? 0);
              const returnVal = cand.return_pct ?? 0;
              const maxDdVal = cand.max_drawdown_pct ?? cand.max_dd_pct ?? 0;
              const tradesVal =
                cand.total_trades ?? cand.total_trades_executed ?? cand.trades_count ?? '-';
              return (
                <tr key={idx} className="transition-colors hover:bg-surface-subtle-hover">
                  <td className="px-4 py-2.5 font-bold text-success">#{idx + 1}</td>
                  <td className="px-4 py-2.5 text-text-main">
                    <div className="flex flex-col font-mono text-xs">
                      <span>
                        RSI: {p.rsi_oversold ?? 30} | Dip: {p.dip_buy_atr_multiplier ?? 2.0}x | Kar:{' '}
                        {p.profit_take_atr_multiplier ?? 3.0}x
                      </span>
                      <span className="text-2xs text-text-muted">
                        Kar Oranı: %{((p.profit_take_ratio ?? 0.5) * 100).toFixed(0)} | Bekleme:{' '}
                        {p.cooldown_days ?? 3}g | Trend:{' '}
                        {p.enable_trend_filter !== false ? 'Açık' : 'Kapalı'}
                        {cand.probabilistic_sharpe_ratio !== undefined &&
                          cand.probabilistic_sharpe_ratio !== null && (
                            <span className="ml-1.5 font-semibold text-info">
                              | PSR: %{(Number(cand.probabilistic_sharpe_ratio) * 100).toFixed(0)}
                            </span>
                          )}
                      </span>
                    </div>
                  </td>
                  <td className="px-4 py-2.5 font-bold font-mono text-success">
                    %{returnVal.toFixed(1)}
                  </td>
                  <td className="px-4 py-2.5 font-bold font-mono text-primary">
                    {Number(scoreVal).toFixed(2)}
                  </td>
                  <td className="px-4 py-2.5 font-mono text-danger">%{maxDdVal.toFixed(1)}</td>
                  <td className="px-4 py-2.5 font-mono text-text-secondary">{tradesVal}</td>
                  <td className="px-4 py-2.5">
                    <div className="flex items-center justify-end gap-2">
                      <Button
                        size="sm"
                        variant="secondary"
                        className="py-1 text-xs"
                        onClick={() => onApplyOptParams?.(p, effectiveStudyId)}
                      >
                        Uygula
                      </Button>
                      <Button
                        size="sm"
                        variant="success"
                        className="py-1 text-xs"
                        onClick={() => {
                          setProfileName(`Aday #${idx + 1} (${effectiveStudyId.slice(-8)})`);
                          setSelectedParams(p);
                          setIsPromoteModalOpen(true);
                        }}
                      >
                        🛡️ Terfi Et
                      </Button>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* Promote to Staging Modal */}
      <Modal
        isOpen={isPromoteModalOpen}
        onClose={() => setIsPromoteModalOpen(false)}
        title="Model Registry'ye Terfi Et (Promote)"
        maxWidth="max-w-md"
      >
        <div className="space-y-4">
          <p className="text-xs text-text-secondary">
            Bu çalışma 4-Gate metrikleriyle doğrulanarak Model Registry'de <strong>STAGED</strong> durumuna alınacak ve Gölge İşlem (Shadow Trading) kuluçkasına dahil edilecektir.
          </p>

          <div className="space-y-3">
            <div>
              <label htmlFor="promote-profile-name" className="mb-1 block text-xs font-semibold text-text-secondary uppercase">
                Model / Profil İsmi
              </label>
              <input
                id="promote-profile-name"
                type="text"
                value={profileName}
                onChange={(e) => setProfileName(e.target.value)}
                placeholder="Örn: Defansif Makro Plato Modeli Q3"
                className="w-full rounded-lg border border-border-card bg-surface-input px-3 py-2 text-sm text-text-main transition-colors focus:border-border-focus focus:outline-none focus-visible:ring-2 focus-visible:ring-primary"
              />
            </div>

            <div>
              <label htmlFor="promote-taxonomy" className="mb-1 block text-xs font-semibold text-text-secondary uppercase">
                Varlık Taksonomisi (Taxonomy Cluster)
              </label>
              <select
                id="promote-taxonomy"
                value={taxonomy}
                onChange={(e) => setTaxonomy(e.target.value)}
                className="w-full rounded-lg border border-border-card bg-surface-input px-3 py-2 text-sm text-text-main transition-colors focus:border-border-focus focus:outline-none focus-visible:ring-2 focus-visible:ring-primary"
              >
                <option value="DEFENSIVE_MACRO">DEFENSIVE_MACRO (Defansif / Fon Ağırlıklı)</option>
                <option value="BIST_EQUITY">BIST_EQUITY (BIST Spot Hisse)</option>
                <option value="TEFAS_VARIABLE">TEFAS_VARIABLE (Değişken Fonlar)</option>
                <option value="TEFAS_MONEY_MARKET">TEFAS_MONEY_MARKET (Para Piyasası)</option>
                <option value="COMMODITY_METALS">COMMODITY_METALS (Altın & Emtia)</option>
              </select>
            </div>

            <div className="rounded-xl border border-border-subtle bg-surface-subtle p-3 text-xs font-mono space-y-1 text-text-muted">
              <div>Kaynak Çalışma ID: <span className="font-bold text-text-main">{effectiveStudyId}</span></div>
              <div>Plato Genişliği: <span className="text-info">%{((optResult.plateau_breadth || 0) * 100).toFixed(0)}</span></div>
              <div>DSR p-değeri: <span className="text-success">{(optResult.p_value ?? optResult.dsr_p_value ?? 0).toFixed(4)}</span></div>
              {selectedParams && (
                <div className="mt-2 border-t border-border-subtle pt-2 text-2xs text-text-secondary">
                  <div>RSI: {selectedParams.rsi_oversold} | Dip: {selectedParams.dip_buy_atr_multiplier}x | Kar: {selectedParams.profit_take_atr_multiplier}x</div>
                </div>
              )}
            </div>
          </div>

          <div className="flex items-center justify-end gap-2 pt-2">
            <Button
              variant="secondary"
              size="sm"
              onClick={() => setIsPromoteModalOpen(false)}
              disabled={isPromoting}
            >
              İptal
            </Button>
            <Button
              variant="success"
              size="sm"
              onClick={handlePromote}
              isLoading={isPromoting}
              className="flex items-center gap-1.5"
            >
              <Shield className="h-3.5 w-3.5" />
              <span>Terfi Et (STAGED)</span>
            </Button>
          </div>
        </div>
      </Modal>
    </>
  );
}
