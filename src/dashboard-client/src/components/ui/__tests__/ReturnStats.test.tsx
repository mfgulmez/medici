import React from 'react';
import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { ReturnStats } from '../ReturnStats';

describe('ReturnStats Component', () => {
  it('renders empty fallback when data is null', () => {
    render(<ReturnStats data={null} />);
    expect(screen.getByText(/İstatistik Bulunamadı|bulunamadı/i)).toBeInTheDocument();
  });

  it('renders all 6 statistical metrics correctly', () => {
    render(
      <ReturnStats
        data={{
          mean: 0.0125,
          std: 0.021,
          skewness: -0.45,
          kurtosis: 3.12,
          p5: -0.035,
          p95: 0.045,
        }}
      />
    );

    expect(screen.getByText('Ortalama Getiri (Günlük)')).toBeInTheDocument();
    expect(screen.getByText('1.25%')).toBeInTheDocument();
    expect(screen.getByText('2.10%')).toBeInTheDocument();
    expect(screen.getByText('-0.45')).toBeInTheDocument();
    expect(screen.getByText('3.12')).toBeInTheDocument();
    expect(screen.getByText('-3.50%')).toBeInTheDocument();
    expect(screen.getByText('4.50%')).toBeInTheDocument();
  });

  it('renders loading skeleton when isLoading is true', () => {
    const { container } = render(<ReturnStats isLoading={true} />);
    expect(container.querySelectorAll('.animate-pulse').length).toBeGreaterThan(0);
  });

  it('handles negative mean, positive skewness, and empty fallback values', () => {
    render(<ReturnStats data={{ mean: -0.05, skewness: 0.2 }} />);
    expect(screen.getByText('-5.00%')).toHaveClass('text-danger');
    expect(screen.getByText('0.20')).toHaveClass('text-success');
    expect(screen.getAllByText('0.00%').length).toBeGreaterThan(0);
  });
});
