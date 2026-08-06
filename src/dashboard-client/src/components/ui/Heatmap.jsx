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
      if (val >= 0) return { backgroundColor: 'rgba(16, 185, 129, 0.25)', color: '#10b981', fontWeight: 'bold' };
      return { backgroundColor: 'rgba(239, 68, 68, 0.25)', color: '#ef4444', fontWeight: 'bold' };
    }
    
    const intensity = Math.min(1.0, Math.abs(val) / 15.0);
    if (val >= 0) {
      return { backgroundColor: `rgba(16, 185, 129, ${0.1 + 0.5 * intensity})`, color: '#a7f3d0' };
    } else {
      return { backgroundColor: `rgba(239, 68, 68, ${0.1 + 0.5 * intensity})`, color: '#fecaca' };
    }
  };

  return (
    <div className="overflow-x-auto w-full">
      <table className="w-full text-xs text-center border-collapse">
        <thead>
          <tr>
            <th className="p-2 border-b border-white/5 text-[var(--color-text-secondary)] bg-black/20 text-left w-16">Yıl</th>
            {months.map(m => (
              <th key={m} className="p-2 border-b border-white/5 text-[var(--color-text-secondary)] bg-black/20 w-16">{m}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {years.map(yr => (
            <tr key={yr} className="hover:bg-white/5">
              <td className="p-2 font-bold text-white text-left">{yr}</td>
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
