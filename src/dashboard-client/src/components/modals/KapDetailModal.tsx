import React, { useState } from 'react';
import DOMPurify from 'dompurify';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
import { useKapRaw } from '../../hooks/useDashboardData';

function isSafeUrl(url?: string): boolean {
  if (!url || typeof url !== 'string') return false;
  try {
    const parsed = new URL(url, window.location.origin);
    return parsed.protocol === 'http:' || parsed.protocol === 'https:';
  } catch {
    return false;
  }
}

export interface KapDetailModalProps {
  isOpen: boolean;
  onClose: () => void;
  kapData?: any | null;
  onTrade?: (stockCode: string) => void;
}

export function KapDetailModal({ isOpen, onClose, kapData, onTrade }: KapDetailModalProps) {
  const [showRaw, setShowRaw] = useState(false);

  const { data: rawData, isLoading: isRawLoading } = useKapRaw(
    showRaw ? kapData?.stock_code : null
  );

  if (!kapData) return null;

  return (
    <Modal
      isOpen={isOpen}
      onClose={() => {
        setShowRaw(false);
        onClose();
      }}
      title="KAP Bildirim Analizi"
    >
      <div className="space-y-4">
        <div className="rounded border border-[rgba(255,255,255,0.05)] bg-[rgba(255,255,255,0.03)] p-4">
          <div className="mb-4 flex items-start justify-between">
            <div>
              <h3 className="text-text-main text-lg font-bold">{kapData.stock_code}</h3>
              <p className="text-text-muted text-xs">
                {kapData.publish_date
                  ? new Date(kapData.publish_date).toLocaleString('tr-TR')
                  : kapData.published_at
                    ? new Date(kapData.published_at).toLocaleString('tr-TR')
                    : ''}
                {kapData.disclosure_type ? ` - ${kapData.disclosure_type}` : ''}
              </p>
            </div>
            {kapData.sentiment && (
              <span
                className={`rounded px-2 py-1 text-xs font-bold ${
                  kapData.sentiment.includes('POSITIVE')
                    ? 'bg-success/10 text-success'
                    : kapData.sentiment.includes('NEGATIVE')
                      ? 'bg-danger/10 text-danger'
                      : 'bg-warning/10 text-warning'
                }`}
              >
                {kapData.sentiment}
              </span>
            )}
          </div>

          <div className="text-text-main mb-2 text-sm font-semibold">
            {kapData.subject || kapData.title}
          </div>

          {!showRaw ? (
            <div className="text-text-muted border-t border-white/10 pt-3 text-sm leading-relaxed whitespace-pre-wrap">
              {kapData.summary_tr || kapData.summary}
            </div>
          ) : (
            <div className="mt-3 border-t border-white/10 pt-3">
              <h4 className="mb-2 text-xs font-bold tracking-wider text-white uppercase">
                Ham Bildirim Detayı
              </h4>
              {isRawLoading ? (
                <div className="flex justify-center py-4">
                  <div className="border-primary h-5 w-5 animate-spin rounded-full border-2 border-t-transparent"></div>
                </div>
              ) : rawData ? (
                <div className="max-h-[40vh] space-y-3 overflow-y-auto rounded bg-black/40 p-3">
                  {Array.isArray(rawData) ? (
                    rawData.length > 0 ? (
                      rawData.map((item: any, idx: number) => (
                        <div
                          key={idx}
                          className="border-b border-white/10 pb-3 last:border-b-0 last:pb-0"
                        >
                          <div className="text-text-secondary mb-1 flex items-center justify-between text-[10px]">
                            <span className="font-bold text-white">
                              #{item.disclosureIndex || idx + 1} {item.disclosureType || ''}
                            </span>
                            <span>{item.publishDate || item.publish_date || ''}</span>
                          </div>
                          <div className="mb-1 text-xs font-semibold text-white">
                            {item.title || item.subject || ''}
                          </div>
                          {item.summary && (
                            <p className="text-text-muted text-[11px] whitespace-pre-wrap">
                              {item.summary}
                            </p>
                          )}
                          {item.raw_html && (
                            <div
                              className="prose prose-invert prose-sm text-text-muted mt-1 text-xs"
                              dangerouslySetInnerHTML={{
                                __html: DOMPurify.sanitize(item.raw_html),
                              }}
                            />
                          )}
                          {item.content && (
                            <pre className="text-text-muted mt-1 font-mono text-[11px] whitespace-pre-wrap">
                              {item.content}
                            </pre>
                          )}
                          {item.attachments && item.attachments.length > 0 && (
                            <div className="mt-2 flex flex-wrap gap-2">
                              {item.attachments.map((att: any, i: number) =>
                                isSafeUrl(att.url) ? (
                                  <a
                                    key={i}
                                    href={att.url}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="rounded bg-white/10 px-2 py-1 text-[10px] text-white hover:bg-white/20"
                                  >
                                    📎 {att.name || `Ek ${i + 1}`}
                                  </a>
                                ) : null
                              )}
                            </div>
                          )}
                        </div>
                      ))
                    ) : (
                      <p className="text-[11px] text-gray-500 italic">
                        Bu hisse için ham bildirim kaydı bulunamadı.
                      </p>
                    )
                  ) : (rawData as any).raw_html ? (
                    <div
                      className="prose prose-invert prose-sm text-text-muted max-w-none text-xs"
                      dangerouslySetInnerHTML={{
                        __html: DOMPurify.sanitize((rawData as any).raw_html),
                      }}
                    />
                  ) : (rawData as any).content ? (
                    <pre className="text-text-muted font-mono text-[11px] whitespace-pre-wrap">
                      {(rawData as any).content}
                    </pre>
                  ) : (
                    <p className="text-[11px] text-gray-500 italic">
                      Sadece eklentiden ibaret veya metin içeriği yok.
                    </p>
                  )}
                </div>
              ) : (
                <div className="text-xs text-red-400">Ham veri alınamadı.</div>
              )}
            </div>
          )}
        </div>

        <div className="flex gap-2">
          <Button
            variant="secondary"
            className="flex-1 text-xs"
            onClick={() => setShowRaw(!showRaw)}
          >
            {showRaw ? 'Özeti Göster' : 'Ham Detayı Getir'}
          </Button>
          {kapData.link && isSafeUrl(kapData.link) && (
            <Button
              variant="secondary"
              className="flex-1 text-xs"
              onClick={() => window.open(kapData.link, '_blank', 'noopener,noreferrer')}
            >
              KAP'ta Aç
            </Button>
          )}
          <Button
            variant="primary"
            className="flex-1 text-xs"
            onClick={() => {
              onClose();
              setShowRaw(false);
              onTrade?.(kapData.stock_code);
            }}
          >
            İşlem Yap
          </Button>
        </div>
      </div>
    </Modal>
  );
}
