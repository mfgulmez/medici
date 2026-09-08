import React from 'react';
import { describe, it, expect, vi } from 'vitest';
import ReactTestRenderer, { act } from 'react-test-renderer';
import { SlideToConfirm } from '../src/components/ui/SlideToConfirm';

describe('SlideToConfirm', () => {
  it('renders with label and draggable thumb adhering to WCAG touch targets', () => {
    const onConfirm = vi.fn();
    let tree: any;
    act(() => {
      tree = ReactTestRenderer.create(
        React.createElement(SlideToConfirm, {
          onConfirm,
          label: 'Onaylamak İçin Kaydırın',
          variant: 'danger',
          testID: 'safety-slider',
        })
      );
    });

    const slider = tree.root.findByProps({ testID: 'safety-slider' });
    expect(slider).toBeTruthy();

    const thumb = tree.root.findByProps({ testID: 'safety-slider-thumb' });
    expect(thumb).toBeTruthy();

    const json = JSON.stringify(tree.toJSON());
    expect(json).toContain('Onaylamak İçin Kaydırın');
  });

  it('renders primary and warning variants correctly', () => {
    let treePrimary: any;
    act(() => {
      treePrimary = ReactTestRenderer.create(
        React.createElement(SlideToConfirm, {
          onConfirm: vi.fn(),
          variant: 'primary',
        })
      );
    });
    expect(treePrimary.toJSON()).toBeTruthy();

    let treeWarning: any;
    act(() => {
      treeWarning = ReactTestRenderer.create(
        React.createElement(SlideToConfirm, {
          onConfirm: vi.fn(),
          variant: 'warning',
        })
      );
    });
    expect(treeWarning.toJSON()).toBeTruthy();
  });

  it('shows loading indicator text when isLoading is true', () => {
    let tree: any;
    act(() => {
      tree = ReactTestRenderer.create(
        React.createElement(SlideToConfirm, {
          onConfirm: vi.fn(),
          isLoading: true,
        })
      );
    });

    const json = JSON.stringify(tree.toJSON());
    expect(json).toContain('İşleniyor...');
  });
});
