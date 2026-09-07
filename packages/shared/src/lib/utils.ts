import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function getThemeColor(varName: string, fallback: string = ''): string {
  if (typeof window === 'undefined' || typeof document === 'undefined') return fallback;
  const val = getComputedStyle(document.documentElement).getPropertyValue(varName).trim();
  return val || fallback;
}

/**
 * Formats a date string for financial graph X-axis labels based on selected timeframe.
 * For long timeframes (1Y, ALL, 3M), includes the year for clarity and industry compliance.
 */
export function formatChartLabel(dateStr?: string, timeframeId?: string): string {
  if (!dateStr) return '';
  const dt = new Date(dateStr);
  if (isNaN(dt.getTime())) return dateStr;

  if (timeframeId === '1Y' || timeframeId === 'ALL') {
    return dt.toLocaleDateString('tr-TR', { month: 'short', year: '2-digit' }); // e.g. "Tem 24" or "Ağu 26"
  }
  if (timeframeId === '3M') {
    return dt.toLocaleDateString('tr-TR', { day: 'numeric', month: 'short', year: '2-digit' }); // e.g. "11 Tem 24"
  }
  return dt.toLocaleDateString('tr-TR', { day: 'numeric', month: 'short' }); // e.g. "11 Tem"
}

/**
 * Formats a date string for financial graph hover tooltips. Always includes full year.
 */
export function formatChartTooltipTitle(dateStr?: string): string {
  if (!dateStr) return '';
  const dt = new Date(dateStr);
  if (isNaN(dt.getTime())) return dateStr;
  return dt.toLocaleDateString('tr-TR', { day: 'numeric', month: 'long', year: 'numeric' }); // e.g. "11 Temmuz 2026"
}
