import React, { useState } from 'react';
import DOMPurify from 'dompurify';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
import { Badge } from '../ui/Badge';
import { Skeleton } from '../ui/Skeleton';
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

  const sentimentVariant =
    kapData.sentiment?.includes('POSITIVE')
      ? 'success'
      : kapData.sentiment?.includes('NEGATIVE')
        ? 'danger'
        : 'warning';

  return (
    <Modal
      isOpen={isOpen}
      onClose={() => {
        setShowRaw(false);
        onClose();
      }}
      title="KAP Bildirim Analizi"
      maxWidth="max-w-xl"
    >
      <div className="space-y-4">
        <div className="rounded-xl border border-border-card bg-surface-card p-4">
          <div className="mb-4 flex items-start justify-between">
            <div>
              <h3 className="font-heading text-lg font-bold text-text-main">{kapData.stock_code}</h3>
              <p className="text-2xs text-text-muted">
                {kapData.publish_date
                  ? new Date(kapData.publish_date).toLocaleString('tr-TR')
                  : kapData.published_at
                    ? new Date(kapData.published_at).toLocaleString('tr-TR')
                    : ''}
                {kapData.disclosure_type ? ` - ${kapData.disclosure_type}` : ''}
              </p>
            </div>
            {kapData.sentiment && (
              <Badge variant={sentimentVariant} size="sm">
                {kapData.sentiment}
              </Badge>
            )}
          </div>

          <div className="mb-2 text-sm font-semibold text-text-main">
            {kapData.subject || kapData.title}
          </div>

          {!showRaw ? (
            <div className="border-t border-border-subtle pt-3 text-sm leading-relaxed whitespace-pre-wrap text-text-secondary">
              {kapData.summary_tr || kapData.summary}
            </div>
          ) : (
            <div className="mt-3 border-t border-border-subtle pt-3">
              <h4 className="mb-2 text-2xs font-bold tracking-wider text-text-secondary uppercase">
                Ham Bildirim Detayı
              </h4>
              {isRawLoading ? (
                <div className="space-y-2 py-2" aria-busy="true">
                  <Skeleton variant="card" height="120px" />
                </div>
              ) : rawData ? (
                <div className="max-h-[40vh] space-y-3 overflow-y-auto overscroll-contain rounded-lg border border-border-subtle bg-surface-input p-3">
                  {Array.isArray(rawData) ? (
                    rawData.length > 0 ? (
                      rawData.map((item: any, idx: number) => (
                        <div
                          key={idx}
                          className="border-b border-border-subtle pb-3 last:border-b-0 last:pb-0"
                        >
                          <div className="mb-1 flex items-center justify-between text-2xs text-text-muted">
                            <span className="font-bold text-text-main">
                              #{item.disclosureIndex || idx + 1} {item.disclosureType || ''}
                            </span>
                            <span>{item.publishDate || item.publish_date || ''}</span>
                          </div>
                          <div className="mb-1 text-xs font-semibold text-text-main">
                            {item.title || item.subject || ''}
                          </div>
                          {item.summary && (
                            <p className="text-2xs whitespace-pre-wrap text-text-muted">
                              {item.summary}
                            </p>
                          )}
                          {item.raw_html && (
                            <div
                              className="prose prose-invert prose-sm mt-1 text-xs text-text-secondary"
                              dangerouslySetInnerHTML={{
                                __html: DOMPurify.sanitize(item.raw_html),
                              }}
                            />
                          )}
                          {item.content && (
                            <pre className="mt-1 font-mono text-2xs whitespace-pre-wrap text-text-muted">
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
                                    className="rounded border border-border-subtle bg-surface-subtle px-2 py-1 text-2xs text-text-main hover:bg-surface-subtle-hover transition-colors"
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
                      <p className="text-2xs text-text-muted italic">
                        Bu hisse için ham bildirim kaydı bulunamadı.
                      </p>
                    )
                  ) : (rawData as any).raw_html ? (
                    <div
                      className="prose prose-invert prose-sm max-w-none text-xs text-text-secondary"
                      dangerouslySetInnerHTML={{
                        __html: DOMPurify.sanitize((rawData as any).raw_html),
                      }}
                    />
                  ) : (rawData as any).content ? (
                    <pre className="font-mono text-2xs whitespace-pre-wrap text-text-muted">
                      {(rawData as any).content}
                    </pre>
                  ) : (
                    <p className="text-2xs text-text-muted italic">
                      Sadece eklentiden ibaret veya metin içeriği yok.
                    </p>
                  )}
                </div>
              ) : (
                <div className="text-xs text-danger">Ham veri alınamadı.</div>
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
