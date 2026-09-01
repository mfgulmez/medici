import React, { useState } from 'react';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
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

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Portföy Senkronizasyonu">
      <div
        role="tablist"
        aria-label="Sync Method Tabs"
        className="mb-4 flex border-b border-[rgba(255,255,255,0.1)]"
      >
        {['browser', 'paste', 'email', 'pending', 'history'].map((tab) => (
          <button
            key={tab}
            role="tab"
            aria-selected={activeTab === tab}
            onClick={() => setActiveTab(tab)}
            className={`px-4 py-2 text-sm font-medium ${
              activeTab === tab
                ? 'border-primary text-primary border-b-2'
                : 'text-text-secondary hover:text-white'
            }`}
          >
            {tab.charAt(0).toUpperCase() + tab.slice(1)}
            {tab === 'pending' && (pending?.length ?? 0) > 0 && (
              <span className="bg-danger ml-2 rounded-full px-2 py-0.5 text-xs text-white">
                {pending?.length}
              </span>
            )}
          </button>
        ))}
      </div>

      <div role="tabpanel" className="max-h-[60vh] overflow-y-auto pr-2">
        {activeTab === 'browser' && (
          <div className="space-y-4">
            <div className="rounded-lg border border-[rgba(255,255,255,0.06)] bg-[rgba(0,0,0,0.25)] p-4">
              <h3 className="mb-2 text-lg font-medium text-white">
                Otomatik Tarayıcı Senkronizasyonu
              </h3>
              <p className="text-text-secondary mb-4 text-sm">
                Playwright kullanarak açık olan Chrome oturumunuz üzerinden portföyünüzü otomatik
                çeker.
              </p>
              <Button
                onClick={handleBrowserSync}
                disabled={browserMutation.isPending || status?.is_syncing}
                className="w-full"
              >
                {browserMutation.isPending || status?.is_syncing
                  ? 'Senkronize Ediliyor...'
                  : 'Tetikle'}
              </Button>
            </div>
          </div>
        )}

        {activeTab === 'paste' && (
          <form onSubmit={handlePasteSync} className="space-y-4">
            <div>
              <label
                htmlFor="sync-paste-input"
                className="text-text-secondary mb-2 block text-sm font-medium"
              >
                İşCep Portföy Tablosunu Yapıştırın
              </label>
              <textarea
                id="sync-paste-input"
                value={pasteData}
                onChange={(e) => setPasteData(e.target.value)}
                rows={10}
                className="focus:border-primary w-full rounded-lg border border-[rgba(255,255,255,0.06)] bg-[rgba(0,0,0,0.25)] p-3 text-sm text-white focus:outline-none"
                placeholder="Hisse senedi ve fon verilerinizi Excel veya web'den kopyalayıp buraya yapıştırın..."
              />
            </div>
            <Button
              type="submit"
              disabled={pasteMutation.isPending || !pasteData}
              className="w-full"
            >
              {pasteMutation.isPending ? 'İşleniyor...' : 'Verileri Ayrıştır'}
            </Button>
          </form>
        )}

        {activeTab === 'email' && (
          <div className="space-y-4">
            <div className="rounded-lg border border-[rgba(255,255,255,0.06)] bg-[rgba(0,0,0,0.25)] p-4">
              <h3 className="mb-2 text-lg font-medium text-white">
                E-Posta Ekstresi Senkronizasyonu
              </h3>
              <p className="text-text-secondary mb-4 text-sm">
                IMAP üzerinden gelen aracı kurum PDF ekstrelerinizi okuyarak yeni işlemleri tespit
                eder.
              </p>
              <Button
                onClick={handleEmailSync}
                disabled={emailMutation.isPending}
                className="w-full"
              >
                {emailMutation.isPending ? 'Taranıyor...' : 'E-Postaları Tara'}
              </Button>
            </div>
          </div>
        )}

        {activeTab === 'pending' && (
          <div className="space-y-4">
            {!pending || pending.length === 0 ? (
              <p className="text-text-secondary py-8 text-center">Bekleyen işlem bulunmuyor.</p>
            ) : (
              pending.map((trade: any) => (
                <div
                  key={trade.id}
                  className="flex items-center justify-between rounded-lg border border-[rgba(255,255,255,0.06)] bg-[rgba(0,0,0,0.25)] p-4"
                >
                  <div>
                    <div className="flex items-center gap-2">
                      <span
                        className={`rounded px-2 py-0.5 text-xs font-medium ${
                          trade.action === 'BUY'
                            ? 'bg-success/20 text-success'
                            : 'bg-danger/20 text-danger'
                        }`}
                      >
                        {trade.action}
                      </span>
                      <span className="font-bold text-white">{trade.asset_code}</span>
                    </div>
                    <div className="text-text-secondary mt-1 text-sm">
                      {trade.quantity} Adet @{' '}
                      {parseFloat(trade.price || 0).toLocaleString('tr-TR', {
                        minimumFractionDigits: 2,
                      })}{' '}
                      TL
                    </div>
                  </div>
                  <div className="flex gap-2">
                    <Button
                      variant="danger"
                      onClick={() => rejectMutation.mutate(trade.id)}
                      disabled={rejectMutation.isPending || approveMutation.isPending}
                    >
                      Reddet
                    </Button>
                    <Button
                      variant="success"
                      onClick={() => approveMutation.mutate(trade.id)}
                      disabled={rejectMutation.isPending || approveMutation.isPending}
                    >
                      Onayla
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
              <p className="text-text-secondary py-8 text-center">
                Senkronizasyon geçmişi bulunmuyor.
              </p>
            ) : (
              history.map((item: any, i: number) => {
                const rawDate = item.started_at || item.timestamp || item.completed_at;
                const dateObj = rawDate ? new Date(rawDate) : null;
                const formattedDate =
                  dateObj && !isNaN(dateObj.getTime()) ? dateObj.toLocaleString('tr-TR') : '—';

                return (
                  <div
                    key={item.id ?? i}
                    className="flex justify-between border-b border-[rgba(255,255,255,0.06)] p-2 text-sm"
                  >
                    <span className="text-text-secondary">{formattedDate}</span>
                    <span className="text-white capitalize">{item.source}</span>
                    <span className={item.status === 'success' ? 'text-success' : 'text-danger'}>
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
