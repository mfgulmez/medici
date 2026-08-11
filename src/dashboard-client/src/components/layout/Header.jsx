import React from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Button } from '../ui/Button';
import { useModalStore } from '../../stores/useModalStore';

export function Header() {
  const location = useLocation();
  const navigate = useNavigate();
  const { activeModal, openModal } = useModalStore();

  return (
    <header className="flex justify-between items-center mb-8 px-6 py-4 rounded-xl bg-[var(--color-card-bg)] backdrop-blur-md border border-[var(--color-card-border)] shadow-[var(--shadow-card)]">
      <div className="logo">
        <Link to="/" className="font-['Outfit'] text-2xl font-bold tracking-tight bg-gradient-to-br from-white to-indigo-300 bg-clip-text text-transparent drop-shadow-[0_2px_10px_rgba(255,255,255,0.1)]">
          Medici
        </Link>
      </div>
      
      <div className="flex gap-2 items-center">
        {location.pathname !== '/backtest' && (
          <Button variant="secondary" onClick={() => navigate('/backtest')}>🧪 Quant Backtest</Button>
        )}
        {location.pathname === '/backtest' && (
          <Button variant="secondary" onClick={() => navigate('/')}>📊 Dashboard</Button>
        )}
        
        <Button variant="secondary" onClick={() => openModal('sync')} aria-haspopup="dialog" aria-expanded={activeModal === 'sync'}>🔄 İşCep Sync</Button>
        <Button variant="primary" onClick={() => openModal('trade')} aria-haspopup="dialog" aria-expanded={activeModal === 'trade'}>+ Quick Log Trade</Button>
      </div>
    </header>
  );
}
