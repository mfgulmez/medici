import React, { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
import api from '../../services/api';

const tradeSchema = z.object({
  assetCode: z.string().min(1, 'Varlık kodu girilmelidir.').max(10),
  action: z.enum(['BUY', 'SELL']),
  price: z.coerce.number().positive('Fiyat sıfırdan büyük olmalıdır.'),
  amount: z.coerce.number().optional(),
  quantity: z.coerce.number().optional(),
});

type TradeFormValues = z.infer<typeof tradeSchema>;

export interface TradeModalProps {
  isOpen: boolean;
  onClose: () => void;
  initialData?: {
    asset?: string;
    action?: 'BUY' | 'SELL';
    price?: string | number;
    amount?: string | number;
    qty?: string | number;
  } | null;
}

export function TradeModal({ isOpen, onClose, initialData = null }: TradeModalProps) {
  const queryClient = useQueryClient();
  const [tradeMode, setTradeMode] = useState<'AMOUNT' | 'QUANTITY'>('AMOUNT');

  const {
    register,
    handleSubmit,
    setValue,
    watch,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<TradeFormValues>({
    resolver: zodResolver(tradeSchema) as any,
    defaultValues: {
      assetCode: '',
      action: 'BUY',
      price: '' as any,
      amount: '' as any,
      quantity: '' as any,
    },
  });

  const action = watch('action');
  const watchedPrice = watch('price');
  const watchedAmount = watch('amount');
  const watchedQuantity = watch('quantity');

  useEffect(() => {
    if (isOpen) {
      if (initialData) {
        reset({
          assetCode: initialData.asset || '',
          action: initialData.action || 'BUY',
          price: initialData.price ? Number(initialData.price) : ('' as any),
          amount: initialData.amount ? Number(initialData.amount) : ('' as any),
          quantity: initialData.qty ? Number(initialData.qty) : ('' as any),
        });
        if (initialData.qty && !initialData.amount) {
          setTradeMode('QUANTITY');
        } else {
          setTradeMode('AMOUNT');
        }
      }
    } else {
      reset({
        assetCode: '',
        action: 'BUY',
        price: '' as any,
        amount: '' as any,
        quantity: '' as any,
      });
    }
  }, [isOpen, initialData, reset]);

  const onSubmit = async (values: TradeFormValues) => {
    try {
      const calculatedQty =
        tradeMode === 'QUANTITY'
          ? values.quantity
          : values.amount && values.price
            ? values.amount / values.price
            : values.amount || 1;

      await api.post('/trades', {
        asset_code: values.assetCode.toUpperCase(),
        asset_type: 'EQUITY',
        action: values.action,
        quantity: calculatedQty || 1,
        price: values.price || 1.0,
        notes: `Manual web trade (${tradeMode})`,
      });

      queryClient.invalidateQueries({ queryKey: ['portfolio'] });
      queryClient.invalidateQueries({ queryKey: ['trades'] });
      toast.success(
        `${values.assetCode.toUpperCase()} için ${values.action === 'BUY' ? 'Alış' : 'Satış'} emri iletildi.`
      );
      onClose();
    } catch (err: any) {
      console.error('Trade submit error:', err);
      toast.error(`Emir iletimi başarısız: ${err?.response?.data?.detail || err.message}`);
    }
  };

  const calculatedEstimate = () => {
    if (tradeMode === 'AMOUNT' && watchedAmount && watchedPrice) {
      const qty = Number(watchedAmount) / Number(watchedPrice);
      return `Tahmini Adet: ~${qty.toFixed(2)}`;
    }
    if (tradeMode === 'QUANTITY' && watchedQuantity && watchedPrice) {
      const total = Number(watchedQuantity) * Number(watchedPrice);
      return `Tahmini Tutar: ~₺${total.toLocaleString('tr-TR', { minimumFractionDigits: 2 })}`;
    }
    return null;
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Hızlı İşlem (Emir İletimi)">
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
        <div>
          <label htmlFor="trade-asset" className="mb-1 block text-xs font-semibold text-text-secondary uppercase">
            Varlık (Hisse / Fon Kodu)
          </label>
          <input
            id="trade-asset"
            type="text"
            placeholder="örn: THYAO, TI2, USD"
            {...register('assetCode')}
            className="w-full rounded-lg border border-border-card bg-surface-input px-3 py-2 text-sm text-text-main uppercase transition-colors focus:border-border-focus focus:outline-none focus-visible:ring-2 focus-visible:ring-primary"
          />
          {errors.assetCode && (
            <p className="mt-1 text-2xs text-danger">{errors.assetCode.message}</p>
          )}
        </div>

        <div className="flex rounded-lg border border-border-card bg-surface-input p-1">
          <button
            type="button"
            className={`flex-1 cursor-pointer rounded-md py-1.5 text-xs font-bold uppercase transition-colors ${
              action === 'BUY' ? 'bg-success text-white shadow-glow-success' : 'text-text-muted hover:text-text-main'
            }`}
            onClick={() => setValue('action', 'BUY')}
          >
            Alış Emri
          </button>
          <button
            type="button"
            className={`flex-1 cursor-pointer rounded-md py-1.5 text-xs font-bold uppercase transition-colors ${
              action === 'SELL' ? 'bg-danger text-white shadow-glow-danger' : 'text-text-muted hover:text-text-main'
            }`}
            onClick={() => setValue('action', 'SELL')}
          >
            Satış Emri
          </button>
        </div>

        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => setTradeMode('AMOUNT')}
            className={`flex-1 cursor-pointer rounded-md border py-1 text-2xs font-semibold transition-colors ${
              tradeMode === 'AMOUNT'
                ? 'border-primary bg-primary-muted text-primary'
                : 'border-border-subtle bg-surface-subtle text-text-muted'
            }`}
          >
            Tutar ile İşlem (TRY)
          </button>
          <button
            type="button"
            onClick={() => setTradeMode('QUANTITY')}
            className={`flex-1 cursor-pointer rounded-md border py-1 text-2xs font-semibold transition-colors ${
              tradeMode === 'QUANTITY'
                ? 'border-primary bg-primary-muted text-primary'
                : 'border-border-subtle bg-surface-subtle text-text-muted'
            }`}
          >
            Adet ile İşlem (Lot)
          </button>
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div>
            <label htmlFor="trade-price" className="mb-1 block text-xs font-semibold text-text-secondary uppercase">
              Birim Fiyat (₺)
            </label>
            <input
              id="trade-price"
              type="number"
              inputMode="decimal"
              step="0.0001"
              placeholder="0.00"
              {...register('price')}
              className="w-full rounded-lg border border-border-card bg-surface-input px-3 py-2 text-sm text-text-main transition-colors focus:border-border-focus focus:outline-none focus-visible:ring-2 focus-visible:ring-primary"
            />
            {errors.price && (
              <p className="mt-1 text-2xs text-danger">{errors.price.message}</p>
            )}
          </div>

          <div>
            {tradeMode === 'AMOUNT' ? (
              <>
                <label htmlFor="trade-amount" className="mb-1 block text-xs font-semibold text-text-secondary uppercase">
                  Toplam Tutar (₺)
                </label>
                <input
                  id="trade-amount"
                  type="number"
                  inputMode="decimal"
                  step="0.01"
                  placeholder="0.00"
                  {...register('amount')}
                  className="w-full rounded-lg border border-border-card bg-surface-input px-3 py-2 text-sm text-text-main transition-colors focus:border-border-focus focus:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                />
              </>
            ) : (
              <>
                <label htmlFor="trade-qty" className="mb-1 block text-xs font-semibold text-text-secondary uppercase">
                  İşlem Adedi (Lot)
                </label>
                <input
                  id="trade-qty"
                  type="number"
                  inputMode="decimal"
                  step="1"
                  placeholder="1"
                  {...register('quantity')}
                  className="w-full rounded-lg border border-border-card bg-surface-input px-3 py-2 text-sm text-text-main transition-colors focus:border-border-focus focus:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                />
              </>
            )}
          </div>
        </div>

        {calculatedEstimate() && (
          <div className="rounded-md border border-border-subtle bg-surface-subtle p-2 text-center text-xs font-mono text-text-secondary">
            {calculatedEstimate()}
          </div>
        )}

        <Button
          type="submit"
          variant={action === 'BUY' ? 'success' : 'danger'}
          className="mt-4 w-full"
          isLoading={isSubmitting}
        >
          {action === 'BUY' ? 'Alış Emrini İlet' : 'Satış Emrini İlet'}
        </Button>
      </form>
    </Modal>
  );
}
