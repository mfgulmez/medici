import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { SlideToConfirm } from '../SlideToConfirm';

describe('SlideToConfirm', () => {
  it('renders default label and accessibility fallback trigger', () => {
    render(<SlideToConfirm onConfirm={vi.fn()} />);

    expect(screen.getByText('Acil Durdurmak İçin Sağa Kaydırın')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '(Tek tıkla onayla)' })).toBeInTheDocument();
  });

  it('triggers onConfirm when accessibility fallback button is clicked', async () => {
    const onConfirm = vi.fn();
    render(<SlideToConfirm onConfirm={onConfirm} />);

    const fallbackBtn = screen.getByRole('button', { name: '(Tek tıkla onayla)' });
    fireEvent.click(fallbackBtn);

    expect(onConfirm).toHaveBeenCalledTimes(1);
  });

  it('renders with warning and primary variants', () => {
    const { rerender } = render(<SlideToConfirm variant="warning" onConfirm={vi.fn()} />);
    expect(screen.getByText('Acil Durdurmak İçin Sağa Kaydırın')).toBeInTheDocument();

    rerender(<SlideToConfirm variant="primary" onConfirm={vi.fn()} />);
    expect(screen.getByText('Acil Durdurmak İçin Sağa Kaydırın')).toBeInTheDocument();
  });

  it('renders custom text and handles disabled/loading state', () => {
    render(<SlideToConfirm label="Onaylamak İçin Kaydırın" isLoading={true} onConfirm={vi.fn()} />);
    expect(screen.getByText('İşleniyor...')).toBeInTheDocument();
  });
});
