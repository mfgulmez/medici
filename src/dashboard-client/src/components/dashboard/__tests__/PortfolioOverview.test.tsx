import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { PortfolioOverview } from '../PortfolioOverview';
import { useModalStore } from '../../../stores/useModalStore';
import React from 'react';

// Mock chartjs components to avoid canvas context rendering in jsdom
vi.mock('react-chartjs-2', () => ({
  Line: () => <div data-testid="line-chart">LineChart</div>,
  Doughnut: () => <div data-testid="doughnut-chart">DoughnutChart</div>,
}));

describe('PortfolioOverview Component', () => {
  it('renders loading skeletons when isPortfolioLoading is true', () => {
    const { container } = render(
      <PortfolioOverview isPortfolioLoading={true} isPerfLoading={true} />
    );
    expect(container.querySelectorAll('.animate-pulse').length).toBeGreaterThan(0);
  });

  it('renders formatted portfolio value and return percentages when data is loaded', () => {
    const mockData: any = {
      total_value: '2450850.00',
      total_cost: '1980000.00',
      total_return: '470850.00',
      total_return_pct: 23.78,
      holdings: [],
      cash_balance: '867850.00',
      allocation: { BIST: 60, TEFAS: 40 },
    };

    render(<PortfolioOverview portfolio={mockData} isPortfolioLoading={false} />);

    expect(screen.getByText(/Net Portföy Değeri|Total Value/i)).toBeInTheDocument();
    expect(screen.getByText(/Toplam Getiri|Total Return/i)).toBeInTheDocument();
    expect(screen.getByText('+23.78%')).toBeInTheDocument();
  });

  it('opens agent drawer with asset allocation prompt when AI Analizi clicked', () => {
    useModalStore.getState().closeModal();

    render(
      <PortfolioOverview
        portfolio={{ allocation: { BIST: 50, TEFAS: 50 } } as any}
        isPortfolioLoading={false}
      />
    );

    const aiBtn = screen.getByRole('button', {
      name: /Portföy Dağılımını AI ile Değerlendir|AI Analizi/i,
    });
    expect(aiBtn).toBeInTheDocument();
    fireEvent.click(aiBtn);

    const state = useModalStore.getState();
    expect(state.activeModal).toBe('agent');
    expect(state.modalData?.initialPrompt).toContain('varlık dağılımımı');
  });
});
