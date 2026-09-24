import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { ActiveSignals } from '../ActiveSignals';
import React from 'react';
import type { Signal } from '../../../types/signals';
import { useModalStore } from '../../../stores/useModalStore';

describe('ActiveSignals Component', () => {
  it('renders loading skeleton when isSignalsLoading is true', () => {
    const { container } = render(<ActiveSignals isSignalsLoading={true} />);
    expect(container.querySelectorAll('.animate-pulse').length).toBeGreaterThan(0);
  });

  it('renders empty placeholder when signals list is empty', () => {
    render(<ActiveSignals signals={[]} isSignalsLoading={false} />);
    expect(screen.getByText('Aktif Sinyal Yok')).toBeInTheDocument();
  });

  it('renders active signal cards and handles onSignalClick', () => {
    const mockSignals: Signal[] = [
      {
        id: 'sig_1',
        asset_code: 'THYAO',
        signal_type: 'MOMENTUM_BREAKOUT',
        action: 'BUY',
        confidence: 85,
        message: 'Trend kırılımı gerçekleşti.',
        created_at: '2026-08-31T10:00:00Z',
        is_active: true,
      },
    ];

    const handleClick = vi.fn();
    render(
      <ActiveSignals signals={mockSignals} isSignalsLoading={false} onSignalClick={handleClick} />
    );

    expect(screen.getByText('THYAO')).toBeInTheDocument();
    expect(screen.getByText('BUY')).toBeInTheDocument();
    expect(screen.getByText(/85/)).toBeInTheDocument();

    fireEvent.click(screen.getByText('THYAO'));
    expect(handleClick).toHaveBeenCalledWith(mockSignals[0]);
  });

  it('renders model provenance badge when strategy_profile_id is present', () => {
    const mockSignals: Signal[] = [
      {
        id: 'sig_2',
        asset_code: 'GARAN',
        signal_type: 'RSI',
        action: 'BUY',
        confidence: 90,
        message: 'RSI Oversold',
        created_at: '2026-08-31T10:00:00Z',
        is_active: true,
        strategy_profile_id: 'strat_bist_v2',
      },
    ];

    render(<ActiveSignals signals={mockSignals} isSignalsLoading={false} />);

    expect(screen.getByText('GARAN')).toBeInTheDocument();
    expect(screen.getByText(/bist_v2/)).toBeInTheDocument();
  });

  it('opens agent drawer with contextTicker and initialPrompt when Analiz Et clicked', () => {
    useModalStore.getState().closeModal();

    const mockSignals: Signal[] = [
      {
        id: 'sig_3',
        asset_code: 'AKBNK',
        signal_type: 'MOMENTUM_BREAKOUT',
        action: 'BUY',
        confidence: 88,
        message: 'Momentum kırılımı',
        created_at: '2026-08-31T10:00:00Z',
        is_active: true,
      },
    ];

    const handleSignalClick = vi.fn();
    render(
      <ActiveSignals
        signals={mockSignals}
        isSignalsLoading={false}
        onSignalClick={handleSignalClick}
      />
    );

    const analyzeBtn = screen.getByRole('button', {
      name: /AKBNK Hakkında AI Analizi Al|Explain AKBNK/i,
    });
    expect(analyzeBtn).toBeInTheDocument();
    fireEvent.click(analyzeBtn);

    const state = useModalStore.getState();
    expect(state.activeModal).toBe('agent');
    expect(state.modalData?.contextTicker).toBe('AKBNK');
    expect(state.modalData?.initialPrompt).toContain('AKBNK');
    expect(handleSignalClick).not.toHaveBeenCalled();
  });
});
