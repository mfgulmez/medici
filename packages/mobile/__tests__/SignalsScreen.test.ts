import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import ReactTestRenderer, { act } from 'react-test-renderer';
import { SignalsScreen } from '../src/screens/SignalsScreen';
import * as shared from '@medici/shared';

vi.mock('@medici/shared', async () => {
  const actual = await vi.importActual<any>('@medici/shared');
  return {
    ...actual,
    useSignals: vi.fn(),
  };
});

describe('SignalsScreen', () => {
  const mockRefetchSignals = vi.fn();

  const mockSignalsData = [
    {
      id: 'sig-1',
      signal_type: 'BIST_MOMENTUM',
      asset_code: 'THYAO',
      action: 'BUY',
      confidence: 85,
      message: 'RSI aşırı satım bölgesinden dönüş teyit edildi (~₺310.50).',
      created_at: '2026-09-08T10:00:00Z',
      is_active: true,
      strategy_profile_id: 'strat_bist_mom_v2',
    },
    {
      id: 'sig-2',
      signal_type: 'TEFAS_ROTATION',
      asset_code: 'TI2',
      action: 'SELL',
      confidence: 72,
      message: 'Hedef getiri eşiğine ulaşıldı, kâr realizasyonu öneriliyor.',
      created_at: '2026-09-08T11:00:00Z',
      is_active: true,
      strategy_profile_id: null,
    },
  ];

  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders Loading state when signals query is in progress', () => {
    (shared.useSignals as any).mockReturnValue({
      data: null,
      isLoading: true,
      isError: false,
      refetch: mockRefetchSignals,
    });

    let tree: any;
    act(() => {
      tree = ReactTestRenderer.create(React.createElement(SignalsScreen));
    });

    expect(tree.root.findByProps({ testID: 'signals-loading' })).toBeTruthy();
    expect(JSON.stringify(tree.toJSON())).toContain('Sinyaller Taranıyor');
  });

  it('renders Error state with retry option on failure', () => {
    (shared.useSignals as any).mockReturnValue({
      data: null,
      isLoading: false,
      isError: true,
      error: new Error('Sinyal servisi zaman aşımına uğradı'),
      refetch: mockRefetchSignals,
    });

    let tree: any;
    act(() => {
      tree = ReactTestRenderer.create(React.createElement(SignalsScreen));
    });

    expect(tree.root.findByProps({ testID: 'signals-error' })).toBeTruthy();
    const retryBtn = tree.root.findByProps({ accessibilityLabel: 'Yeniden Dene' });
    act(() => {
      retryBtn.props.onPress();
    });
    expect(mockRefetchSignals).toHaveBeenCalledTimes(1);
  });

  it('renders active signals with taxonomy badges and opens quick trade on card press', () => {
    (shared.useSignals as any).mockReturnValue({
      data: mockSignalsData,
      isLoading: false,
      isError: false,
      refetch: mockRefetchSignals,
    });

    let tree: any;
    act(() => {
      tree = ReactTestRenderer.create(React.createElement(SignalsScreen));
    });

    expect(tree.root.findByProps({ testID: 'signals-screen' })).toBeTruthy();

    // Verify signal cards exist
    const thyaoCard = tree.root.findByProps({ testID: 'signal-card-THYAO' });
    const ti2Card = tree.root.findByProps({ testID: 'signal-card-TI2' });
    expect(thyaoCard).toBeTruthy();
    expect(ti2Card).toBeTruthy();

    // Verify taxonomy badge and action text
    const thyaoTexts = thyaoCard.findAllByType('Text' as any).map((t: any) =>
      Array.isArray(t.props.children) ? t.props.children.join('') : String(t.props.children)
    );
    expect(thyaoTexts).toContain('THYAO');
    expect(thyaoTexts).toContain('BIST');
    expect(thyaoTexts).toContain('BUY');
    expect(thyaoTexts).toContain('%85');

    const ti2Texts = ti2Card.findAllByType('Text' as any).map((t: any) =>
      Array.isArray(t.props.children) ? t.props.children.join('') : String(t.props.children)
    );
    expect(ti2Texts).toContain('TI2');
    expect(ti2Texts).toContain('TEFAS');
    expect(ti2Texts).toContain('SELL');

    // Tapping a signal card opens quick trade modal
    act(() => {
      thyaoCard.props.onPress();
    });
    expect(tree.root.findByProps({ testID: 'quick-trade-modal' })).toBeTruthy();
  });

  it('renders Empty state when there are no active signals', () => {
    (shared.useSignals as any).mockReturnValue({
      data: [],
      isLoading: false,
      isError: false,
      refetch: mockRefetchSignals,
    });

    let tree: any;
    act(() => {
      tree = ReactTestRenderer.create(React.createElement(SignalsScreen));
    });

    expect(tree.root.findByProps({ testID: 'signals-empty' })).toBeTruthy();
    expect(JSON.stringify(tree.toJSON())).toContain('Aktif Sinyal Bulunmuyor');
  });
});
