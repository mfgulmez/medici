import React from 'react';
import { Skeleton } from './Skeleton';
import { StateView } from './StateView';

export interface HeatmapProps {
  data?: Record<string | number, Record<string | number, number | null>> | null;
  isLoading?: boolean;
}

export function Heatmap({ data, isLoading = false }: HeatmapProps) {
  if (isLoading) {
    return (
      <div className="space-y-2 p-3">
        <Skeleton variant="line" className="h-6 w-full" />
        <Skeleton variant="line" className="h-8 w-full" />
        <Skeleton variant="line" className="h-8 w-full" />
      </div>
    );
  }

  if (!data || Object.keys(data).length === 0) {
    return (
      <StateView
        isEmpty
        emptyTitle="Aylık Getiri Verisi Yok"
        emptyMessage="Görüntülenecek aylık performans matrisi bulunamadı."
      >
        <div />
      </StateView>
    );
  }

  const years = Object.keys(data)
    .map(Number)
    .sort((a, b) => b - a);
  const months = [
    'Oca',
    'Şub',
    'Mar',
    'Nis',
    'May',
    'Haz',
    'Tem',
    'Ağu',
    'Eyl',
    'Eki',
    'Kas',
    'Ara',
    'YTD',
  ];

  const getColorStyle = (val: number | null | undefined, isYtd: boolean): React.CSSProperties => {
    if (val === null || val === undefined) {
      return {
        backgroundColor: 'var(--color-surface-subtle)',
        color: 'var(--color-text-muted)',
      };
    }
    if (isYtd) {
      if (val >= 0) {
        return {
          backgroundColor: 'color-mix(in srgb, var(--color-success) 20%, transparent)',
          color: 'var(--color-success)',
          fontWeight: 'bold',
        };
      }
      return {
        backgroundColor: 'color-mix(in srgb, var(--color-danger) 20%, transparent)',
        color: 'var(--color-danger)',
        fontWeight: 'bold',
      };
    }

    const intensity = Math.min(1.0, Math.abs(val) / 15.0);
    const alphaPercent = Math.round((0.1 + 0.5 * intensity) * 100);
    if (val >= 0) {
      return {
        backgroundColor: `color-mix(in srgb, var(--color-success) ${alphaPercent}%, transparent)`,
        color: 'var(--color-text-main)',
      };
    } else {
      return {
        backgroundColor: `color-mix(in srgb, var(--color-danger) ${alphaPercent}%, transparent)`,
        color: 'var(--color-text-main)',
      };
    }
  };

  return (
    <div className="w-full overflow-x-auto">
      <table role="table" className="w-full border-collapse text-center font-mono text-xs">
        <caption className="sr-only">Monthly returns heatmap by year</caption>
        <thead>
          <tr>
            <th
              scope="col"
              className="border-border-card bg-surface-subtle text-2xs text-text-secondary w-16 border-b p-2 text-left font-sans font-bold uppercase"
            >
              Yıl
            </th>
            {months.map((m) => (
              <th
                scope="col"
                key={m}
                className="border-border-card bg-surface-subtle text-2xs text-text-secondary w-16 border-b p-2 font-sans font-bold uppercase"
              >
                {m}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {years.map((yr) => (
            <tr key={yr} className="hover:bg-surface-subtle-hover transition-colors">
              <th scope="row" className="text-text-main p-2 text-left font-bold">
                {yr}
              </th>
              {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13].map((mo) => {
                const val = data[yr]?.[mo];
                const style = getColorStyle(val, mo === 13);
                return (
                  <td key={mo} className="border-border-subtle border p-2" style={style}>
                    {val !== null && val !== undefined
                      ? `${val > 0 ? '+' : ''}${val.toFixed(1)}%`
                      : '-'}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
