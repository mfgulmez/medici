import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { BacktestHistoryList } from '../BacktestHistoryList';

describe('BacktestHistoryList Component', () => {
  const mockBacktestHistory = [
    {
      id: 'bt_20260101_TIE_sr1.50',
      label: 'Strateji Alpha',
      run_date: '2026-01-01T10:00:00Z',
      total_return_pct: 25.4,
      start_date: '2025-01-01',
      config: { funds_to_trade: ['TIE'] },
    },
  ];

  const mockOptimizerHistory = [
    {
      id: 'opt_20260101_grid_sharpe_s2.00',
      label: 'Optimizasyon Beta',
      run_date: '2026-01-01T11:00:00Z',
      method: 'grid',
      objective: 'sharpe',
      best_score: 2.15,
      total_combinations_tested: 50,
      is_statistically_significant: true,
    },
  ];

  it('renders backtest items with label and return', () => {
    render(
      <BacktestHistoryList
        history={mockBacktestHistory}
        isLoading={false}
        mode="backtest"
        selectedHistoryId={null}
        compareIds={[]}
        onSelect={vi.fn()}
        onToggleCompare={vi.fn()}
      />
    );

    expect(screen.getByText('Strateji Alpha')).toBeInTheDocument();
    expect(screen.getByText('25.40%')).toBeInTheDocument();
  });

  it('renders optimizer items with method, label, and score', () => {
    render(
      <BacktestHistoryList
        history={mockOptimizerHistory}
        isLoading={false}
        mode="optimize"
        selectedHistoryId={null}
        compareIds={[]}
        onSelect={vi.fn()}
        onToggleCompare={vi.fn()}
      />
    );

    expect(screen.getByText('Optimizasyon Beta')).toBeInTheDocument();
    expect(screen.getByText('SR 2.15')).toBeInTheDocument();
    expect(screen.getByText(/50 kombinasyon/i)).toBeInTheDocument();
  });

  it('triggers inline rename and calls onRename with new label', async () => {
    const handleRename = vi.fn();
    render(
      <BacktestHistoryList
        history={mockBacktestHistory}
        isLoading={false}
        mode="backtest"
        selectedHistoryId={null}
        compareIds={[]}
        onSelect={vi.fn()}
        onToggleCompare={vi.fn()}
        onRename={handleRename}
      />
    );

    // Click rename pencil button
    const renameBtn = screen.getByLabelText(
      /(Rename backtest run|Backtest kaydını yeniden adlandır)/i
    );
    fireEvent.click(renameBtn);

    // Input should appear
    const input = screen.getByPlaceholderText('İsim girin...');
    expect(input).toBeInTheDocument();
    expect((input as HTMLInputElement).value).toBe('Strateji Alpha');

    // Change input value
    fireEvent.change(input, { target: { value: 'Yeni Strateji' } });

    // Click save button (Check icon)
    const saveBtn = screen.getByLabelText(/(Save|Kaydet)/i);
    fireEvent.click(saveBtn);

    expect(handleRename).toHaveBeenCalledWith('bt_20260101_TIE_sr1.50', 'Yeni Strateji');
  });

  it('calls onDelete when delete button is clicked', () => {
    const handleDelete = vi.fn();
    render(
      <BacktestHistoryList
        history={mockBacktestHistory}
        isLoading={false}
        mode="backtest"
        selectedHistoryId={null}
        compareIds={[]}
        onSelect={vi.fn()}
        onToggleCompare={vi.fn()}
        onDelete={handleDelete}
      />
    );

    const deleteBtn = screen.getByLabelText(/(Delete backtest run|Backtest kaydını sil)/i);
    fireEvent.click(deleteBtn);

    expect(handleDelete).toHaveBeenCalledWith('bt_20260101_TIE_sr1.50');
  });

  it('correctly resolves fund names from index ID with timestamp (e.g. bt_20260901_130201_mixed_sr0.00)', () => {
    const historyWithTimestampId = [
      {
        id: 'bt_20260901_130201_mixed_sr0.00',
        saved_at: '2026-09-01T13:02:01.000Z',
        total_return_pct: 0.0,
        start_date: '2024-01-01',
        end_date: '2024-06-01',
      },
    ];

    render(
      <BacktestHistoryList
        history={historyWithTimestampId}
        isLoading={false}
        mode="backtest"
        selectedHistoryId={null}
        compareIds={[]}
        onSelect={vi.fn()}
        onToggleCompare={vi.fn()}
      />
    );

    // Should display 'mixed' and not '130201'
    expect(screen.getByText(/mixed/i)).toBeInTheDocument();
    expect(screen.queryByText(/130201 \|/i)).toBeNull();
  });
});
