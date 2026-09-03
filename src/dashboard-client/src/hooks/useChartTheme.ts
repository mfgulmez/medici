import { useState, useEffect } from 'react';
import { getChartTheme, type ChartThemeColors } from '../lib/chartTheme';

export function useChartTheme(): ChartThemeColors {
  const [theme, setTheme] = useState<ChartThemeColors>(getChartTheme);

  useEffect(() => {
    const handleUpdate = () => {
      const nextTheme = getChartTheme();
      setTheme((prev) => {
        const keys = Object.keys(nextTheme) as (keyof ChartThemeColors)[];
        const hasChanged = keys.some((k) => prev[k] !== nextTheme[k]);
        return hasChanged ? nextTheme : prev;
      });
    };

    handleUpdate();

    const observer = new MutationObserver(handleUpdate);
    observer.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ['class', 'style', 'data-theme'],
    });

    return () => observer.disconnect();
  }, []);

  return theme;
}
