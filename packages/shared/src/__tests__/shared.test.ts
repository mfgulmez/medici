import { describe, it, expect, beforeEach } from 'vitest';
import {
  formatAssetPrice,
  formatDateSafe,
  formatCurrencyTRY,
  cn,
  useAuthStore,
  useModalStore,
  UserSchema,
  TradeRequestSchema,
} from '../index';

describe('@medici/shared core utilities', () => {
  beforeEach(() => {
    if (typeof localStorage !== 'undefined') {
      localStorage.clear();
    }
    useAuthStore.getState().logout();
    useModalStore.getState().closeModal();
  });

  it('formats asset prices according to asset taxonomy precision', () => {
    // BIST equity -> 2 decimals
    expect(formatAssetPrice(312.755, { assetType: 'BIST' })).toContain('312,76');
    // TEFAS fund -> 4 decimals
    expect(formatAssetPrice(1.8456, { assetType: 'TEFAS' })).toContain('1,8456');
  });

  it('formats dates safely with fallback', () => {
    expect(formatDateSafe(null)).toBe('---');
    expect(formatDateSafe('not-a-date')).toBe('---');
    const valid = formatDateSafe('2026-09-01T10:00:00Z');
    expect(valid).not.toBe('---');
  });

  it('formats TRY currency with Turkish locale styling', () => {
    const formatted = formatCurrencyTRY(1250000.5);
    expect(formatted).toContain('1.250.000,50');
  });

  it('manages auth store state and preserves token in memory', () => {
    const user = {
      id: 'usr_1',
      email: 'investor@medici.local',
      tier: 'Pro' as const,
      is_active: true,
    };

    useAuthStore.getState().setAuth({ user, token: 'secret_jwt' });
    expect(useAuthStore.getState().isAuthenticated).toBe(true);
    expect(useAuthStore.getState().user?.email).toBe('investor@medici.local');
    expect(useAuthStore.getState().token).toBe('secret_jwt');
  });

  it('manages modal store open and close lifecycle', () => {
    useModalStore.getState().openModal('TRADE', { symbol: 'THYAO' });
    expect(useModalStore.getState().activeModal).toBe('TRADE');
    expect(useModalStore.getState().modalData?.symbol).toBe('THYAO');

    useModalStore.getState().closeModal();
    expect(useModalStore.getState().activeModal).toBeNull();
  });

  it('merges tailwind classnames with twMerge and clsx', () => {
    expect(cn('px-2 py-1', 'px-4')).toBe('py-1 px-4');
  });

  it('validates domain schemas correctly', () => {
    const validUser = UserSchema.parse({
      id: 'u1',
      email: 'test@medici.local',
      tier: 'Enterprise',
      is_active: true,
    });
    expect(validUser.tier).toBe('Enterprise');

    const validTrade = TradeRequestSchema.parse({
      asset_code: 'GARAN',
      asset_type: 'BIST',
      action: 'BUY',
      quantity: '100',
      price: '115.5',
    });
    expect(validTrade.action).toBe('BUY');
  });
});
