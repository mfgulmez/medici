import React from 'react';
import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { Badge } from '../Badge';

describe('Badge Primitive', () => {
  it('renders children with default neutral styling', () => {
    render(<Badge>DRAFT</Badge>);
    const badge = screen.getByText('DRAFT');
    expect(badge).toBeInTheDocument();
    expect(badge.className).toContain('text-text-muted');
  });

  it('renders semantic variants correctly', () => {
    const { rerender } = render(<Badge variant="success">BUY</Badge>);
    expect(screen.getByText('BUY').className).toContain('text-success');

    rerender(<Badge variant="danger">SELL</Badge>);
    expect(screen.getByText('SELL').className).toContain('text-danger');

    rerender(<Badge variant="warning">HOLD</Badge>);
    expect(screen.getByText('HOLD').className).toContain('text-warning');
  });
});
