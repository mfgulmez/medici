import React from 'react';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, it, expect, vi } from 'vitest';
import { StateView } from '../StateView';

describe('StateView Primitive', () => {
  it('renders loading skeleton when isLoading is true', () => {
    render(
      <StateView isLoading>
        <div>Asıl Veri</div>
      </StateView>
    );

    expect(screen.queryByText('Asıl Veri')).not.toBeInTheDocument();
    expect(screen.getAllByTestId('skeleton').length).toBeGreaterThan(0);
  });

  it('renders error alert with retry button when isError is true', async () => {
    const handleRetry = vi.fn();
    render(
      <StateView isError error="Sunucu yanıt vermedi" onRetry={handleRetry}>
        <div>Asıl Veri</div>
      </StateView>
    );

    expect(screen.getByRole('alert')).toBeInTheDocument();
    expect(screen.getByText('Sunucu yanıt vermedi')).toBeInTheDocument();

    const retryBtn = screen.getByRole('button', { name: /Yeniden Dene/i });
    expect(retryBtn).toBeInTheDocument();
    await userEvent.click(retryBtn);
    expect(handleRetry).toHaveBeenCalledTimes(1);
  });

  it('renders empty placeholder when isEmpty is true', () => {
    render(
      <StateView isEmpty emptyTitle="Sinyal Yok" emptyMessage="Aktif sinyal bulunamadı.">
        <div>Asıl Veri</div>
      </StateView>
    );

    expect(screen.getByText('Sinyal Yok')).toBeInTheDocument();
    expect(screen.getByText('Aktif sinyal bulunamadı.')).toBeInTheDocument();
  });

  it('renders children when data is present', () => {
    render(
      <StateView>
        <div>Portföy Listesi</div>
      </StateView>
    );

    expect(screen.getByText('Portföy Listesi')).toBeInTheDocument();
  });
});
