/**
 * Asset-Taxonomy Driven Precision Formatter and Resilient Date Formatter
 * Compliant with ADR 0026 and ADR 0028.
 */

export interface FormatPriceOptions {
  assetType?: 'BIST' | 'TEFAS' | 'CURRENCY' | 'GOLD' | 'IPO' | string;
  currency?: string;
  includeSymbol?: boolean;
}

/**
 * Enforces exchange-standard decimal precision based on AssetTaxonomy:
 * - BIST Equities, Currencies, Gold, IPOs: 2 decimal places (342,00 ₺)
 * - TEFAS Mutual Funds: 4 decimal places (4,2845 ₺)
 */
export function formatAssetPrice(
  value: number | string | null | undefined,
  options: FormatPriceOptions = {}
): string {
  const { assetType = 'BIST', currency = 'TRY', includeSymbol = true } = options;

  let num = typeof value === 'number' ? value : parseFloat(String(value ?? 0));
  if (isNaN(num)) {
    num = 0;
  }

  const isFund = assetType?.toUpperCase() === 'TEFAS';
  const decimals = isFund ? 4 : 2;

  if (includeSymbol && currency === 'TRY') {
    const formattedNum = num.toLocaleString('tr-TR', {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    });
    return `₺${formattedNum}`;
  }

  if (includeSymbol) {
    return num.toLocaleString('tr-TR', {
      style: 'currency',
      currency,
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    });
  }

  return num.toLocaleString('tr-TR', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
}

/**
 * Resilient date parser resolving timestamp | date | created_at | trade_date
 * Returns fallback string if rawDate is null, undefined, or invalid.
 */
export function formatDateSafe(
  rawDate: string | number | Date | null | undefined,
  formatOptions: Intl.DateTimeFormatOptions = {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  },
  fallback = '---'
): string {
  if (!rawDate) return fallback;

  try {
    const dateObj = rawDate instanceof Date ? rawDate : new Date(rawDate);
    if (isNaN(dateObj.getTime())) {
      return fallback;
    }
    return dateObj.toLocaleDateString('tr-TR', formatOptions);
  } catch {
    return fallback;
  }
}

/**
 * Standard TRY currency formatter with 2 decimal precision (e.g. 1.250,50 ₺)
 */
export function formatCurrencyTRY(value: number | string | null | undefined): string {
  let num = typeof value === 'number' ? value : parseFloat(String(value ?? 0));
  if (isNaN(num)) {
    num = 0;
  }
  return num.toLocaleString('tr-TR', {
    style: 'currency',
    currency: 'TRY',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}

/**
 * Format numeric quantity with tr-TR locale grouping (e.g. 1.500)
 */
export function formatNumericSafe(
  value: number | string | null | undefined,
  decimals: number = 2
): string {
  let num = typeof value === 'number' ? value : parseFloat(String(value ?? 0));
  if (isNaN(num)) {
    return '0';
  }
  return num.toLocaleString('tr-TR', {
    maximumFractionDigits: decimals,
  });
}
