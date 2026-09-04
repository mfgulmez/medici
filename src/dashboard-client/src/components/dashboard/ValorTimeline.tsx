import React from 'react';
import { useQuery } from '@tanstack/react-query';
import axios from 'axios';
import { Card } from '../ui/Card';
import { Skeleton } from '../ui/Skeleton';
import { Clock, CheckCircle2, ArrowRight } from 'lucide-react';

export interface ValorTimelineItem {
  date: string;
  lag: string;
  settled_amount: number;
  unsettled_receivables: number;
  tickers: string[];
}

export function ValorTimeline() {
  const { data: timeline, isLoading, isError } = useQuery<ValorTimelineItem[]>({
    queryKey: ['valor-timeline'],
    queryFn: async () => {
      const res = await axios.get('/api/portfolio/valor-timeline');
      return res.data;
    },
    staleTime: 30000,
  });

  if (isLoading) {
    return (
      <Card className="p-4">
        <div className="flex items-center gap-2 mb-3">
          <Clock className="h-4 w-4 text-primary" />
          <h3 className="font-heading text-sm font-bold text-text-main">Takas & Valör Zaman Çizelgesi</h3>
        </div>
        <Skeleton className="h-20 w-full" />
      </Card>
    );
  }

  if (isError || !timeline || timeline.length === 0) {
    return null;
  }

  return (
    <Card className="p-4">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <Clock className="h-4 w-4 text-primary" />
          <h3 className="font-heading text-sm font-bold text-text-main">Takas & Valör Zaman Çizelgesi (T+N)</h3>
        </div>
        <span className="text-2xs text-text-muted font-mono">BIST (T+2) / TEFAS (T+1..3)</span>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-2.5">
        {timeline.map((item, idx) => {
          const isT0 = item.lag === 'T+0';
          const hasReceivables = item.unsettled_receivables > 0;

          return (
            <div
              key={idx}
              className={`rounded-lg border p-2.5 flex flex-col justify-between transition-all ${
                isT0
                  ? 'border-primary/30 bg-primary/5'
                  : hasReceivables
                  ? 'border-warning/30 bg-warning/5'
                  : 'border-border-subtle bg-surface-subtle'
              }`}
            >
              <div className="flex items-center justify-between mb-1.5">
                <span className="font-mono font-bold text-xs text-text-main flex items-center gap-1">
                  {isT0 ? <CheckCircle2 className="h-3 w-3 text-success" /> : <ArrowRight className="h-3 w-3 text-text-muted" />}
                  {item.lag}
                </span>
                <span className="text-2xs text-text-muted">
                  {new Date(item.date).toLocaleDateString('tr-TR', { day: 'numeric', month: 'short' })}
                </span>
              </div>

              <div>
                {isT0 ? (
                  <div>
                    <div className="text-2xs text-text-muted">Kullanılabilir Nakit</div>
                    <div className="font-mono text-xs font-bold text-success">
                      {item.settled_amount.toLocaleString('tr-TR', { style: 'currency', currency: 'TRY' })}
                    </div>
                  </div>
                ) : (
                  <div>
                    <div className="text-2xs text-text-muted">Beklenen Takas</div>
                    <div className="font-mono text-xs font-bold text-warning">
                      {item.unsettled_receivables.toLocaleString('tr-TR', { style: 'currency', currency: 'TRY' })}
                    </div>
                    {item.tickers.length > 0 && (
                      <div className="text-3xs text-text-secondary truncate mt-0.5" title={item.tickers.join(', ')}>
                        {item.tickers.join(', ')}
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </Card>
  );
}
