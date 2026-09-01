import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { HoldingsTable } from '../HoldingsTable';
import React from 'react';

describe('HoldingsTable Component', () => {
  it('renders loading skeleton when isPortfolioLoading is true', () => {
    const { container } = render(<HoldingsTable isPortfolioLoading={true} />);
    expect(container.querySelectorAll('.animate-pulse').length).toBeGreaterThan(0);
  });

  it('renders empty table message when portfolio has no holdings', () => {
    render(<HoldingsTable portfolio={{ holdings: [] } as any} isPortfolioLoading={false} />);
    expect(screen.getByText('Portföyünüzde henüz bir varlık bulunmuyor.')).toBeInTheDocument();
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

    expect(screen.getByText('THYAO')).toBeInTheDocument();
    expect(screen.getByText('BIST')).toBeInTheDocument();

    fireEvent.click(screen.getByText('THYAO'));
    expect(handleAssetClick).toHaveBeenCalledWith('THYAO', true, 'BIST');
  });
});
