import React from 'react';
import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { Skeleton } from '../Skeleton';

describe('Skeleton Component', () => {
  it('renders line variant with aria-hidden', () => {
    render(<Skeleton variant="line" />);
    const el = screen.getByTestId('skeleton');
    expect(el).toBeInTheDocument();
    expect(el).toHaveAttribute('aria-hidden', 'true');
    expect(el.className).toContain('h-4');
  });

  it('renders card and circle variants', () => {
    const { rerender } = render(<Skeleton variant="card" />);
    expect(screen.getByTestId('skeleton').className).toContain('h-32');

    rerender(<Skeleton variant="circle" />);
    expect(screen.getByTestId('skeleton').className).toContain('rounded-full');
  });

  it('applies custom width and height styles', () => {
    render(<Skeleton width="200px" height="50px" />);
    const el = screen.getByTestId('skeleton');
    expect(el).toHaveStyle({ width: '200px', height: '50px' });
  });
});
