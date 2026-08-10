import React from 'react';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';

export function SignalDetailModal({ isOpen, onClose, signalData, onTrade }) {
  if (!signalData) return null;

  const isBuy = signalData.action === 'BUY';
  const colorVar = isBuy ? 'var(--color-success)' : 'var(--color-danger)';
  const bgClass = isBuy ? 'bg-[var(--color-success)]' : 'bg-[var(--color-danger)]';
  const textClass = isBuy ? 'text-[var(--color-success)]' : 'text-[var(--color-danger)]';
  const borderClass = isBuy ? 'border-[var(--color-success)]/20' : 'border-[var(--color-danger)]/20';
  const glowClass = isBuy ? 'shadow-[0_0_20px_rgba(8,153,129,0.15)]' : 'shadow-[0_0_20px_rgba(242,54,69,0.15)]';

  const details = signalData.details || {};
  const renderMetric = (label, value) => {
    if (value === undefined || value === null) return null;
    return (
      <div className="bg-white/5 border border-white/5 rounded p-2.5 flex flex-col justify-center items-start">
        <span className="text-[10px] text-[var(--color-text-muted)] uppercase tracking-widest font-semibold mb-1">{label}</span>
        <span className="text-sm font-mono font-medium text-[var(--color-text-main)]">{value}</span>
      </div>
    );
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Sinyal Detayı & Analiz">
      <div className="space-y-5">
        
        {/* Ana Sinyal Kartı */}
        <div className={`relative p-5 bg-[rgba(255,255,255,0.02)] border ${borderClass} rounded-xl overflow-hidden ${glowClass}`}>
          {/* Sol Neon Çizgi */}
          <div className={`absolute left-0 top-0 bottom-0 w-1 ${bgClass}`}></div>
          
          <div className="flex justify-between items-start mb-4">
            <div>
              <div className="flex items-center gap-3 mb-1">
                <h3 className="font-bold text-2xl tracking-tight text-white">
                  {signalData.asset_code || signalData.asset || 'BİLİNMEYEN'}
                </h3>
                {signalData.confidence && (
                  <span className="px-2 py-0.5 rounded bg-white/10 text-xs font-bold text-[var(--color-text-main)] border border-white/20 flex items-center gap-1">
                    <svg className="w-3.5 h-3.5 text-[var(--color-primary)]" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg>
                    Güven Skoru: %{signalData.confidence}
                  </span>
                )}
              </div>
              <p className="text-[11px] text-[var(--color-text-secondary)] font-medium uppercase tracking-wider">
                {new Date(signalData.created_at || Date.now()).toLocaleString('tr-TR')}
              </p>
            </div>
            
            <div className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md text-sm uppercase tracking-widest font-bold border ${textClass} ${borderClass} ${bgClass}/10`}>
              {isBuy ? (
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="3" d="M5 15l7-7 7 7"></path></svg>
              ) : (
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="3" d="M19 9l-7 7-7-7"></path></svg>
              )}
              {signalData.action}
            </div>
          </div>
          
          {/* Mesaj */}
          <div className="p-4 bg-black/20 rounded-lg border border-white/5 text-[13px] text-[var(--color-text-main)] leading-relaxed">
            {signalData.message || signalData.signal_type}
            
            {details.reasons && details.reasons.length > 0 && (details.reasons.length > 1 || details.reasons[0] !== signalData.message) && (
              <div className="mt-3 pt-3 border-t border-white/10">
                <span className="block text-[10px] text-[var(--color-text-muted)] uppercase tracking-widest font-semibold mb-2">Tetiklenme Nedenleri</span>
                <ul className="space-y-1">
                  {details.reasons.map((reason, idx) => (
                    <li key={idx} className="flex items-start gap-2 text-xs text-[var(--color-text-secondary)]">
                      <span className={`mt-0.5 ${textClass}`}>•</span>
                      {reason}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </div>
        
        {/* Metrikler (Profesyonel Veri Paneli) */}
        {Object.keys(details).length > 0 && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Sol Kolon: Sinyal Önerisi ve Trade Parametreleri */}
            <div className="bg-black/20 rounded-lg p-4 border border-white/5">
              <h4 className="text-[10px] font-bold text-[var(--color-primary)] uppercase tracking-widest mb-3 flex items-center gap-2">
                <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6"></path></svg>
                İşlem Parametreleri
              </h4>
              <div className="flex flex-col space-y-1">
                {details.suggested_amount !== undefined && (
                  <div className="flex justify-between items-center py-1.5 border-b border-white/5">
                    <span className="text-xs text-[var(--color-text-secondary)]">Önerilen Tutar</span>
                    <span className={`text-sm font-mono font-bold ${textClass}`}>{parseFloat(details.suggested_amount).toLocaleString('tr-TR', { style: 'currency', currency: 'TRY' })}</span>
                  </div>
                )}
                {details.suggested_qty !== undefined && (
                  <div className="flex justify-between items-center py-1.5 border-b border-white/5">
                    <span className="text-xs text-[var(--color-text-secondary)]">Önerilen Adet</span>
                    <span className="text-sm font-mono font-semibold text-[var(--color-text-main)]">{parseFloat(details.suggested_qty).toLocaleString('tr-TR', { maximumFractionDigits: 4 })}</span>
                  </div>
                )}
                {details.buy_valor_days !== undefined && (
                  <div className="flex justify-between items-center py-1.5 border-b border-white/5">
                    <span className="text-xs text-[var(--color-text-secondary)]">Alış Valörü</span>
                    <span className="text-xs font-mono font-semibold text-white bg-white/10 px-1.5 py-0.5 rounded">T+{details.buy_valor_days}</span>
                  </div>
                )}
                {details.sell_valor_days !== undefined && (
                  <div className="flex justify-between items-center py-1.5 border-b border-white/5">
                    <span className="text-xs text-[var(--color-text-secondary)]">Satış Valörü</span>
                    <span className="text-xs font-mono font-semibold text-white bg-white/10 px-1.5 py-0.5 rounded">T+{details.sell_valor_days}</span>
                  </div>
                )}
                {details.stopaj_rate !== undefined && (
                  <div className="flex justify-between items-center py-1.5 border-b border-white/5 border-b-transparent">
                    <span className="text-xs text-[var(--color-text-secondary)]">Stopaj Oranı</span>
                    <span className="text-sm font-mono text-[var(--color-text-main)]">%{parseFloat(details.stopaj_rate * 100).toFixed(1)}</span>
                  </div>
                )}
              </div>
            </div>

            {/* Sağ Kolon: Mevcut Portföy Durumu */}
            <div className="bg-black/20 rounded-lg p-4 border border-white/5">
              <h4 className="text-[10px] font-bold text-[var(--color-text-secondary)] uppercase tracking-widest mb-3 flex items-center gap-2">
                <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M3 10h18M7 15h1m4 0h1m-7 4h12a3 3 0 003-3V8a3 3 0 00-3-3H6a3 3 0 00-3 3v8a3 3 0 003 3z"></path></svg>
                Mevcut Pozisyon Durumu
              </h4>
              <div className="flex flex-col space-y-1">
                {details.holding_value !== undefined && (
                  <div className="flex justify-between items-center py-1.5 border-b border-white/5">
                    <span className="text-xs text-[var(--color-text-secondary)]">Portföydeki Tutar</span>
                    <span className="text-sm font-mono font-semibold text-[var(--color-text-main)]">{parseFloat(details.holding_value).toLocaleString('tr-TR', { style: 'currency', currency: 'TRY' })}</span>
                  </div>
                )}
                {details.holding_qty !== undefined && (
                  <div className="flex justify-between items-center py-1.5 border-b border-white/5">
                    <span className="text-xs text-[var(--color-text-secondary)]">Mevcut Adet</span>
                    <span className="text-sm font-mono text-[var(--color-text-main)]">{details.holding_qty}</span>
                  </div>
                )}
                {details.holding_weight !== undefined && (
                  <div className="flex justify-between items-center py-1.5 border-b border-white/5 border-b-transparent">
                    <span className="text-xs text-[var(--color-text-secondary)]">Portföy Ağırlığı</span>
                    <span className="text-sm font-mono text-[var(--color-text-main)]">%{parseFloat(details.holding_weight * 100).toFixed(2)}</span>
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
        
        {/* Aksiyon */}
        <div className="pt-2">
          <Button 
            variant={isBuy ? 'success' : 'danger'} 
            className="w-full py-4 text-base tracking-wider uppercase font-bold flex items-center justify-center gap-2 shadow-lg hover:brightness-110 transition-all" 
            onClick={() => { onClose(); onTrade(signalData.asset_code || signalData.asset, signalData.action, details.nav_price || details.current_price || signalData.current_price); }}
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 10V3L4 14h7v7l9-11h-7z"></path></svg>
            Piyasa Emri İle {isBuy ? 'Alım' : 'Satım'} Yap
          </Button>
        </div>
        
      </div>
    </Modal>
  );
}
