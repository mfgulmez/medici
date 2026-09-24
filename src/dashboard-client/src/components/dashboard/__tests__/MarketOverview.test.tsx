import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { MarketOverview } from '../MarketOverview';
import React from 'react';

describe('MarketOverview Component', () => {
  it('renders loading skeleton when isMarketLoading is true', () => {
    const { container } = render(
      <MarketOverview
        isMarketLoading={true}
        activeMarketTab="currencies"
        setActiveMarketTab={vi.fn()}
        marketSearch=""
        setMarketSearch={vi.fn()}
      />
    );
    expect(container.querySelectorAll('.animate-pulse').length).toBeGreaterThan(0);
  });

  it('renders tabs and allows tab switching', () => {
    const setActiveTab = vi.fn();
    render(
      <MarketOverview
        isMarketLoading={false}
        activeMarketTab="currencies"
        setActiveMarketTab={setActiveTab}
        marketSearch=""
        setMarketSearch={vi.fn()}
        market={{ currencies: { 'USD/TRY': '38.50' } } as any}
      />
    );

    expect(screen.getByText(/Currencies|Döviz/i)).toBeInTheDocument();
    expect(screen.getByText(/BİST/i)).toBeInTheDocument();

    fireEvent.click(screen.getByText(/BİST/i));
    expect(setActiveTab).toHaveBeenCalledWith('bist');
  });
});
