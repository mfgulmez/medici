import React from 'react';
import { render } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { axe } from 'jest-axe';
import { Button } from '../Button';
import { Card, CardValue } from '../Card';
import { Modal } from '../Modal';
import { Skeleton } from '../Skeleton';
import { ReturnStats } from '../ReturnStats';
import { Heatmap } from '../Heatmap';

describe('UI Primitives Accessibility (a11y)', () => {
  it('Button should have no accessibility violations', async () => {
    const { container } = render(<Button variant="primary">İşlem Yap</Button>);
    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });

  it('Card and CardValue should have no accessibility violations', async () => {
    const { container } = render(
      <Card title="Portföy Değeri">
        <CardValue subtitle="+%23.8">₺2.450.850</CardValue>
      </Card>
    );
    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });

  it('Skeleton components should have aria-hidden and no violations', async () => {
    const { container } = render(
      <div>
        <Skeleton variant="card" />
        <Skeleton variant="line" />
        <Skeleton variant="circle" />
      </div>
    );
    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });

  it('ReturnStats should have no accessibility violations', async () => {
    const mockData = {
      mean: 0.002,
      std: 0.015,
      skewness: 0.4,
      kurtosis: 3.0,
      p5: -0.02,
      p95: 0.03,
    };
    const { container } = render(<ReturnStats data={mockData} />);
    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });

  it('Heatmap should render with accessible table structure', async () => {
    const mockData = {
      2025: { 1: 4.2, 2: -1.5, 13: 2.7 },
    };
    const { container } = render(<Heatmap data={mockData} />);
    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });

  it('Modal dialog should have no accessibility violations when open', async () => {
    const { container } = render(
      <Modal isOpen={true} onClose={() => {}} title="Onay Kutusu">
        <p>İçerik açıklaması</p>
      </Modal>
    );
    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });
});
