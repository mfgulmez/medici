import React from 'react';
import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { Heatmap } from '../Heatmap';

describe('Heatmap Component', () => {
  it('renders fallback message when data is empty or missing', () => {
    render(<Heatmap data={{}} />);
    expect(screen.getByText('Aylık getiri verisi bulunamadı.')).toBeInTheDocument();
  });

  it('renders table headers and year row with return percentages', () => {
    const mockData = {
      2025: {
        1: 5.2,
        2: -1.8,
        13: 3.4, // YTD
      },
    };

    render(<Heatmap data={mockData} />);
    expect(screen.getByRole('table')).toBeInTheDocument();
    expect(screen.getByText('2025')).toBeInTheDocument();
    expect(screen.getByText('+5.2%')).toBeInTheDocument();
    expect(screen.getByText('-1.8%')).toBeInTheDocument();
    expect(screen.getByText('+3.4%')).toBeInTheDocument();
  });
});
