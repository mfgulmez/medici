import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Card } from '../components/ui/Card';
import {
  useBacktestHistory,
  useRunBacktest,
  useBacktestResult,
  useOptimizerHistory,
  useOptimizerResult,
  useRunOptimizer,
  useCompareBacktests,
  useDeleteBacktest,
  useDeleteOptimizer,
  useRenameBacktest,
  useRenameOptimizer,
} from '../hooks/useBacktest';
import { toast } from 'sonner';

import { BacktestForm } from '../components/backtest/BacktestForm';
import { BacktestHistoryList } from '../components/backtest/BacktestHistoryList';
import { StandardResults } from '../components/backtest/results/StandardResults';
import { OptimizerResults } from '../components/backtest/results/OptimizerResults';
import { ComparisonResults } from '../components/backtest/results/ComparisonResults';
import { UpgradeModal } from '../components/modals/UpgradeModal';
import { Skeleton } from '../components/ui/Skeleton';
import { Tabs } from '../components/ui/Tabs';
import { StateView } from '../components/ui/StateView';
import { useTranslation } from 'react-i18next';

export default function Backtest() {
  const { t } = useTranslation();
  const [searchParams, setSearchParams] = useSearchParams();

  const mode = (searchParams.get('mode') || 'backtest') as 'backtest' | 'optimize' | 'compare';
  const selectedHistoryIdParam = searchParams.get('historyId');
  const selectedHistoryId = selectedHistoryIdParam
    ? isNaN(Number(selectedHistoryIdParam))
      ? selectedHistoryIdParam
      : Number(selectedHistoryIdParam)
    : null;

  const setMode = (newMode: string) => {
    setSearchParams(
      (prev) => {
        prev.set('mode', newMode);
        prev.delete('historyId');
        return prev;
      },
      { replace: true }
    );
  };

  const setSelectedHistoryId = (id: string | number | null) => {
    setSearchParams(
      (prev) => {
        if (id !== null && id !== undefined) prev.set('historyId', String(id));
        else prev.delete('historyId');
        return prev;
      },
      { replace: true }
    );
  };

  const [activeResult, setActiveResult] = useState<any>(null);
  const [optResult, setOptResult] = useState<any>(null);
  const [appliedParams, setAppliedParams] = useState<any>(null);
  const [isUpgradeModalOpen, setIsUpgradeModalOpen] = useState(false);
  const [compareIds, setCompareIds] = useState<Array<string | number>>([]);

  const { data: btHistory, isLoading: isBtHistoryLoading } = useBacktestHistory();
  const { data: optHistory, isLoading: isOptHistoryLoading } = useOptimizerHistory();

  const history = mode === 'optimize' ? optHistory : btHistory;
  const isHistoryLoading = mode === 'optimize' ? isOptHistoryLoading : isBtHistoryLoading;

  const { data: fetchedBtResult, isLoading: isBtResultLoading } = useBacktestResult(
    mode !== 'optimize' ? selectedHistoryId : null
  );
  const { data: fetchedOptResult, isLoading: isOptResultLoading } = useOptimizerResult(
    mode === 'optimize' ? selectedHistoryId : null
  );
  const { data: compareResult, isLoading: isCompareLoading } = useCompareBacktests(
    compareIds[0],
    compareIds[1]
  );

  const runMutation = useRunBacktest();
  const optMutation = useRunOptimizer();
  const deleteBtMutation = useDeleteBacktest();
  const deleteOptMutation = useDeleteOptimizer();
  const renameBtMutation = useRenameBacktest();
  const renameOptMutation = useRenameOptimizer();

  useEffect(() => {
    if (mode === 'backtest' && fetchedBtResult) {
      setActiveResult(fetchedBtResult.result || fetchedBtResult);
    }
  }, [fetchedBtResult, mode]);

  useEffect(() => {
    if (mode === 'optimize' && fetchedOptResult) {
      setOptResult(fetchedOptResult.result || fetchedOptResult);
    }
  }, [fetchedOptResult, mode]);

  const handleRun = async (config: any) => {
    try {
      if (mode === 'optimize') {
        const res: any = await optMutation.mutateAsync(config);
        setOptResult(res);
        if (res && res.id) {
          setSelectedHistoryId(res.id);
        }
        toast.success('Optimizasyon başarıyla tamamlandı.');
      } else {
        const res: any = await runMutation.mutateAsync(config);
        if (res && res.id) {
          setSelectedHistoryId(res.id);
        } else if (res && res.result_id) {
          setSelectedHistoryId(res.result_id);
        } else {
          setActiveResult(res.result || res);
        }
        toast.success('Backtest başarıyla tamamlandı.');
      }
    } catch (error: any) {
      console.error('Failed to run backtest/optimizer:', error);
      const detail = error.response?.data?.detail;

      if (detail && typeof detail === 'object') {
        if (detail.code === 'FEATURE_LOCKED' || detail.code === 'TIER_QUOTA_EXCEEDED') {
          setIsUpgradeModalOpen(true);
          toast.error(detail.message || 'Bu özellik Pro planında mevcuttur.');
          return;
        }
        toast.error(detail.message || JSON.stringify(detail));
      } else if (typeof detail === 'string') {
        toast.error(`Hata: ${detail}`);
      } else {
        toast.error('İşlem gerçekleştirilemedi. Sunucu yanıtını kontrol edin.');
      }
    }
  };

  const toggleCompareId = (id: string | number) => {
    setCompareIds((prev) => {
      if (prev.includes(id)) return prev.filter((x) => x !== id);
      if (prev.length < 2) return [...prev, id];
      return [prev[1], id];
    });
  };

  const applyOptParams = (params: any, studyId: any) => {
    setAppliedParams({
      ...params,
      source_optimization_id: studyId,
    });
    setActiveResult(null);
    setMode('backtest');
    toast.success(
      'Optimizasyon parametreleri forma aktarıldı. Şimdi Standart Backtest çalıştırabilirsiniz.'
    );
  };

  const handleDelete = async (id: string | number) => {
    try {
      if (mode === 'optimize') {
        await deleteOptMutation.mutateAsync(id);
        if (selectedHistoryId === id) {
          setSelectedHistoryId(null);
          setOptResult(null);
        }
        toast.success('Optimizasyon kaydı silindi.');
      } else {
        await deleteBtMutation.mutateAsync(id);
        if (selectedHistoryId === id) {
          setSelectedHistoryId(null);
          setActiveResult(null);
        }
        if (compareIds.includes(id)) {
          setCompareIds((prev) => prev.filter((x) => x !== id));
        }
        toast.success('Backtest kaydı silindi.');
      }
    } catch (error) {
      console.error('Failed to delete record:', error);
      toast.error('Kayıt silinirken bir hata oluştu.');
    }
  };

  const handleRename = async (id: string | number, newLabel: string) => {
    try {
      if (mode === 'optimize') {
        await renameOptMutation.mutateAsync({ resultId: id, label: newLabel });
      } else {
        await renameBtMutation.mutateAsync({ resultId: id, label: newLabel });
      }
      toast.success('Kayıt yeniden adlandırıldı.');
    } catch (error) {
      console.error('Failed to rename record:', error);
      toast.error('Kayıt yeniden adlandırılırken bir hata oluştu.');
    }
  };

  const isResultLoading = isBtResultLoading || isOptResultLoading;
  const isLoading =
    runMutation.isPending || optMutation.isPending || isResultLoading || isCompareLoading;

  const modeTabs = [
    { id: 'backtest', label: 'Standart' },
    { id: 'optimize', label: 'Optimize' },
    { id: 'compare', label: 'Karşılaştır' },
  ];

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-4">
      {/* Sidebar Configuration & History */}
      <div className="space-y-6 lg:col-span-1">
        <Card title="Mod">
          <Tabs
            value={mode}
            onValueChange={setMode}
            tabs={modeTabs}
            ariaLabel={t('common:aria.backtestModes', 'Backtest Modları')}
          />
        </Card>

        {mode !== 'compare' && (
          <Card
            title={mode === 'optimize' ? 'Optimizasyon Parametreleri' : 'Simülasyon Konfigürasyonu'}
          >
            <BacktestForm
              mode={mode}
              onSubmit={handleRun}
              isLoading={isLoading}
              externalParams={appliedParams}
              onProFeatureClick={() => setIsUpgradeModalOpen(true)}
            />
          </Card>
        )}

        <Card
          title={
            mode === 'compare'
              ? 'Karşılaştırmak İçin 2 Test Seçin'
              : mode === 'optimize'
                ? 'Geçmiş Optimizasyonlar'
                : 'Geçmiş Testler'
          }
          className="max-h-[340px] overflow-y-auto"
        >
          <BacktestHistoryList
            history={history}
            isLoading={isHistoryLoading}
            mode={mode}
            selectedHistoryId={selectedHistoryId}
            compareIds={compareIds}
            onSelect={setSelectedHistoryId}
            onToggleCompare={toggleCompareId}
            onDelete={handleDelete}
            onRename={handleRename}
          />
        </Card>
      </div>

      {/* Main Results */}
      <div className="space-y-6 lg:col-span-3">
        {isLoading ? (
          <div className="space-y-4" aria-busy="true">
            <Skeleton variant="card" height="200px" />
            <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
              <Skeleton variant="card" height="100px" />
              <Skeleton variant="card" height="100px" />
              <Skeleton variant="card" height="100px" />
              <Skeleton variant="card" height="100px" />
            </div>
            <Skeleton variant="card" height="300px" />
          </div>
        ) : mode === 'optimize' && optResult ? (
          <Card title="Optimizasyon Sonuçları & En İyi Parametreler">
            <OptimizerResults
              optResult={{
                ...optResult,
                id:
                  optResult.id ||
                  optResult.study_id ||
                  selectedHistoryId ||
                  (typeof window !== 'undefined'
                    ? new URLSearchParams(window.location.search).get('historyId')
                    : null),
              }}
              onApplyOptParams={applyOptParams}
            />
          </Card>
        ) : mode === 'compare' && compareResult ? (
          <Card title="Karşılaştırma Analizi">
            <ComparisonResults compareResult={compareResult} />
          </Card>
        ) : !activeResult ? (
          <StateView
            isEmpty
            emptyTitle={
              mode === 'compare'
                ? 'Karşılaştırma Bekleniyor'
                : mode === 'optimize'
                  ? 'Optimizasyon Bekleniyor'
                  : 'Backtest Bekleniyor'
            }
            emptyMessage={
              mode === 'compare'
                ? 'Karşılaştırma yapmak için geçmişten 2 test seçin.'
                : mode === 'optimize'
                  ? 'Bir parametre aralığı belirleyip optimizasyonu başlatın veya geçmiş bir çalışmayı seçin.'
                  : 'Simülasyon parametrelerini ayarlayıp testi çalıştırın veya geçmişten bir sonuç yükleyin.'
            }
          >
            <div />
          </StateView>
        ) : (
          <StandardResults activeResult={activeResult} />
        )}
      </div>

      {/* Entitlement / Feature Gating Modal */}
      <UpgradeModal isOpen={isUpgradeModalOpen} onClose={() => setIsUpgradeModalOpen(false)} />
    </div>
  );
}
