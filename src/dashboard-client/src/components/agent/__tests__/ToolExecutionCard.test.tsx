import React from 'react';
import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { ToolExecutionCard } from '../ToolExecutionCard';

describe('ToolExecutionCard', () => {
  it('renders get_stock_analysis in running state', () => {
    render(
      <ToolExecutionCard toolName="get_stock_analysis" args={{ ticker: 'THYAO' }} state="running" />
    );

    const card = screen.getByTestId('tool-execution-card');
    expect(card).toBeInTheDocument();
    expect(card).toHaveAttribute('role', 'status');
    expect(card).toHaveAttribute('aria-live', 'polite');
    expect(screen.getByText(/Teknik Analiz Motoru Çalışıyor/i)).toBeInTheDocument();
    expect(screen.getByText(/THYAO göstergeleri/i)).toBeInTheDocument();
  });

  it('renders get_stock_analysis in completed state', () => {
    render(
      <ToolExecutionCard
        toolName="get_stock_analysis"
        args={{ ticker: 'BIMAS' }}
        state="completed"
      />
    );

    expect(screen.getByText(/Teknik Analiz Tamamlandı/i)).toBeInTheDocument();
    expect(screen.getByText(/BIMAS göstergeleri/i)).toBeInTheDocument();
  });

  it('renders get_portfolio_allocation properly', () => {
    render(<ToolExecutionCard toolName="get_portfolio_allocation" state="running" />);

    expect(screen.getByText(/Portföy Varlık Dağılımı Hesaplanıyor/i)).toBeInTheDocument();
    expect(screen.getByText(/Mevcut pozisyonlar, ağırlıklar/i)).toBeInTheDocument();
  });

  it('renders run_quick_backtest properly', () => {
    render(
      <ToolExecutionCard
        toolName="run_quick_backtest"
        args={{ ticker: 'ASELS', days: 60 }}
        state="completed"
      />
    );

    expect(screen.getByText(/Backtest Simülasyonu Tamamlandı/i)).toBeInTheDocument();
    expect(screen.getByText(/ASELS için 60 günlük/i)).toBeInTheDocument();
  });

  it('handles unknown tool gracefully with fallback', () => {
    render(
      <ToolExecutionCard toolName="custom_unknown_tool" args={{ param: 'value' }} state="running" />
    );

    expect(screen.getByText(/custom_unknown_tool Çalıştırılıyor/i)).toBeInTheDocument();
  });

  it('renders error state properly', () => {
    render(
      <ToolExecutionCard toolName="get_stock_analysis" args={{ ticker: 'INVALID' }} state="error" />
    );

    const card = screen.getByTestId('tool-execution-card');
    expect(card).toHaveAttribute('data-tool-state', 'error');
  });
});
