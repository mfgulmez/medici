import React from 'react';
import { describe, it, expect, vi } from 'vitest';
import ReactTestRenderer, { act } from 'react-test-renderer';
import { QuickTradeModal } from '../src/components/modals/QuickTradeModal';

describe('QuickTradeModal', () => {
  it('renders modal when visible with asset code, quantity, and price inputs', () => {
    let tree: any;
    act(() => {
      tree = ReactTestRenderer.create(
        React.createElement(QuickTradeModal, {
          visible: true,
          onClose: vi.fn(),
          initialAsset: 'THYAO',
          initialAction: 'BUY',
        })
      );
    });

    const modal = tree.root.findByProps({ testID: 'quick-trade-modal' });
    expect(modal).toBeTruthy();

    const json = JSON.stringify(tree.toJSON());
    expect(json).toContain('Hızlı Emir Girişi');
    expect(json).toContain('THYAO');
    expect(json).toContain('Alış (BUY)');
    expect(json).toContain('Satış (SELL)');
    expect(json).toContain('Tahmini Tutar');

    // SlideToConfirm safety component is present inside modal
    expect(tree.root.findByProps({ testID: 'modal-slide-to-confirm' })).toBeTruthy();
  });

  it('does not render modal contents when visible is false', () => {
    let tree: any;
    act(() => {
      tree = ReactTestRenderer.create(
        React.createElement(QuickTradeModal, {
          visible: false,
          onClose: vi.fn(),
        })
      );
    });

    expect(tree.toJSON()).toBeNull();
  });

  it('toggles between BUY and SELL order actions', () => {
    let tree: any;
    act(() => {
      tree = ReactTestRenderer.create(
        React.createElement(QuickTradeModal, {
          visible: true,
          onClose: vi.fn(),
          initialAsset: 'GARAN',
          initialAction: 'BUY',
        })
      );
    });

    const sellBtn = tree.root.findByProps({ accessibilityLabel: 'Satış Emri Seç' });
    expect(sellBtn).toBeTruthy();

    act(() => {
      sellBtn.props.onPress();
    });

    // After selecting SELL, SlideToConfirm label updates to SELL confirmation
    const json = JSON.stringify(tree.toJSON());
    expect(json).toContain('Satış Emrini İletmek İçin Kaydırın');
  });
});
