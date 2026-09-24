import React, { useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import { useTranslation } from 'react-i18next';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
import api from '../../services/api';
import { usePortfolio } from '../../hooks/useDashboardData';

const balanceSchema = z.object({
  action: z.enum(['DEPOSIT', 'WITHDRAW']),
  amount: z.coerce.number().positive('Tutar sıfırdan büyük olmalıdır.'),
  date: z.string().min(1, 'Tarih seçilmelidir.'),
});

type BalanceFormValues = z.infer<typeof balanceSchema>;

export interface BalanceModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export function BalanceModal({ isOpen, onClose }: BalanceModalProps) {
  const { t } = useTranslation(['modals', 'common']);
  const queryClient = useQueryClient();
  const { data: portfolio } = usePortfolio();

  const {
    register,
    handleSubmit,
    setValue,
    watch,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<BalanceFormValues>({
    resolver: zodResolver(balanceSchema) as any,
    defaultValues: {
      action: 'DEPOSIT',
      amount: '' as any,
      date: new Date().toISOString().split('T')[0],
    },
  });

  const action = watch('action');

  useEffect(() => {
    if (isOpen) {
      reset({
        action: 'DEPOSIT',
        amount: '' as any,
        date: new Date().toISOString().split('T')[0],
      });
    }
  }, [isOpen, reset]);

  const onSubmit = async (values: BalanceFormValues) => {
    try {
      const currentCash = parseFloat(portfolio?.cash_balance || '0');
      const targetBalance =
        values.action === 'WITHDRAW'
          ? Math.max(0, currentCash - values.amount)
          : currentCash + values.amount;

      await api.post('/balance', { amount: targetBalance });
      queryClient.invalidateQueries({ queryKey: ['portfolio'] });
      toast.success(
        values.action === 'DEPOSIT'
          ? t('modals:balance.successDeposit', {
              amount: values.amount.toLocaleString('tr-TR'),
              defaultValue: `₺${values.amount.toLocaleString('tr-TR')} hesaba yatırıldı.`,
            })
          : t('modals:balance.successWithdraw', {
              amount: values.amount.toLocaleString('tr-TR'),
              defaultValue: `₺${values.amount.toLocaleString('tr-TR')} hesaptan çekildi.`,
            })
      );
      onClose();
    } catch (err: any) {
      console.error('Balance submit error:', err);
      toast.error(
        t('modals:balance.error', {
          error: err?.response?.data?.detail || err.message,
          defaultValue: `Bakiye işlemi başarısız: ${err?.response?.data?.detail || err.message}`,
        })
      );
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={t('modals:balance.title', 'Nakit Bakiye İşlemi')}
    >
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
        <div className="border-border-card bg-surface-input flex rounded-lg border p-1">
          <button
            type="button"
            className={`flex-1 cursor-pointer rounded-md py-1.5 text-xs font-bold uppercase transition-colors ${
              action === 'DEPOSIT'
                ? 'bg-success shadow-glow-success text-white'
                : 'text-text-muted hover:text-text-main'
            }`}
            onClick={() => setValue('action', 'DEPOSIT')}
          >
            {t('modals:balance.deposit', 'Para Yatırma')}
          </button>
          <button
            type="button"
            className={`flex-1 cursor-pointer rounded-md py-1.5 text-xs font-bold uppercase transition-colors ${
              action === 'WITHDRAW'
                ? 'bg-danger shadow-glow-danger text-white'
                : 'text-text-muted hover:text-text-main'
            }`}
            onClick={() => setValue('action', 'WITHDRAW')}
          >
            {t('modals:balance.withdraw', 'Para Çekme')}
          </button>
        </div>

        <div>
          <label
            htmlFor="balance-amount"
            className="text-text-secondary mb-1 block text-xs font-semibold uppercase"
          >
            {t('modals:balance.amountLabel', 'Tutar (TRY)')}
          </label>
          <input
            id="balance-amount"
            type="number"
            inputMode="decimal"
            step="0.01"
            placeholder="0.00"
            {...register('amount')}
            className="border-border-card bg-surface-input text-text-main focus:border-border-focus focus-visible:ring-primary w-full rounded-lg border px-3 py-2 text-sm transition-colors focus:outline-none focus-visible:ring-2"
          />
          {errors.amount && <p className="text-2xs text-danger mt-1">{errors.amount.message}</p>}
        </div>

        <div>
          <label
            htmlFor="balance-date"
            className="text-text-secondary mb-1 block text-xs font-semibold uppercase"
          >
            {t('modals:balance.dateLabel', 'İşlem Tarihi')}
          </label>
          <input
            id="balance-date"
            type="date"
            {...register('date')}
            className="border-border-card bg-surface-input text-text-main focus:border-border-focus focus-visible:ring-primary w-full rounded-lg border px-3 py-2 text-sm transition-colors focus:outline-none focus-visible:ring-2"
          />
          {errors.date && <p className="text-2xs text-danger mt-1">{errors.date.message}</p>}
        </div>

        <Button
          type="submit"
          variant={action === 'DEPOSIT' ? 'success' : 'danger'}
          className="mt-4 w-full"
          isLoading={isSubmitting}
        >
          {action === 'DEPOSIT'
            ? t('modals:balance.submitDeposit', 'Bakiyeyi Artır')
            : t('modals:balance.submitWithdraw', 'Bakiyeyi Azalt')}
        </Button>
      </form>
    </Modal>
  );
}
