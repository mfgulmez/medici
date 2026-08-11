import React, { useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
import api from '../../services/api';
import { usePortfolio } from '../../hooks/useDashboardData';

export function BalanceModal({ isOpen, onClose }) {
  const queryClient = useQueryClient();
  const { data: portfolio } = usePortfolio();
  const [action, setAction] = useState('DEPOSIT');
  const [amount, setAmount] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!amount) return;
    setIsSubmitting(true);
    try {
      const val = parseFloat(amount);
      const currentCash = parseFloat(portfolio?.cash_balance || 0);
      const targetBalance = action === 'WITHDRAW' ? Math.max(0, currentCash - val) : currentCash + val;
      await api.post('/balance', { amount: targetBalance });
      queryClient.invalidateQueries({ queryKey: ['portfolio'] });
      setAmount('');
      onClose();
    } catch (err) {
      console.error('Balance submit error:', err);
    } finally {
      setIsSubmitting(false);
    }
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
            type="number" 
            inputMode="decimal"
            step="0.01"
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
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

        <Button type="submit" variant="primary" className="w-full mt-4" disabled={isSubmitting}>
          {isSubmitting ? 'Kaydediliyor...' : 'İşlemi Kaydet'}
        </Button>
      </form>
    </Modal>
  );
}
