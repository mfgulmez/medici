import React, { useState } from 'react';
import DOMPurify from 'dompurify';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
import { useKapRaw } from '../../hooks/useDashboardData';

function isSafeUrl(url) {
  if (!url || typeof url !== 'string') return false;
  try {
    const parsed = new URL(url, window.location.origin);
    return parsed.protocol === 'http:' || parsed.protocol === 'https:';
  } catch {
    return false;
  }
}

export function KapDetailModal({ isOpen, onClose, kapData, onTrade }) {
  const [showRaw, setShowRaw] = useState(false);
  
  // Use raw code query. Only fetch if showRaw is true and we have a code.
  const { data: rawData, isLoading: isRawLoading } = useKapRaw(showRaw ? kapData?.stock_code : null);

  if (!kapData) return null;

  return (
    <Modal isOpen={isOpen} onClose={() => { setShowRaw(false); onClose(); }} title="KAP Bildirim Analizi">
      <div className="space-y-4">
        <div className="bg-[rgba(255,255,255,0.03)] border border-[rgba(255,255,255,0.05)] rounded p-4">
          <div className="flex justify-between items-start mb-4">
            <div>
              <h3 className="font-bold text-lg text-[var(--color-text-main)]">{kapData.stock_code}</h3>
              <p className="text-xs text-[var(--color-text-muted)]">
                {kapData.publish_date ? new Date(kapData.publish_date).toLocaleString('tr-TR') : 
                 (kapData.published_at ? new Date(kapData.published_at).toLocaleString('tr-TR') : '')} 
                {kapData.disclosure_type ? ` - ${kapData.disclosure_type}` : ''}
              </p>
            </div>
            {kapData.sentiment && (
              <span className={`px-2 py-1 rounded text-xs font-bold ${
                kapData.sentiment.includes('POSITIVE') ? 'bg-[var(--color-success)]/10 text-[var(--color-success)]' : 
                kapData.sentiment.includes('NEGATIVE') ? 'bg-[var(--color-danger)]/10 text-[var(--color-danger)]' : 
                'bg-[var(--color-warning)]/10 text-[var(--color-warning)]'
              }`}>
                {kapData.sentiment}
              </span>
            )}
          </div>
          
          <div className="text-sm text-[var(--color-text-main)] mb-2 font-semibold">
            {kapData.subject || kapData.title}
          </div>
          
          {!showRaw ? (
            <div className="text-sm text-[var(--color-text-muted)] whitespace-pre-wrap leading-relaxed border-t border-white/10 pt-3">
              {kapData.summary_tr || kapData.summary}
            </div>
          ) : (
            <div className="border-t border-white/10 pt-3 mt-3">
              <h4 className="text-xs font-bold text-white mb-2 uppercase tracking-wider">Ham Bildirim Detayı</h4>
              {isRawLoading ? (
                <div className="flex justify-center py-4">
                  <div className="w-5 h-5 border-2 border-[var(--color-primary)] border-t-transparent rounded-full animate-spin"></div>
                </div>
              ) : rawData ? (
                <div className="max-h-[40vh] overflow-y-auto bg-black/40 p-3 rounded space-y-3">
                  {Array.isArray(rawData) ? (
                    rawData.length > 0 ? (
                      rawData.map((item, idx) => (
                        <div key={idx} className="border-b border-white/10 pb-3 last:border-b-0 last:pb-0">
                          <div className="flex justify-between items-center text-[10px] text-[var(--color-text-secondary)] mb-1">
                            <span className="font-bold text-white">#{item.disclosureIndex || idx + 1} {item.disclosureType || ''}</span>
                            <span>{item.publishDate || item.publish_date || ''}</span>
                          </div>
                          <div className="text-xs font-semibold text-white mb-1">{item.title || item.subject || ''}</div>
                          {item.summary && <p className="text-[11px] text-[var(--color-text-muted)] whitespace-pre-wrap">{item.summary}</p>}
                          {item.raw_html && (
                            <div
                              className="prose prose-invert prose-sm text-xs text-[var(--color-text-muted)] mt-1"
                              dangerouslySetInnerHTML={{ __html: DOMPurify.sanitize(item.raw_html) }}
                            />
                          )}
                          {item.content && <pre className="whitespace-pre-wrap text-[11px] text-[var(--color-text-muted)] font-mono mt-1">{item.content}</pre>}
                          {item.attachments && item.attachments.length > 0 && (
                            <div className="mt-2 flex flex-wrap gap-2">
                              {item.attachments.map((att, i) => (
                                isSafeUrl(att.url) ? (
                                  <a key={i} href={att.url} target="_blank" rel="noopener noreferrer" className="text-[10px] bg-white/10 px-2 py-1 rounded text-white hover:bg-white/20">📎 {att.name || `Ek ${i+1}`}</a>
                                ) : null
                              ))}
                            </div>
                          )}
                        </div>
                      ))
                    ) : (
                      <p className="text-[11px] text-gray-500 italic">Bu hisse için ham bildirim kaydı bulunamadı.</p>
                    )
                  ) : rawData.raw_html ? (
                    <div
                      className="prose prose-invert prose-sm max-w-none text-[var(--color-text-muted)] text-xs"
                      dangerouslySetInnerHTML={{ __html: DOMPurify.sanitize(rawData.raw_html) }}
                    />
                  ) : rawData.content ? (
                    <pre className="whitespace-pre-wrap text-[11px] text-[var(--color-text-muted)] font-mono">{rawData.content}</pre>
                  ) : (
                    <p className="text-[11px] text-gray-500 italic">Sadece eklentiden ibaret veya metin içeriği yok.</p>
                  )}
                </div>
              ) : (
                <div className="text-xs text-red-400">Ham veri alınamadı.</div>
              )}
            </div>
          )}
        </div>
        
        <div className="flex gap-2">
          <Button variant="secondary" className="flex-1 text-xs" onClick={() => setShowRaw(!showRaw)}>
            {showRaw ? 'Özeti Göster' : 'Ham Detayı Getir'}
          </Button>
          {kapData.link && isSafeUrl(kapData.link) && (
            <Button variant="secondary" className="flex-1 text-xs" onClick={() => window.open(kapData.link, '_blank', 'noopener,noreferrer')}>
              KAP'ta Aç
            </Button>
          )}
          <Button variant="primary" className="flex-1 text-xs" onClick={() => { onClose(); setShowRaw(false); onTrade(kapData.stock_code); }}>
            İşlem Yap
          </Button>
        </div>
      </div>
    </Modal>
  );
}

