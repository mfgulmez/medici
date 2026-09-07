import { describe, it, expect } from 'vitest';
import {
  formatAssetPrice,
  formatDateSafe,
  formatCurrencyTRY,
  formatNumericSafe,
} from '../formatters';

describe('formatAssetPrice', () => {
  it('formats BIST equity prices with 2 decimals by default', () => {
    expect(formatAssetPrice(342, { assetType: 'BIST' })).toBe('₺342,00');
    expect(formatAssetPrice('280.5', { assetType: 'BIST' })).toBe('₺280,50');
  });

  it('formats TEFAS mutual fund prices with 4 decimals', () => {
    expect(formatAssetPrice(4.2845, { assetType: 'TEFAS' })).toBe('₺4,2845');
    expect(formatAssetPrice('3.45', { assetType: 'TEFAS' })).toBe('₺3,4500');
  });

  it('formats currencies and gold with 2 decimals', () => {
    expect(formatAssetPrice(34.152, { assetType: 'CURRENCY' })).toBe('₺34,15');
    expect(formatAssetPrice(2750.5, { assetType: 'GOLD' })).toBe('₺2.750,50');
  });

  it('handles null, undefined and invalid numbers gracefully', () => {
    expect(formatAssetPrice(null)).toBe('₺0,00');
    expect(formatAssetPrice(undefined)).toBe('₺0,00');
    expect(formatAssetPrice('NaN')).toBe('₺0,00');
  });

  it('respects includeSymbol flag', () => {
    expect(formatAssetPrice(100, { assetType: 'BIST', includeSymbol: false })).toBe('100,00');
    expect(formatAssetPrice(5.1234, { assetType: 'TEFAS', includeSymbol: false })).toBe('5,1234');
  });
});

describe('formatDateSafe', () => {
  it('formats valid ISO date strings', () => {
    const formatted = formatDateSafe('2026-09-04T15:30:00Z');
    expect(formatted).toContain('2026');
  });

  it('formats valid Date objects', () => {
    const formatted = formatDateSafe(new Date('2026-08-31T09:30:00Z'));
    expect(formatted).toContain('2026');
  });

  it('returns fallback for null, undefined, or invalid dates', () => {
    expect(formatDateSafe(null)).toBe('---');
    expect(formatDateSafe(undefined)).toBe('---');
    expect(formatDateSafe('invalid-date-string')).toBe('---');
    expect(formatDateSafe('invalid-date-string', {}, 'Belirtilmedi')).toBe('Belirtilmedi');
  });
});

describe('formatCurrencyTRY & formatNumericSafe', () => {
  it('formats currency numbers with TRY styling and symbol', () => {
    const formatted = formatCurrencyTRY(1250000.5);
    expect(formatted).toContain('1.250.000,50');
    expect(formatCurrencyTRY(null)).toContain('0,00');
  });

  it('formats numeric counts with safe grouping', () => {
    expect(formatNumericSafe(1500)).toBe('1.500');
    expect(formatNumericSafe(null)).toBe('0');
  });
});
