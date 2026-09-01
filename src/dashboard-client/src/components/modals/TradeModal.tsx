import React, { useState, useEffect } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
import api from '../../services/api';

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
  const [assetCode, setAssetCode] = useState('');
  const [action, setAction] = useState<'BUY' | 'SELL'>('BUY');
  const [price, setPrice] = useState('');
  const [amount, setAmount] = useState('');
  const [quantity, setQuantity] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    if (isOpen) {
      if (initialData) {
        setAssetCode(initialData.asset || '');
        setAction(initialData.action || 'BUY');
        setPrice(String(initialData.price || ''));

        if (initialData.amount) {
          setAmount(String(initialData.amount));
          setTradeMode('AMOUNT');
        } else {
          setAmount('');
        }

        if (initialData.qty) {
          setQuantity(String(initialData.qty));
          if (!initialData.amount) {
            setTradeMode('QUANTITY');
          }
        } else {
          setQuantity('');
        }
      }
    } else {
      setAssetCode('');
      setAction('BUY');
      setPrice('');
      setAmount('');
      setQuantity('');
    }
  }, [isOpen, initialData]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!assetCode) return;
    setIsSubmitting(true);
    try {
      const calculatedQty =
        tradeMode === 'QUANTITY'
          ? quantity
          : amount && price
            ? (parseFloat(amount) / parseFloat(price)).toString()
            : amount || '1';
      const calculatedPrice = price || '1.0';
      await api.post('/trades', {
        asset_code: assetCode.toUpperCase(),
        asset_type: 'EQUITY',
        action: action,
        quantity: calculatedQty || '1',
        price: calculatedPrice || '1.0',
        notes: `Manual web trade (${tradeMode})`,
      });
      queryClient.invalidateQueries({ queryKey: ['portfolio'] });
      queryClient.invalidateQueries({ queryKey: ['trades'] });
      onClose();
    } catch (err) {
      console.error('Trade submit error:', err);
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Hızlı İşlem (Emir İletimi)">
      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label
            htmlFor="trade-asset"
            className="text-text-secondary mb-1 block text-sm font-medium"
          >
            Varlık (Hisse / Fon Kodu)
          </label>
          <input
            id="trade-asset"
            type="text"
            value={assetCode}
            onChange={(e) => setAssetCode(e.target.value.toUpperCase())}
            placeholder="Örn: THYAO, IPB"
            className="focus:border-primary w-full rounded-lg border border-[rgba(255,255,255,0.06)] bg-[rgba(0,0,0,0.25)] px-3 py-2 font-bold tracking-widest text-white uppercase focus:outline-none"
            required
          />
        </div>

        <div>
          <label
            htmlFor="trade-action"
            className="text-text-secondary mb-1 block text-sm font-medium"
          >
            İşlem Yönü
          </label>
          <select
            id="trade-action"
            value={action}
            onChange={(e) => setAction(e.target.value as 'BUY' | 'SELL')}
            className={`focus:border-primary w-full rounded-lg border border-[rgba(255,255,255,0.06)] bg-[rgba(0,0,0,0.25)] px-3 py-2 font-bold focus:outline-none ${action === 'BUY' ? 'text-success' : 'text-danger'}`}
            required
          >
            <option value="BUY">Alış (BUY)</option>
            <option value="SELL">Satış (SELL)</option>
          </select>
        </div>

        <div>
          <label
            htmlFor="trade-price"
            className="text-text-secondary mb-1 block text-sm font-medium"
          >
            İşlem Fiyatı (Piyasa Emri)
          </label>
          <input
            id="trade-price"
            type="text"
            value={price ? `${price} TRY (Anlık)` : 'Fiyat Belirsiz (Piyasa)'}
            readOnly
            className="text-text-muted w-full cursor-not-allowed rounded-lg border border-[rgba(255,255,255,0.02)] bg-[rgba(0,0,0,0.5)] px-3 py-2 font-mono select-none focus:outline-none"
          />
        </div>

        <div className="flex rounded-lg border border-[rgba(255,255,255,0.06)] bg-[rgba(0,0,0,0.25)] p-1">
          <button
            type="button"
            className={`flex-1 rounded-md py-1.5 text-sm font-medium transition-colors ${tradeMode === 'AMOUNT' ? 'bg-primary text-white' : 'text-text-muted hover:text-white'}`}
            onClick={() => setTradeMode('AMOUNT')}
          >
            Tutar (TRY)
          </button>
          <button
            type="button"
            className={`flex-1 rounded-md py-1.5 text-sm font-medium transition-colors ${tradeMode === 'QUANTITY' ? 'bg-primary text-white' : 'text-text-muted hover:text-white'}`}
            onClick={() => setTradeMode('QUANTITY')}
          >
            Adet
          </button>
        </div>

        {tradeMode === 'AMOUNT' ? (
          <div>
            <label
              htmlFor="trade-amount"
              className="text-text-secondary mb-1 block text-sm font-medium"
            >
              Toplam İşlem Tutarı (TRY)
            </label>
            <input
              id="trade-amount"
              type="number"
              inputMode="decimal"
              step="0.01"
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
              placeholder="Örn: 10000.50"
              className="focus:border-primary w-full rounded-lg border border-[rgba(255,255,255,0.06)] bg-[rgba(0,0,0,0.25)] px-3 py-2 font-mono text-white focus:outline-none"
            />
          </div>
        ) : (
          <div>
            <label
              htmlFor="trade-quantity"
              className="text-text-secondary mb-1 block text-sm font-medium"
            >
              İşlem Adedi (Lot)
            </label>
            <input
              id="trade-quantity"
              type="number"
              inputMode="decimal"
              step="0.0001"
              value={quantity}
              onChange={(e) => setQuantity(e.target.value)}
              placeholder="Örn: 15.5"
              className="focus:border-primary w-full rounded-lg border border-[rgba(255,255,255,0.06)] bg-[rgba(0,0,0,0.25)] px-3 py-2 font-mono text-white focus:outline-none"
            />
          </div>
        )}

        <Button
          type="submit"
          variant={action === 'BUY' ? 'success' : 'danger'}
          disabled={isSubmitting}
          className="mt-4 flex w-full items-center justify-center gap-2"
        >
          <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth="2"
              d="M12 6v6m0 0v6m0-6h6m-6 0H6"
            ></path>
          </svg>
          {isSubmitting ? 'İletiliyor...' : 'Emri İlet'}
        </Button>
      </form>
    </Modal>
  );
}
