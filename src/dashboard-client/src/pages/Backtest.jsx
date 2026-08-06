import React, { useState, useEffect } from 'react';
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

export function Backtest() {
  const [mode, setMode] = useState('backtest'); // 'backtest', 'optimize', 'compare'
  
  const [activeResult, setActiveResult] = useState(null);
  const [optResult, setOptResult] = useState(null);
  
  const [selectedHistoryId, setSelectedHistoryId] = useState(null);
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

  const applyOptParams = (params) => {
    toast.info('Optimized params selected. In a full implementation, this updates the backtest configuration form.');
    setMode('backtest');
  };

  const isLoading = runMutation.isPending || optMutation.isPending || isResultLoading || isCompareLoading;

  return (
    <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
      {/* Sidebar Configuration & History */}
      <div className="lg:col-span-1 space-y-6">
        <Card title="Mode">
          <div role="tablist" aria-label="Backtest Modes" className="flex bg-[rgba(255,255,255,0.05)] rounded p-1 mb-2">
            <button 
              role="tab"
              aria-selected={mode === 'backtest'}
              className={`flex-1 text-xs py-1.5 rounded focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)] ${mode === 'backtest' ? 'bg-[var(--color-primary)] text-white' : 'text-gray-400'}`}
              onClick={() => setMode('backtest')}
            >Standard</button>
            <button 
              role="tab"
              aria-selected={mode === 'optimize'}
              className={`flex-1 text-xs py-1.5 rounded focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)] ${mode === 'optimize' ? 'bg-[var(--color-warning)] text-black font-bold' : 'text-gray-400'}`}
              onClick={() => setMode('optimize')}
            >Optimize</button>
            <button 
              role="tab"
              aria-selected={mode === 'compare'}
              className={`flex-1 text-xs py-1.5 rounded focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)] ${mode === 'compare' ? 'bg-[var(--color-accent-purple)] text-white' : 'text-gray-400'}`}
              onClick={() => setMode('compare')}
            >Compare</button>
          </div>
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
          <div className="w-full h-[500px] flex items-center justify-center border border-white/10 rounded-lg bg-[rgba(255,255,255,0.02)]">
            <div className="flex flex-col items-center gap-3">
              <div className="w-8 h-8 border-2 border-[var(--color-primary)] border-t-transparent rounded-full animate-spin"></div>
              <span className="text-[var(--color-text-muted)] text-sm tracking-widest uppercase">Calculating...</span>
            </div>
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
