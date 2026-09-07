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
  const {
    data: timeline,
    isLoading,
    isError,
  } = useQuery<ValorTimelineItem[]>({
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
        <div className="mb-3 flex items-center gap-2">
          <Clock className="text-primary h-4 w-4" />
          <h3 className="font-heading text-text-main text-sm font-bold">
            Takas & Valör Zaman Çizelgesi
          </h3>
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
      <div className="mb-3 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Clock className="text-primary h-4 w-4" />
          <h3 className="font-heading text-text-main text-sm font-bold">
            Takas & Valör Zaman Çizelgesi (T+N)
          </h3>
        </div>
        <span className="text-2xs text-text-muted font-mono">BIST (T+2) / TEFAS (T+1..3)</span>
      </div>

      <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 md:grid-cols-4">
        {timeline.map((item, idx) => {
          const isT0 = item.lag === 'T+0';
          const hasReceivables = item.unsettled_receivables > 0;

          return (
            <div
              key={idx}
              className={`flex flex-col justify-between rounded-lg border p-2.5 transition-all ${
                isT0
                  ? 'border-primary/30 bg-primary/5'
                  : hasReceivables
                    ? 'border-warning/30 bg-warning/5'
                    : 'border-border-subtle bg-surface-subtle'
              }`}
            >
              <div className="mb-1.5 flex items-center justify-between">
                <span className="text-text-main flex items-center gap-1 font-mono text-xs font-bold">
                  {isT0 ? (
                    <CheckCircle2 className="text-success h-3 w-3" />
                  ) : (
                    <ArrowRight className="text-text-muted h-3 w-3" />
                  )}
                  {item.lag}
                </span>
                <span className="text-2xs text-text-muted">
                  {new Date(item.date).toLocaleDateString('tr-TR', {
                    day: 'numeric',
                    month: 'short',
                  })}
                </span>
              </div>

              <div>
                {isT0 ? (
                  <div>
                    <div className="text-2xs text-text-muted">Kullanılabilir Nakit</div>
                    <div className="text-success font-mono text-xs font-bold">
                      {item.settled_amount.toLocaleString('tr-TR', {
                        style: 'currency',
                        currency: 'TRY',
                      })}
                    </div>
                  </div>
                ) : (
                  <div>
                    <div className="text-2xs text-text-muted">Beklenen Takas</div>
                    <div className="text-warning font-mono text-xs font-bold">
                      {item.unsettled_receivables.toLocaleString('tr-TR', {
                        style: 'currency',
                        currency: 'TRY',
                      })}
                    </div>
                    {item.tickers.length > 0 && (
                      <div
                        className="text-3xs text-text-secondary mt-0.5 truncate"
                        title={item.tickers.join(', ')}
                      >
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
