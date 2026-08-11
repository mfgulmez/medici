import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import * as Tabs from '@radix-ui/react-tabs';
import { Card } from '../components/ui/Card';
import { 
  useBacktestHistory, 
  useRunBacktest, 
  useBacktestResult,
  useRunOptimizer,
  useCompareBacktests 
} from '../hooks/useBacktest';
import { toast } from 'sonner';

import { BacktestForm } from '../components/backtest/BacktestForm';
import { BacktestHistoryList } from '../components/backtest/BacktestHistoryList';
import { StandardResults } from '../components/backtest/results/StandardResults';
import { OptimizerResults } from '../components/backtest/results/OptimizerResults';
import { ComparisonResults } from '../components/backtest/results/ComparisonResults';
import { Skeleton } from '../components/ui/Skeleton';

export default function Backtest() {
  const [searchParams, setSearchParams] = useSearchParams();
  
  const mode = searchParams.get('mode') || 'backtest'; // 'backtest', 'optimize', 'compare'
  const selectedHistoryIdParam = searchParams.get('historyId');
  const selectedHistoryId = selectedHistoryIdParam ? 
    (isNaN(Number(selectedHistoryIdParam)) ? selectedHistoryIdParam : Number(selectedHistoryIdParam)) 
    : null;
    
  const setMode = (newMode) => {
    setSearchParams(prev => {
      prev.set('mode', newMode);
      return prev;
    }, { replace: true });
  };
  
  const setSelectedHistoryId = (id) => {
    setSearchParams(prev => {
      if (id) prev.set('historyId', id);
      else prev.delete('historyId');
      return prev;
    }, { replace: true });
  };
  
  const [activeResult, setActiveResult] = useState(null);
  const [optResult, setOptResult] = useState(null);
  
  const [compareIds, setCompareIds] = useState([]);

  const { data: history, isLoading: isHistoryLoading } = useBacktestHistory();
  const { data: fetchedResult, isLoading: isResultLoading } = useBacktestResult(selectedHistoryId);
  const { data: compareResult, isLoading: isCompareLoading } = useCompareBacktests(compareIds[0], compareIds[1]);
  
  const runMutation = useRunBacktest();
  const optMutation = useRunOptimizer();

  useEffect(() => {
    if (mode === 'backtest' && fetchedResult) {
      setActiveResult(fetchedResult.result || fetchedResult);
    }
  }, [fetchedResult, mode]);

  const handleRun = async (config) => {
    try {
      if (mode === 'optimize') {
        const res = await optMutation.mutateAsync(config);
        setOptResult(res);
        toast.success("Optimization completed successfully.");
      } else {
        const res = await runMutation.mutateAsync(config);
        if (res && res.id) {
           setSelectedHistoryId(res.id);
        } else if (res && res.result_id) {
           setSelectedHistoryId(res.result_id);
        } else {
           setActiveResult(res.result || res);
        }
        toast.success("Backtest completed successfully.");
      }
    } catch (error) {
      console.error("Failed to run", error);
      const errMsg = error.response?.data?.detail || "Execution failed. Check console.";
      toast.error(`Error: ${errMsg}`);
    }
  };

  const toggleCompareId = (id) => {
    setCompareIds(prev => {
      if (prev.includes(id)) return prev.filter(x => x !== id);
      if (prev.length < 2) return [...prev, id];
      return [prev[1], id];
    });
  };

  const applyOptParams = (_params) => {
    toast.info('Optimized params selected. In a full implementation, this updates the backtest configuration form.');
    setMode('backtest');
  };

  const isLoading = runMutation.isPending || optMutation.isPending || isResultLoading || isCompareLoading;

  return (
    <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
      {/* Sidebar Configuration & History */}
      <div className="lg:col-span-1 space-y-6">
        <Card title="Mode">
          <Tabs.Root value={mode} onValueChange={setMode}>
            <Tabs.List aria-label="Backtest Modes" className="flex bg-[rgba(255,255,255,0.05)] rounded p-1 mb-2">
              <Tabs.Trigger 
                value="backtest"
                className="flex-1 text-xs py-1.5 rounded focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)] data-[state=active]:bg-[var(--color-primary)] data-[state=active]:text-white text-[var(--color-text-muted)]"
              >Standard</Tabs.Trigger>
              <Tabs.Trigger 
                value="optimize"
                className="flex-1 text-xs py-1.5 rounded focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)] data-[state=active]:bg-[var(--color-warning)] data-[state=active]:text-black data-[state=active]:font-bold text-[var(--color-text-muted)]"
              >Optimize</Tabs.Trigger>
              <Tabs.Trigger 
                value="compare"
                className="flex-1 text-xs py-1.5 rounded focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)] data-[state=active]:bg-[var(--color-accent-purple)] data-[state=active]:text-white text-[var(--color-text-muted)]"
              >Compare</Tabs.Trigger>
            </Tabs.List>
          </Tabs.Root>
        </Card>

        {mode !== 'compare' && (
          <Card title="Configuration">
            <BacktestForm 
              mode={mode} 
              onSubmit={handleRun} 
              isLoading={isLoading} 
            />
          </Card>
        )}

        <Card title={mode === 'compare' ? "Select 2 to Compare" : "History"} className="max-h-[300px] overflow-y-auto">
          <BacktestHistoryList 
            history={history}
            isLoading={isHistoryLoading}
            mode={mode}
            selectedHistoryId={selectedHistoryId}
            compareIds={compareIds}
            onSelect={setSelectedHistoryId}
            onToggleCompare={toggleCompareId}
          />
        </Card>
      </div>

      {/* Main Results */}
      <div className="lg:col-span-3 space-y-6">
        {isLoading ? (
          <div className="space-y-4">
             <Skeleton className="h-[200px] w-full rounded-lg" />
             <div className="grid grid-cols-3 gap-4">
                 <Skeleton className="h-[100px] w-full rounded-lg" />
                 <Skeleton className="h-[100px] w-full rounded-lg" />
                 <Skeleton className="h-[100px] w-full rounded-lg" />
             </div>
             <Skeleton className="h-[300px] w-full rounded-lg" />
          </div>
        ) : mode === 'optimize' && optResult ? (
          <Card title="Optimization Results">
            <OptimizerResults optResult={optResult} onApplyOptParams={applyOptParams} />
          </Card>
        ) : mode === 'compare' && compareResult ? (
          <Card title="Comparison Results">
            <ComparisonResults compareResult={compareResult} />
          </Card>
        ) : !activeResult ? (
          <div className="w-full h-[500px] flex items-center justify-center border border-white/10 rounded-lg bg-[rgba(255,255,255,0.02)]">
            <div className="text-[var(--color-text-muted)] text-center">
               <p>{mode === 'compare' ? 'Select exactly 2 backtests to compare.' : 'Run a backtest or select one from history to view results.'}</p>
            </div>
          </div>
        ) : (
          <StandardResults activeResult={activeResult} />
        )}
      </div>
    </div>
  );
}
