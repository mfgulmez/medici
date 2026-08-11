import React, { useState, useEffect } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
import api from '../../services/api';

export function TradeModal({ isOpen, onClose, initialData = null }) {
  const queryClient = useQueryClient();
  const [tradeMode, setTradeMode] = useState('AMOUNT');
  const [assetCode, setAssetCode] = useState('');
  const [action, setAction] = useState('BUY');
  const [price, setPrice] = useState('');
  const [amount, setAmount] = useState('');
  const [quantity, setQuantity] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Sinyallerden veya tablolardan gelen hazır veriyi form alanlarına doldur
  useEffect(() => {
    if (isOpen) {
      if (initialData) {
        setAssetCode(initialData.asset || '');
        setAction(initialData.action || 'BUY');
        setPrice(initialData.price || '');
        
        if (initialData.amount) {
          setAmount(initialData.amount);
          setTradeMode('AMOUNT');
        } else {
          setAmount('');
        }
        
        if (initialData.qty) {
          setQuantity(initialData.qty);
          if (!initialData.amount) {
            setTradeMode('QUANTITY');
          }
        } else {
          setQuantity('');
        }
      }
    } else {
      // Kapanırken temizle
      setAssetCode('');
      setAction('BUY');
      setPrice('');
      setAmount('');
      setQuantity('');
    }
  }, [isOpen, initialData]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!assetCode) return;
    setIsSubmitting(true);
    try {
      const calculatedQty = tradeMode === 'QUANTITY' ? quantity : (amount && price ? (parseFloat(amount) / parseFloat(price)).toString() : (amount || '1'));
      const calculatedPrice = price || '1.0';
      await api.post('/trades', {
        asset_code: assetCode.toUpperCase(),
        asset_type: 'EQUITY',
        action: action,
        quantity: calculatedQty || '1',
        price: calculatedPrice || '1.0',
        notes: `Manual web trade (${tradeMode})`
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
          <label htmlFor="trade-asset" className="block text-sm font-medium text-[var(--color-text-secondary)] mb-1">Varlık (Hisse / Fon Kodu)</label>
          <input 
            id="trade-asset"
            type="text" 
            value={assetCode}
            onChange={(e) => setAssetCode(e.target.value.toUpperCase())}
            placeholder="Örn: THYAO, IPB"
            className="w-full bg-[rgba(0,0,0,0.25)] border border-[rgba(255,255,255,0.06)] rounded-lg px-3 py-2 text-white font-bold tracking-widest uppercase focus:outline-none focus:border-[var(--color-primary)]"
            required
          />
        </div>

        <div>
          <label htmlFor="trade-action" className="block text-sm font-medium text-[var(--color-text-secondary)] mb-1">İşlem Yönü</label>
          <select 
            id="trade-action"
            value={action}
            onChange={(e) => setAction(e.target.value)}
            className={`w-full bg-[rgba(0,0,0,0.25)] border border-[rgba(255,255,255,0.06)] rounded-lg px-3 py-2 font-bold focus:outline-none focus:border-[var(--color-primary)] ${action === 'BUY' ? 'text-[var(--color-success)]' : 'text-[var(--color-danger)]'}`}
            required
          >
            <option value="BUY">Alış (BUY)</option>
            <option value="SELL">Satış (SELL)</option>
          </select>
        </div>

        <div>
          <label htmlFor="trade-price" className="block text-sm font-medium text-[var(--color-text-secondary)] mb-1">İşlem Fiyatı (Piyasa Emri)</label>
          <input 
            id="trade-price"
            type="text" 
            value={price ? `${price} TRY (Anlık)` : 'Fiyat Belirsiz (Piyasa)'}
            readOnly
            className="w-full bg-[rgba(0,0,0,0.5)] border border-[rgba(255,255,255,0.02)] rounded-lg px-3 py-2 text-[var(--color-text-muted)] font-mono focus:outline-none cursor-not-allowed select-none"
          />
        </div>

        <div className="flex bg-[rgba(0,0,0,0.25)] rounded-lg p-1 border border-[rgba(255,255,255,0.06)]">
          <button 
            type="button"
            className={`flex-1 py-1.5 text-sm font-medium rounded-md transition-colors ${tradeMode === 'AMOUNT' ? 'bg-[var(--color-primary)] text-white' : 'text-[var(--color-text-muted)] hover:text-white'}`}
            onClick={() => setTradeMode('AMOUNT')}
          >
            Tutar (TRY)
          </button>
          <button 
            type="button"
            className={`flex-1 py-1.5 text-sm font-medium rounded-md transition-colors ${tradeMode === 'QUANTITY' ? 'bg-[var(--color-primary)] text-white' : 'text-[var(--color-text-muted)] hover:text-white'}`}
            onClick={() => setTradeMode('QUANTITY')}
          >
            Adet
          </button>
        </div>

        {tradeMode === 'AMOUNT' ? (
          <div>
            <label htmlFor="trade-amount" className="block text-sm font-medium text-[var(--color-text-secondary)] mb-1">Toplam İşlem Tutarı (TRY)</label>
            <input 
              id="trade-amount"
              type="number" 
              inputMode="decimal"
              step="0.01"
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
              placeholder="Örn: 10000.50"
              className="w-full bg-[rgba(0,0,0,0.25)] border border-[rgba(255,255,255,0.06)] rounded-lg px-3 py-2 text-white font-mono focus:outline-none focus:border-[var(--color-primary)]"
            />
          </div>
        ) : (
          <div>
            <label htmlFor="trade-quantity" className="block text-sm font-medium text-[var(--color-text-secondary)] mb-1">İşlem Adedi (Lot)</label>
            <input 
              id="trade-quantity"
              type="number" 
              inputMode="decimal"
              step="0.0001"
              value={quantity}
              onChange={(e) => setQuantity(e.target.value)}
              placeholder="Örn: 15.5"
              className="w-full bg-[rgba(0,0,0,0.25)] border border-[rgba(255,255,255,0.06)] rounded-lg px-3 py-2 text-white font-mono focus:outline-none focus:border-[var(--color-primary)]"
            />
          </div>
        )}

        <Button type="submit" variant={action === 'BUY' ? 'success' : 'danger'} disabled={isSubmitting} className="w-full mt-4 flex items-center justify-center gap-2">
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 6v6m0 0v6m0-6h6m-6 0H6"></path></svg>
          {isSubmitting ? 'İletiliyor...' : 'Emri İlet'}
        </Button>
      </form>
    </Modal>
  );
}
