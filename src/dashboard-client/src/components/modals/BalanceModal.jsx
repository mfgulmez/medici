import React, { useState } from 'react';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';

export function BalanceModal({ isOpen, onClose }) {
  const [action, setAction] = useState('DEPOSIT');

  const handleSubmit = (e) => {
    e.preventDefault();
    // TODO: Connect to backend API
    console.log('Balance updated');
    onClose();
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Nakit Bakiye İşlemi">
      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="flex bg-[rgba(0,0,0,0.25)] rounded-lg p-1 border border-[rgba(255,255,255,0.06)]">
          <button 
            type="button"
            className={`flex-1 py-1.5 text-sm rounded-md transition-colors ${action === 'DEPOSIT' ? 'bg-[var(--color-success)] text-white' : 'text-[var(--color-text-muted)]'}`}
            onClick={() => setAction('DEPOSIT')}
          >
            Para Yatırma
          </button>
          <button 
            type="button"
            className={`flex-1 py-1.5 text-sm rounded-md transition-colors ${action === 'WITHDRAW' ? 'bg-[var(--color-danger)] text-white' : 'text-[var(--color-text-muted)]'}`}
            onClick={() => setAction('WITHDRAW')}
          >
            Para Çekme
          </button>
        </div>

        <div>
          <label className="block text-sm font-medium text-[var(--color-text-secondary)] mb-1">Tutar (TRY)</label>
          <input 
            type="text" 
            inputMode="decimal"
            required
            className="w-full bg-[rgba(0,0,0,0.25)] border border-[rgba(255,255,255,0.06)] rounded-lg px-3 py-2 text-white focus:outline-none focus:border-[var(--color-accent-blue)]"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-[var(--color-text-secondary)] mb-1">Tarih</label>
          <input 
            type="date" 
            required
            className="w-full bg-[rgba(0,0,0,0.25)] border border-[rgba(255,255,255,0.06)] rounded-lg px-3 py-2 text-white focus:outline-none focus:border-[var(--color-accent-blue)]"
          />
        </div>

        <Button type="submit" variant="primary" className="w-full mt-4">
          İşlemi Kaydet
        </Button>
      </form>
    </Modal>
  );
}
