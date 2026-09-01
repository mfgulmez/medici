import { describe, it, expect } from 'vitest';
import { cn, getThemeColor, formatChartLabel, formatChartTooltipTitle } from '../utils';

describe('lib/utils functions', () => {
  it('cn should merge class names correctly with tailwind-merge', () => {
    expect(cn('px-2 py-1', 'bg-red-500', 'px-4')).toBe('py-1 bg-red-500 px-4');
    const isHidden = false;
    expect(cn('font-bold', undefined, null, isHidden && 'hidden', 'text-white')).toBe(
      'font-bold text-white'
    );
  });

  it('getThemeColor returns fallback when css property is not set', () => {
    const color = getThemeColor('--color-nonexistent', '#3B82F6');
    expect(color).toBe('#3B82F6');
  });

  it('formatChartLabel formats dates based on timeframe id', () => {
    const dateStr = '2026-08-15';
    expect(formatChartLabel(dateStr, '1M')).toBeDefined();
    expect(formatChartLabel(dateStr, '1Y')).toContain('26');
    expect(formatChartLabel(dateStr, '3M')).toBeDefined();
    expect(formatChartLabel(undefined)).toBe('');
    expect(formatChartLabel('invalid-date')).toBe('invalid-date');
  });

  it('formatChartTooltipTitle formats full date for tooltip', () => {
    const dateStr = '2026-08-15';
    const formatted = formatChartTooltipTitle(dateStr);
    expect(formatted).toContain('2026');
    expect(formatChartTooltipTitle(undefined)).toBe('');
    expect(formatChartTooltipTitle('not-a-date')).toBe('not-a-date');
  });
});
