import React from 'react';

export function Heatmap({ data }) {
  if (!data || Object.keys(data).length === 0) {
    return <div className="text-gray-400 text-sm p-4 text-center">Aylık getiri verisi bulunamadı.</div>;
  }

  const years = Object.keys(data).map(Number).sort((a, b) => b - a);
  const months = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara", "YTD"];

  const getColorStyle = (val, isYtd) => {
    if (val === null || val === undefined) return { backgroundColor: '#1e293b', color: '#64748b' };
    if (isYtd) {
      if (val >= 0) return { backgroundColor: 'rgba(45, 212, 191, 0.25)', color: '#14b8a6', fontWeight: 'bold' };
      return { backgroundColor: 'rgba(251, 146, 60, 0.25)', color: '#f97316', fontWeight: 'bold' };
    }
    
    const intensity = Math.min(1.0, Math.abs(val) / 15.0);
    if (val >= 0) {
      return { backgroundColor: `rgba(45, 212, 191, ${0.1 + 0.5 * intensity})`, color: '#99f6e4' };
    } else {
      return { backgroundColor: `rgba(251, 146, 60, ${0.1 + 0.5 * intensity})`, color: '#fed7aa' };
    }
  };

  return (
    <div className="overflow-x-auto w-full">
      <table role="table" className="w-full text-xs text-center border-collapse">
        <caption className="sr-only">Monthly returns heatmap by year</caption>
        <thead>
          <tr>
            <th scope="col" className="p-2 border-b border-white/5 text-[var(--color-text-secondary)] bg-black/20 text-left w-16">Yıl</th>
            {months.map(m => (
              <th scope="col" key={m} className="p-2 border-b border-white/5 text-[var(--color-text-secondary)] bg-black/20 w-16">{m}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {years.map(yr => (
            <tr key={yr} className="hover:bg-white/5">
              <th scope="row" className="p-2 font-bold text-white text-left">{yr}</th>
              {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13].map(mo => {
                const val = data[yr]?.[mo];
                const style = getColorStyle(val, mo === 13);
                return (
                  <td key={mo} className="p-2 border border-black/20" style={style}>
                    {val !== null && val !== undefined ? `${val > 0 ? '+' : ''}${val.toFixed(1)}%` : '-'}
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
