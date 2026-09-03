import { getThemeColor } from './utils';

export interface ChartThemeColors {
  textColor: string;
  gridColor: string;
  gridColorSubtle: string;
  primary: string;
  primaryFill: string;
  success: string;
  successFill: string;
  danger: string;
  dangerFill: string;
  purple: string;
  purpleFill: string;
}

export function getChartTheme(): ChartThemeColors {
  return {
    textColor: getThemeColor('--color-chart-text', '#cbd5e1'),
    gridColor: getThemeColor('--color-chart-grid', 'rgba(255, 255, 255, 0.05)'),
    gridColorSubtle: getThemeColor('--color-chart-grid-subtle', 'rgba(255, 255, 255, 0.03)'),
    primary: getThemeColor('--color-primary', '#2563eb'),
    primaryFill: getThemeColor('--color-chart-primary-fill', 'rgba(37, 99, 235, 0.2)'),
    success: getThemeColor('--color-success', '#10b981'),
    successFill: getThemeColor('--color-chart-success-fill', 'rgba(16, 185, 129, 0.2)'),
    danger: getThemeColor('--color-danger', '#ef4444'),
    dangerFill: getThemeColor('--color-chart-danger-fill', 'rgba(239, 68, 68, 0.2)'),
    purple: getThemeColor('--color-accent-purple', '#9333ea'),
    purpleFill: getThemeColor('--color-chart-purple-fill', 'rgba(147, 51, 234, 0.2)'),
  };
}
