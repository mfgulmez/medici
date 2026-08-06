import React from 'react';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';

export function IpoDetailModal({ isOpen, onClose, ipoData, onTrade }) {
  if (!ipoData) return null;

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Halka Arz Detayı">
      <div className="space-y-4">
        <div className="bg-[rgba(255,255,255,0.03)] border border-[rgba(255,255,255,0.05)] rounded p-4">
          <div className="flex justify-between items-start mb-2">
            <h3 className="font-bold text-lg text-[var(--color-text-main)]">{ipoData.asset_code}</h3>
            <span className={`px-2 py-1 rounded text-xs font-bold ${ipoData.status === 'ACTIVE' ? 'bg-[var(--color-success)]/20 text-[var(--color-success)]' : 'bg-white/10 text-[var(--color-text-muted)]'}`}>
              {ipoData.status}
            </span>
          </div>
          <p className="text-sm text-[var(--color-text-muted)] mb-4">{ipoData.company_name}</p>
          
          <div className="grid grid-cols-2 gap-4">
            <div>
              <div className="text-xs text-[var(--color-text-muted)]">Fiyat</div>
              <div className="font-semibold text-[var(--color-accent-blue)]">{parseFloat(ipoData.price || 0).toLocaleString('tr-TR', {style:'currency', currency:'TRY', minimumFractionDigits:2})}</div>
            </div>
            <div>
              <div className="text-xs text-[var(--color-text-muted)]">Talep Toplama</div>
              <div className="font-semibold">{ipoData.book_building_dates}</div>
            </div>
          </div>
        </div>
        
        {ipoData.status === 'ACTIVE' && (
          <Button variant="primary" className="w-full" onClick={() => { onClose(); onTrade(ipoData.asset_code, 'BUY', ipoData.price); }}>
            Halka Arza Katıl
          </Button>
        )}
      </div>
    </Modal>
  );
}
