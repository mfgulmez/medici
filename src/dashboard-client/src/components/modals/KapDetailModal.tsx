import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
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
  const { t, i18n } = useTranslation(['modals', 'common']);
  const [showRaw, setShowRaw] = useState(false);

  const { data: rawData, isLoading: isRawLoading } = useKapRaw(
    showRaw ? kapData?.stock_code : null
  );

  if (!kapData) return null;

  const locale = i18n.language === 'en' ? 'en-US' : 'tr-TR';

  const sentimentVariant = kapData.sentiment?.includes('POSITIVE')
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
      title={t('kapDetail.title', 'KAP Bildirim Analizi')}
      maxWidth="max-w-xl"
    >
      <div className="space-y-4">
        <div className="border-border-card bg-surface-card rounded-xl border p-4">
          <div className="mb-4 flex items-start justify-between">
            <div>
              <h3 className="font-heading text-text-main text-lg font-bold">
                {kapData.stock_code}
              </h3>
              <p className="text-2xs text-text-muted">
                {kapData.publish_date
                  ? new Date(kapData.publish_date).toLocaleString(locale)
                  : kapData.published_at
                    ? new Date(kapData.published_at).toLocaleString(locale)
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

          <div className="text-text-main mb-2 text-sm font-semibold">
            {kapData.subject || kapData.title}
          </div>

          {!showRaw ? (
            <div className="border-border-subtle text-text-secondary border-t pt-3 text-sm leading-relaxed whitespace-pre-wrap">
              {kapData.summary_tr || kapData.summary}
            </div>
          ) : (
            <div className="border-border-subtle mt-3 border-t pt-3">
              <h4 className="text-2xs text-text-secondary mb-2 font-bold tracking-wider uppercase">
                {t('kapDetail.rawDetails', 'Ham Bildirim Detayı')}
              </h4>
              {isRawLoading ? (
                <div className="space-y-2 py-2" aria-busy="true">
                  <Skeleton variant="card" height="120px" />
                </div>
              ) : rawData ? (
                <div className="border-border-subtle bg-surface-input max-h-[40vh] space-y-3 overflow-y-auto overscroll-contain rounded-lg border p-3">
                  {Array.isArray(rawData) ? (
                    rawData.length > 0 ? (
                      rawData.map((item: any, idx: number) => (
                        <div
                          key={idx}
                          className="border-border-subtle border-b pb-3 last:border-b-0 last:pb-0"
                        >
                          <div className="text-2xs text-text-muted mb-1 flex items-center justify-between">
                            <span className="text-text-main font-bold">
                              #{item.disclosureIndex || idx + 1} {item.disclosureType || ''}
                            </span>
                            <span>{item.publishDate || item.publish_date || ''}</span>
                          </div>
                          <div className="text-text-main mb-1 text-xs font-semibold">
                            {item.title || item.subject || ''}
                          </div>
                          {item.summary && (
                            <p className="text-2xs text-text-muted whitespace-pre-wrap">
                              {item.summary}
                            </p>
                          )}
                          {item.raw_html && (
                            <div
                              className="prose prose-invert prose-sm text-text-secondary mt-1 text-xs"
                              dangerouslySetInnerHTML={{
                                __html: DOMPurify.sanitize(item.raw_html),
                              }}
                            />
                          )}
                          {item.content && (
                            <pre className="text-2xs text-text-muted mt-1 font-mono whitespace-pre-wrap">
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
                                    className="border-border-subtle bg-surface-subtle text-2xs text-text-main hover:bg-surface-subtle-hover rounded border px-2 py-1 transition-colors"
                                  >
                                    📎{' '}
                                    {att.name ||
                                      t('kapDetail.attachment', 'Ek {{index}}', { index: i + 1 })}
                                  </a>
                                ) : null
                              )}
                            </div>
                          )}
                        </div>
                      ))
                    ) : (
                      <p className="text-2xs text-text-muted italic">
                        {t('kapDetail.noRawRecord', 'Bu hisse için ham bildirim kaydı bulunamadı.')}
                      </p>
                    )
                  ) : (rawData as any).raw_html ? (
                    <div
                      className="prose prose-invert prose-sm text-text-secondary max-w-none text-xs"
                      dangerouslySetInnerHTML={{
                        __html: DOMPurify.sanitize((rawData as any).raw_html),
                      }}
                    />
                  ) : (rawData as any).content ? (
                    <pre className="text-2xs text-text-muted font-mono whitespace-pre-wrap">
                      {(rawData as any).content}
                    </pre>
                  ) : (
                    <p className="text-2xs text-text-muted italic">
                      {t(
                        'kapDetail.attachmentOnly',
                        'Sadece eklentiden ibaret veya metin içeriği yok.'
                      )}
                    </p>
                  )}
                </div>
              ) : (
                <div className="text-danger text-xs">
                  {t('kapDetail.rawFetchError', 'Ham veri alınamadı.')}
                </div>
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
            {showRaw
              ? t('kapDetail.showSummary', 'Özeti Göster')
              : t('kapDetail.fetchRaw', 'Ham Detayı Getir')}
          </Button>
          {kapData.link && isSafeUrl(kapData.link) && (
            <Button
              variant="secondary"
              className="flex-1 text-xs"
              onClick={() => window.open(kapData.link, '_blank', 'noopener,noreferrer')}
            >
              {t('kapDetail.openInKap', "KAP'ta Aç")}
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
            {t('kapDetail.tradeAction', 'İşlem Yap')}
          </Button>
        </div>
      </div>
    </Modal>
  );
}
