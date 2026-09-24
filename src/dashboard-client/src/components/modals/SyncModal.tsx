import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
import { Tabs } from '../ui/Tabs';
import { Badge } from '../ui/Badge';
import {
  useBrowserSync,
  usePasteSync,
  useEmailSync,
  usePendingTrades,
  useApproveTrade,
  useRejectTrade,
  useSyncStatus,
  useSyncHistory,
} from '../../hooks/useSync';

export interface SyncModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export function SyncModal({ isOpen, onClose }: SyncModalProps) {
  const { t, i18n } = useTranslation(['modals', 'common']);
  const [activeTab, setActiveTab] = useState('browser');
  const [pasteData, setPasteData] = useState('');

  const { data: status } = useSyncStatus();
  const { data: pending } = usePendingTrades();
  const { data: history } = useSyncHistory();

  const browserMutation = useBrowserSync();
  const pasteMutation = usePasteSync();
  const emailMutation = useEmailSync();
  const approveMutation = useApproveTrade();
  const rejectMutation = useRejectTrade();

  const handleBrowserSync = async () => {
    await browserMutation.mutateAsync();
  };

  const handleEmailSync = async () => {
    await emailMutation.mutateAsync();
  };

  const handlePasteSync = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!pasteData) return;
    await pasteMutation.mutateAsync({ raw_text: pasteData, source: 'iscep' });
    setPasteData('');
  };

  const locale = i18n.language === 'en' ? 'en-US' : 'tr-TR';

  const syncTabs = [
    { id: 'browser', label: t('sync.tabs.browser', 'Browser') },
    { id: 'paste', label: t('sync.tabs.paste', 'Paste') },
    { id: 'email', label: t('sync.tabs.email', 'Email') },
    {
      id: 'pending',
      label: t('sync.tabs.pending', 'Pending'),
      badge: (pending?.length ?? 0) > 0 ? pending?.length : undefined,
    },
    { id: 'history', label: t('sync.tabs.history', 'History') },
  ];

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={t('sync.title', 'Portföy Senkronizasyonu')}
      maxWidth="max-w-xl"
    >
      <div className="mb-4">
        <Tabs
          value={activeTab}
          onValueChange={setActiveTab}
          tabs={syncTabs}
          ariaLabel={t('sync.ariaTabs', 'Senkronizasyon Yöntemleri')}
        />
      </div>

      <div role="tabpanel" className="max-h-[60vh] overflow-y-auto overscroll-contain pr-2">
        {activeTab === 'browser' && (
          <div className="space-y-4">
            <div className="border-border-card bg-surface-card rounded-xl border p-4">
              <h3 className="font-heading text-text-main mb-2 text-base font-semibold">
                {t('sync.autoBrowserTitle', 'Otomatik Tarayıcı Senkronizasyonu')}
              </h3>
              <p className="text-text-secondary mb-4 text-xs leading-relaxed">
                {t(
                  'sync.autoBrowserDesc',
                  'Playwright kullanarak açık olan Chrome oturumunuz üzerinden portföyünüzü otomatik senkronize eder.'
                )}
              </p>
              <Button
                onClick={handleBrowserSync}
                isLoading={browserMutation.isPending || status?.is_syncing}
                className="w-full"
              >
                {t('sync.startSync', 'Senkronizasyonu Başlat')}
              </Button>
            </div>
          </div>
        )}

        {activeTab === 'paste' && (
          <form onSubmit={handlePasteSync} className="space-y-4">
            <div>
              <label
                htmlFor="sync-paste-input"
                className="text-text-secondary mb-2 block text-xs font-semibold uppercase"
              >
                {t('sync.pasteLabel', 'İşCep Portföy Tablosunu Yapıştırın')}
              </label>
              <textarea
                id="sync-paste-input"
                value={pasteData}
                onChange={(e) => setPasteData(e.target.value)}
                rows={8}
                className="border-border-card bg-surface-input text-text-main focus:border-border-focus focus-visible:ring-primary w-full rounded-xl border p-3 font-mono text-xs transition-colors focus:outline-none focus-visible:ring-2"
                placeholder={t(
                  'sync.pastePlaceholder',
                  "Hisse senedi ve fon verilerinizi Excel veya web'den kopyalayıp buraya yapıştırın..."
                )}
              />
            </div>
            <Button
              type="submit"
              isLoading={pasteMutation.isPending}
              disabled={!pasteData}
              className="w-full"
            >
              {t('sync.parseAndSave', 'Verileri Ayrıştır ve Kaydet')}
            </Button>
          </form>
        )}

        {activeTab === 'email' && (
          <div className="space-y-4">
            <div className="border-border-card bg-surface-card rounded-xl border p-4">
              <h3 className="font-heading text-text-main mb-2 text-base font-semibold">
                {t('sync.emailTitle', 'E-Posta Ekstresi Senkronizasyonu')}
              </h3>
              <p className="text-text-secondary mb-4 text-xs leading-relaxed">
                {t(
                  'sync.emailDesc',
                  'IMAP üzerinden gelen aracı kurum PDF ekstrelerinizi okuyarak yeni işlemleri tespit eder.'
                )}
              </p>
              <Button
                onClick={handleEmailSync}
                isLoading={emailMutation.isPending}
                className="w-full"
              >
                {t('sync.scanEmails', 'E-Postaları Tara')}
              </Button>
            </div>
          </div>
        )}

        {activeTab === 'pending' && (
          <div className="space-y-3">
            {!pending || pending.length === 0 ? (
              <p className="text-text-muted py-8 text-center text-xs">
                {t('sync.noPending', 'Bekleyen işlem bulunmuyor.')}
              </p>
            ) : (
              pending.map((trade: any) => (
                <div
                  key={trade.id}
                  className="border-border-card bg-surface-card flex items-center justify-between rounded-xl border p-3.5"
                >
                  <div>
                    <div className="flex items-center gap-2">
                      <Badge variant={trade.action === 'BUY' ? 'success' : 'danger'} size="sm">
                        {trade.action}
                      </Badge>
                      <span className="font-heading text-text-main font-bold">
                        {trade.asset_code}
                      </span>
                    </div>
                    <div className="text-text-secondary mt-1 font-mono text-xs">
                      {trade.quantity} {t('sync.lot', 'Adet')} @{' '}
                      {parseFloat(trade.price || 0).toLocaleString(locale, {
                        minimumFractionDigits: 2,
                      })}{' '}
                      TL
                    </div>
                  </div>
                  <div className="flex gap-2">
                    <Button
                      variant="danger"
                      size="sm"
                      onClick={() => rejectMutation.mutate(trade.id)}
                      disabled={rejectMutation.isPending || approveMutation.isPending}
                    >
                      {t('sync.reject', 'Reddet')}
                    </Button>
                    <Button
                      variant="success"
                      size="sm"
                      onClick={() => approveMutation.mutate(trade.id)}
                      disabled={rejectMutation.isPending || approveMutation.isPending}
                    >
                      {t('sync.approve', 'Onayla')}
                    </Button>
                  </div>
                </div>
              ))
            )}
          </div>
        )}

        {activeTab === 'history' && (
          <div className="space-y-2">
            {!history || history.length === 0 ? (
              <p className="text-text-muted py-8 text-center text-xs">
                {t('sync.noHistory', 'Senkronizasyon geçmişi bulunmuyor.')}
              </p>
            ) : (
              history.map((item: any, i: number) => {
                const rawDate = item.started_at || item.timestamp || item.completed_at;
                const dateObj = rawDate ? new Date(rawDate) : null;
                const formattedDate =
                  dateObj && !isNaN(dateObj.getTime()) ? dateObj.toLocaleString(locale) : '—';

                return (
                  <div
                    key={item.id ?? i}
                    className="border-border-subtle flex justify-between border-b p-2.5 text-xs"
                  >
                    <span className="text-text-muted font-mono">{formattedDate}</span>
                    <span className="text-text-main font-semibold capitalize">{item.source}</span>
                    <span
                      className={`font-semibold ${
                        item.status === 'success' ? 'text-success' : 'text-danger'
                      }`}
                    >
                      {item.status}
                    </span>
                  </div>
                );
              })
            )}
          </div>
        )}
      </div>
    </Modal>
  );
}
