import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { HoldingsTable } from '../HoldingsTable';
import { useModalStore } from '../../../stores/useModalStore';
import React from 'react';

describe('HoldingsTable Component', () => {
  it('renders loading skeleton when isPortfolioLoading is true', () => {
    const { container } = render(<HoldingsTable isPortfolioLoading={true} />);
    expect(container.querySelectorAll('.animate-pulse').length).toBeGreaterThan(0);
  });

  it('renders empty table message when portfolio has no holdings', () => {
    render(<HoldingsTable portfolio={{ holdings: [] } as any} isPortfolioLoading={false} />);
    expect(screen.getByText('Portföyde Varlık Yok')).toBeInTheDocument();
  });

  it('renders holdings rows with asset codes and handles click', () => {
    const mockPortfolio: any = {
      holdings: [
        {
          asset_code: 'THYAO',
          asset_type: 'BIST',
          quantity: '100',
          cost_basis: '250.00',
          current_price: '300.00',
          current_value: '30000.00',
          pnl: '5000.00',
          pnl_pct: 20.0,
        },
      ],
    };

    const handleAssetClick = vi.fn();
    render(
      <HoldingsTable
        portfolio={mockPortfolio}
        isPortfolioLoading={false}
        onAssetClick={handleAssetClick}
      />
    );

    const thyaoElements = screen.getAllByText('THYAO');
    expect(thyaoElements.length).toBeGreaterThan(0);
    expect(screen.getAllByText('BIST').length).toBeGreaterThan(0);

    // Clicking table row triggers onAssetClick
    const tableRow = screen.getByRole('row', { name: /THYAO/i });
    fireEvent.click(tableRow);
    expect(handleAssetClick).toHaveBeenCalledWith('THYAO', true, 'BIST');
  });

  it('opens agent drawer with holding context and prompt when AI Analizi clicked', () => {
    useModalStore.getState().closeModal();

    const mockPortfolio: any = {
      holdings: [
        {
          asset_code: 'FROTO',
          asset_type: 'BIST',
          quantity: '50',
          cost_basis: '1000.00',
          current_price: '1100.00',
          current_value: '55000.00',
          pnl: '5000.00',
          pnl_pct: 10.0,
        },
      ],
    };

    const handleAssetClick = vi.fn();
    render(
      <HoldingsTable
        portfolio={mockPortfolio}
        isPortfolioLoading={false}
        onAssetClick={handleAssetClick}
      />
    );

    const aiBtns = screen.getAllByRole('button', {
      name: /FROTO Hakkında AI Analizi Al|FROTO AI Analizi/i,
    });
    expect(aiBtns.length).toBeGreaterThan(0);
    fireEvent.click(aiBtns[0]);

    const state = useModalStore.getState();
    expect(state.activeModal).toBe('agent');
    expect(state.modalData?.contextTicker).toBe('FROTO');
    expect(state.modalData?.initialPrompt).toContain('FROTO');
    expect(handleAssetClick).not.toHaveBeenCalled();
  });
});
