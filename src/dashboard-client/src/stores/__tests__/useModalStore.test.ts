import { describe, it, expect, beforeEach } from 'vitest';
import { useModalStore } from '../useModalStore';

describe('useModalStore', () => {
  beforeEach(() => {
    useModalStore.getState().closeModal();
  });

  it('initializes with no active modal', () => {
    const state = useModalStore.getState();
    expect(state.activeModal).toBeNull();
    expect(state.modalData).toBeNull();
  });

  it('opens modal with data and closes modal', () => {
    useModalStore.getState().openModal('TRADE', { symbol: 'THYAO', qty: 100 });
    let state = useModalStore.getState();
    expect(state.activeModal).toBe('TRADE');
    expect(state.modalData).toEqual({ symbol: 'THYAO', qty: 100 });

    useModalStore.getState().closeModal();
    state = useModalStore.getState();
    expect(state.activeModal).toBeNull();
    expect(state.modalData).toBeNull();
  });
});
