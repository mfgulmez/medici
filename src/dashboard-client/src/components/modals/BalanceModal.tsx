import React, { useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
import api from '../../services/api';
import { usePortfolio } from '../../hooks/useDashboardData';

export interface BalanceModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export function BalanceModal({ isOpen, onClose }: BalanceModalProps) {
  const queryClient = useQueryClient();
  const { data: portfolio } = usePortfolio();
  const [action, setAction] = useState<'DEPOSIT' | 'WITHDRAW'>('DEPOSIT');
  const [amount, setAmount] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!amount) return;
    setIsSubmitting(true);
    try {
      const val = parseFloat(amount);
      const currentCash = parseFloat(portfolio?.cash_balance || '0');
      const targetBalance =
        action === 'WITHDRAW' ? Math.max(0, currentCash - val) : currentCash + val;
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
        <div className="flex rounded-lg border border-[rgba(255,255,255,0.06)] bg-[rgba(0,0,0,0.25)] p-1">
          <button
            type="button"
            className={`flex-1 rounded-md py-1.5 text-sm transition-colors ${action === 'DEPOSIT' ? 'bg-success text-white' : 'text-text-muted'}`}
            onClick={() => setAction('DEPOSIT')}
          >
            Para Yatırma
          </button>
          <button
            type="button"
            className={`flex-1 rounded-md py-1.5 text-sm transition-colors ${action === 'WITHDRAW' ? 'bg-danger text-white' : 'text-text-muted'}`}
            onClick={() => setAction('WITHDRAW')}
          >
            Para Çekme
          </button>
        </div>

        <div>
          <label className="text-text-secondary mb-1 block text-sm font-medium">Tutar (TRY)</label>
          <input
            type="number"
            inputMode="decimal"
            step="0.01"
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
            required
            className="focus:border-primary w-full rounded-lg border border-[rgba(255,255,255,0.06)] bg-[rgba(0,0,0,0.25)] px-3 py-2 text-white focus:outline-none"
          />
        </div>

        <div>
          <label className="text-text-secondary mb-1 block text-sm font-medium">Tarih</label>
          <input
            type="date"
            required
            className="focus:border-primary w-full rounded-lg border border-[rgba(255,255,255,0.06)] bg-[rgba(0,0,0,0.25)] px-3 py-2 text-white focus:outline-none"
          />
        </div>

        <Button type="submit" variant="primary" className="mt-4 w-full" disabled={isSubmitting}>
          {isSubmitting ? 'Kaydediliyor...' : 'İşlemi Kaydet'}
        </Button>
      </form>
    </Modal>
  );
}
