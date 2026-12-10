import { useEffect, useRef } from 'react';
import Plotly from 'plotly.js-dist-min';
import { useTheme } from '../context/ThemeContext';

interface PlotlyChartProps {
  data: Record<string, unknown>[];
  layout?: Record<string, unknown>;
  className?: string;
}

export function PlotlyChart({ data, layout = {}, className = 'h-72 w-full' }: PlotlyChartProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const { theme } = useTheme();

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    const isDark = theme === 'dark';
    const mergedLayout: Record<string, unknown> = {
      autosize: true,
      margin: { t: 24, r: 20, b: 40, l: 50 },
      paper_bgcolor: 'transparent',
      plot_bgcolor: 'transparent',
      font: {
        color: isDark ? '#cbd5e1' : '#334155',
        family: 'Inter, sans-serif',
        size: 12,
      },
      xaxis: {
        gridcolor: isDark ? '#1e293b' : '#f1f5f9',
        ...(typeof layout.xaxis === 'object' && layout.xaxis ? layout.xaxis : {}),
      },
      yaxis: {
        gridcolor: isDark ? '#1e293b' : '#f1f5f9',
        ...(typeof layout.yaxis === 'object' && layout.yaxis ? layout.yaxis : {}),
      },
      ...layout,
    };

    Plotly.newPlot(el, data, mergedLayout, {
      responsive: true,
      displayModeBar: false,
    });

    const handleResize = () => {
      if (containerRef.current) {
        Plotly.Plots.resize(containerRef.current);
      }
    };
    window.addEventListener('resize', handleResize);

    return () => {
      window.removeEventListener('resize', handleResize);
      if (el) {
        Plotly.purge(el);
      }
    };
  }, [data, layout, theme]);

  return <div ref={containerRef} className={className} />;
}
