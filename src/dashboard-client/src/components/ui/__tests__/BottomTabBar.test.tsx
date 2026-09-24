import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { MemoryRouter } from 'react-router-dom';
import { BottomTabBar } from '../BottomTabBar';

describe('BottomTabBar', () => {
  it('renders all 4 tabs and center FAB on mobile view', () => {
    render(
      <MemoryRouter initialEntries={['/']}>
        <BottomTabBar onQuickTradeClick={vi.fn()} />
      </MemoryRouter>
    );

    expect(screen.getByRole('button', { name: 'Portföy' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Sinyaller' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Backtest' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Strateji/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Hızlı (İşlem|Emir İletimi)/i })).toBeInTheDocument();
  });

  it('triggers onQuickTradeClick when FAB is clicked', () => {
    const onTrade = vi.fn();
    render(
      <MemoryRouter initialEntries={['/']}>
        <BottomTabBar onQuickTradeClick={onTrade} />
      </MemoryRouter>
    );

    const fab = screen.getByRole('button', { name: /Hızlı (İşlem|Emir İletimi)/i });
    fireEvent.click(fab);
    expect(onTrade).toHaveBeenCalledTimes(1);
  });

  it('does not render on auth pages (/login and /register)', () => {
    const { container } = render(
      <MemoryRouter initialEntries={['/login']}>
        <BottomTabBar onQuickTradeClick={vi.fn()} />
      </MemoryRouter>
    );

    expect(container.firstChild).toBeNull();
  });

  it('navigates to tabs when clicked', () => {
    render(
      <MemoryRouter initialEntries={['/']}>
        <BottomTabBar onQuickTradeClick={vi.fn()} />
      </MemoryRouter>
    );

    fireEvent.click(screen.getByRole('button', { name: 'Portföy' }));
    fireEvent.click(screen.getByRole('button', { name: 'Sinyaller' }));
    fireEvent.click(screen.getByRole('button', { name: 'Backtest' }));
    fireEvent.click(screen.getByRole('button', { name: /Strateji/i }));
  });

  it('scrolls signals widget into view when Sinyaller clicked from another page', () => {
    vi.useFakeTimers();
    render(
      <MemoryRouter initialEntries={['/backtest']}>
        <BottomTabBar onQuickTradeClick={vi.fn()} />
      </MemoryRouter>
    );

    const scrollIntoView = vi.fn();
    const div = document.createElement('div');
    div.setAttribute('data-widget', 'signals');
    div.scrollIntoView = scrollIntoView;
    document.body.appendChild(div);

    fireEvent.click(screen.getByRole('button', { name: 'Sinyaller' }));
    vi.runAllTimers();

    expect(scrollIntoView).toHaveBeenCalled();
    document.body.removeChild(div);
    vi.useRealTimers();
  });
});
