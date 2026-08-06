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
  useSyncHistory
} from '../../hooks/useSync';

export function SyncModal({ isOpen, onClose }) {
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

  const handlePasteSync = async (e) => {
    e.preventDefault();
    if (!pasteData) return;
    await pasteMutation.mutateAsync({ raw_text: pasteData, source: 'iscep' });
    setPasteData('');
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Portföy Senkronizasyonu">
      <div role="tablist" aria-label="Sync Method Tabs" className="flex border-b border-[rgba(255,255,255,0.1)] mb-4">
        {['browser', 'paste', 'email', 'pending', 'history'].map(tab => (
          <button
            key={tab}
            role="tab"
            aria-selected={activeTab === tab}
            onClick={() => setActiveTab(tab)}
            className={`px-4 py-2 text-sm font-medium ${
              activeTab === tab 
                ? 'text-[var(--color-accent-blue)] border-b-2 border-[var(--color-accent-blue)]' 
                : 'text-[var(--color-text-secondary)] hover:text-white'
            }`}
          >
            {tab.charAt(0).toUpperCase() + tab.slice(1)}
            {tab === 'pending' && pending?.length > 0 && (
              <span className="ml-2 bg-[var(--color-danger)] text-white text-xs px-2 py-0.5 rounded-full">
                {pending.length}
              </span>
            )}
          </button>
        ))}
      </div>

      <div role="tabpanel" className="max-h-[60vh] overflow-y-auto pr-2">
        {activeTab === 'browser' && (
          <div className="space-y-4">
            <div className="bg-[rgba(0,0,0,0.25)] p-4 rounded-lg border border-[rgba(255,255,255,0.06)]">
              <h3 className="text-lg font-medium text-white mb-2">Otomatik Tarayıcı Senkronizasyonu</h3>
              <p className="text-sm text-[var(--color-text-secondary)] mb-4">
                Playwright kullanarak açık olan Chrome oturumunuz üzerinden portföyünüzü otomatik çeker.
              </p>
              <Button 
                onClick={handleBrowserSync} 
                disabled={browserMutation.isPending || status?.is_syncing}
                className="w-full"
              >
                {browserMutation.isPending || status?.is_syncing ? 'Senkronize Ediliyor...' : 'Tetikle'}
              </Button>
            </div>
          </div>
        )}

        {activeTab === 'paste' && (
          <form onSubmit={handlePasteSync} className="space-y-4">
            <div>
              <label htmlFor="sync-paste-input" className="block text-sm font-medium text-[var(--color-text-secondary)] mb-2">
                İşCep Portföy Tablosunu Yapıştırın
              </label>
              <textarea
                id="sync-paste-input"
                value={pasteData}
                onChange={e => setPasteData(e.target.value)}
                rows={10}
                className="w-full bg-[rgba(0,0,0,0.25)] border border-[rgba(255,255,255,0.06)] rounded-lg p-3 text-sm text-white focus:outline-none focus:border-[var(--color-accent-blue)]"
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
            <div className="bg-[rgba(0,0,0,0.25)] p-4 rounded-lg border border-[rgba(255,255,255,0.06)]">
              <h3 className="text-lg font-medium text-white mb-2">E-Posta Ekstresi Senkronizasyonu</h3>
              <p className="text-sm text-[var(--color-text-secondary)] mb-4">
                IMAP üzerinden gelen aracı kurum PDF ekstrelerinizi okuyarak yeni işlemleri tespit eder.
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
              <p className="text-center text-[var(--color-text-secondary)] py-8">Bekleyen işlem bulunmuyor.</p>
            ) : (
              pending.map(trade => (
                <div key={trade.id} className="bg-[rgba(0,0,0,0.25)] p-4 rounded-lg border border-[rgba(255,255,255,0.06)] flex justify-between items-center">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className={`px-2 py-0.5 text-xs rounded font-medium ${
                        trade.action === 'BUY' ? 'bg-[rgba(16,185,129,0.2)] text-[var(--color-success)]' 
                        : 'bg-[rgba(239,68,68,0.2)] text-[var(--color-danger)]'
                      }`}>
                        {trade.action}
                      </span>
                      <span className="font-bold text-white">{trade.asset_code}</span>
                    </div>
                    <div className="text-sm text-[var(--color-text-secondary)] mt-1">
                      {trade.quantity} Adet @ {trade.price.toLocaleString('tr-TR', { minimumFractionDigits: 2 })} TL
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
              <p className="text-center text-[var(--color-text-secondary)] py-8">Senkronizasyon geçmişi bulunmuyor.</p>
            ) : (
              history.map((item, i) => (
                <div key={i} className="text-sm flex justify-between p-2 border-b border-[rgba(255,255,255,0.06)]">
                  <span className="text-[var(--color-text-secondary)]">{new Date(item.timestamp).toLocaleString('tr-TR')}</span>
                  <span className="text-white capitalize">{item.source}</span>
                  <span className={item.status === 'success' ? 'text-[var(--color-success)]' : 'text-[var(--color-danger)]'}>
                    {item.status}
                  </span>
                </div>
              ))
            )}
          </div>
        )}
      </div>
    </Modal>
  );
}
