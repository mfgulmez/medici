import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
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
  const { t, i18n } = useTranslation(['modals', 'common']);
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
      const actionLabel =
        values.action === 'BUY' ? t('common:buy', 'Alış') : t('common:sell', 'Satış');
      toast.success(
        t('trade.orderSuccess', '{{asset}} için {{action}} emri iletildi.', {
          asset: values.assetCode.toUpperCase(),
          action: actionLabel,
        })
      );
      onClose();
    } catch (err: any) {
      console.error('Trade submit error:', err);
      toast.error(
        t('trade.orderFailed', 'Emir iletimi başarısız: {{error}}', {
          error: err?.response?.data?.detail || err.message,
        })
      );
    }
  };

  const calculatedEstimate = () => {
    if (tradeMode === 'AMOUNT' && watchedAmount && watchedPrice) {
      const qty = Number(watchedAmount) / Number(watchedPrice);
      return t('trade.estQty', 'Tahmini Adet: ~{{qty}}', { qty: qty.toFixed(2) });
    }
    if (tradeMode === 'QUANTITY' && watchedQuantity && watchedPrice) {
      const total = Number(watchedQuantity) * Number(watchedPrice);
      return t('trade.estAmount', 'Tahmini Tutar: ~₺{{amount}}', {
        amount: total.toLocaleString(i18n.language === 'en' ? 'en-US' : 'tr-TR', {
          minimumFractionDigits: 2,
        }),
      });
    }
    return null;
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title={t('trade.title', 'Hızlı İşlem (Emir İletimi)')}>
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
        <div>
          <label
            htmlFor="trade-asset"
            className="text-text-secondary mb-1 block text-xs font-semibold uppercase"
          >
            {t('trade.assetLabel', 'Varlık (Hisse / Fon Kodu)')}
          </label>
          <input
            id="trade-asset"
            type="text"
            placeholder={t('trade.assetPlaceholder', 'örn: THYAO, TI2, USD')}
            {...register('assetCode')}
            className="border-border-card bg-surface-input text-text-main focus:border-border-focus focus-visible:ring-primary w-full rounded-lg border px-3 py-2 text-sm uppercase transition-colors focus:outline-none focus-visible:ring-2"
          />
          {errors.assetCode && (
            <p className="text-2xs text-danger mt-1">{errors.assetCode.message}</p>
          )}
        </div>

        <div className="border-border-card bg-surface-input flex rounded-lg border p-1">
          <button
            type="button"
            className={`flex-1 cursor-pointer rounded-md py-1.5 text-xs font-bold uppercase transition-colors ${
              action === 'BUY'
                ? 'bg-success shadow-glow-success text-white'
                : 'text-text-muted hover:text-text-main'
            }`}
            onClick={() => setValue('action', 'BUY')}
          >
            {t('trade.buyOrder', 'Alış Emri')}
          </button>
          <button
            type="button"
            className={`flex-1 cursor-pointer rounded-md py-1.5 text-xs font-bold uppercase transition-colors ${
              action === 'SELL'
                ? 'bg-danger shadow-glow-danger text-white'
                : 'text-text-muted hover:text-text-main'
            }`}
            onClick={() => setValue('action', 'SELL')}
          >
            {t('trade.sellOrder', 'Satış Emri')}
          </button>
        </div>

        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => setTradeMode('AMOUNT')}
            className={`text-2xs flex-1 cursor-pointer rounded-md border py-1 font-semibold transition-colors ${
              tradeMode === 'AMOUNT'
                ? 'border-primary bg-primary-muted text-primary'
                : 'border-border-subtle bg-surface-subtle text-text-muted'
            }`}
          >
            {t('trade.modeAmount', 'Tutar ile İşlem (TRY)')}
          </button>
          <button
            type="button"
            onClick={() => setTradeMode('QUANTITY')}
            className={`text-2xs flex-1 cursor-pointer rounded-md border py-1 font-semibold transition-colors ${
              tradeMode === 'QUANTITY'
                ? 'border-primary bg-primary-muted text-primary'
                : 'border-border-subtle bg-surface-subtle text-text-muted'
            }`}
          >
            {t('trade.modeQuantity', 'Adet ile İşlem (Lot)')}
          </button>
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div>
            <label
              htmlFor="trade-price"
              className="text-text-secondary mb-1 block text-xs font-semibold uppercase"
            >
              {t('trade.unitPrice', 'Birim Fiyat (₺)')}
            </label>
            <input
              id="trade-price"
              type="number"
              inputMode="decimal"
              step="0.0001"
              placeholder="0.00"
              {...register('price')}
              className="border-border-card bg-surface-input text-text-main focus:border-border-focus focus-visible:ring-primary w-full rounded-lg border px-3 py-2 text-sm transition-colors focus:outline-none focus-visible:ring-2"
            />
            {errors.price && <p className="text-2xs text-danger mt-1">{errors.price.message}</p>}
          </div>

          <div>
            {tradeMode === 'AMOUNT' ? (
              <>
                <label
                  htmlFor="trade-amount"
                  className="text-text-secondary mb-1 block text-xs font-semibold uppercase"
                >
                  {t('trade.totalAmount', 'Toplam Tutar (₺)')}
                </label>
                <input
                  id="trade-amount"
                  type="number"
                  inputMode="decimal"
                  step="0.01"
                  placeholder="0.00"
                  {...register('amount')}
                  className="border-border-card bg-surface-input text-text-main focus:border-border-focus focus-visible:ring-primary w-full rounded-lg border px-3 py-2 text-sm transition-colors focus:outline-none focus-visible:ring-2"
                />
              </>
            ) : (
              <>
                <label
                  htmlFor="trade-qty"
                  className="text-text-secondary mb-1 block text-xs font-semibold uppercase"
                >
                  {t('trade.tradeQty', 'İşlem Adedi (Lot)')}
                </label>
                <input
                  id="trade-qty"
                  type="number"
                  inputMode="decimal"
                  step="1"
                  placeholder="1"
                  {...register('quantity')}
                  className="border-border-card bg-surface-input text-text-main focus:border-border-focus focus-visible:ring-primary w-full rounded-lg border px-3 py-2 text-sm transition-colors focus:outline-none focus-visible:ring-2"
                />
              </>
            )}
          </div>
        </div>

        {calculatedEstimate() && (
          <div className="border-border-subtle bg-surface-subtle text-text-secondary rounded-md border p-2 text-center font-mono text-xs">
            {calculatedEstimate()}
          </div>
        )}

        <Button
          type="submit"
          variant={action === 'BUY' ? 'success' : 'danger'}
          className="mt-4 w-full"
          isLoading={isSubmitting}
        >
          {action === 'BUY'
            ? t('trade.submitBuy', 'Alış Emrini İlet')
            : t('trade.submitSell', 'Satış Emrini İlet')}
        </Button>
      </form>
    </Modal>
  );
}
