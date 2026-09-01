import React from 'react';

export interface HeatmapProps {
  data?: Record<string | number, Record<string | number, number | null>> | null;
}

export function Heatmap({ data }: HeatmapProps) {
  if (!data || Object.keys(data).length === 0) {
    return (
      <div className="p-4 text-center text-sm text-gray-400">Aylık getiri verisi bulunamadı.</div>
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
        backgroundColor: 'rgba(255,255,255,0.02)',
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
      <table role="table" className="w-full border-collapse text-center text-xs">
        <caption className="sr-only">Monthly returns heatmap by year</caption>
        <thead>
          <tr>
            <th
              scope="col"
              className="w-16 border-b border-white/5 bg-black/20 p-2 text-left text-[var(--color-text-secondary)]"
            >
              Yıl
            </th>
            {months.map((m) => (
              <th
                scope="col"
                key={m}
                className="w-16 border-b border-white/5 bg-black/20 p-2 text-[var(--color-text-secondary)]"
              >
                {m}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {years.map((yr) => (
            <tr key={yr} className="hover:bg-white/5">
              <th scope="row" className="p-2 text-left font-bold text-white">
                {yr}
              </th>
              {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13].map((mo) => {
                const val = data[yr]?.[mo];
                const style = getColorStyle(val, mo === 13);
                return (
                  <td key={mo} className="border border-black/20 p-2" style={style}>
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
