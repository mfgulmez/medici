import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { ActiveSignals } from '../ActiveSignals';
import React from 'react';
import type { Signal } from '../../../types/signals';

describe('ActiveSignals Component', () => {
  it('renders loading skeleton when isSignalsLoading is true', () => {
    const { container } = render(<ActiveSignals isSignalsLoading={true} />);
    expect(container.querySelectorAll('.animate-pulse').length).toBeGreaterThan(0);
  });

  it('renders empty placeholder when signals list is empty', () => {
    render(<ActiveSignals signals={[]} isSignalsLoading={false} />);
    expect(screen.getByText('Yeni sinyaller oluştuğunda burada görünecek.')).toBeInTheDocument();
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
});
