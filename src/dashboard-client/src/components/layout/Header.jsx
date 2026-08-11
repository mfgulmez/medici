import React from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { LogOut, User, LogIn } from 'lucide-react';
import { Button } from '../ui/Button';
import { useModalStore } from '../../stores/useModalStore';
import { useAuthStore } from '../../stores/useAuthStore';
import { useLogout } from '../../hooks/useAuth';

export function Header() {
  const location = useLocation();
  const navigate = useNavigate();
  const { activeModal, openModal } = useModalStore();
  const { isAuthenticated, user } = useAuthStore();
  const logoutMutation = useLogout();

  return (
    <header className="flex justify-between items-center mb-8 px-6 py-4 rounded-xl bg-[var(--color-card-bg)] backdrop-blur-md border border-[var(--color-card-border)] shadow-[var(--shadow-card)]">
      <div className="logo">
        <Link to="/" className="font-['Outfit'] text-2xl font-bold tracking-tight bg-gradient-to-br from-white to-indigo-300 bg-clip-text text-transparent drop-shadow-[0_2px_10px_rgba(255,255,255,0.1)]">
          Medici
        </Link>
      </div>
      
      <div className="flex gap-2 items-center">
        {location.pathname !== '/backtest' && location.pathname !== '/login' && location.pathname !== '/register' && (
          <Button variant="secondary" onClick={() => navigate('/backtest')}>🧪 Quant Backtest</Button>
        )}
        {location.pathname === '/backtest' && (
          <Button variant="secondary" onClick={() => navigate('/')}>📊 Dashboard</Button>
        )}
        
        {location.pathname !== '/login' && location.pathname !== '/register' && (
          <>
            <Button variant="secondary" onClick={() => openModal('sync')} aria-haspopup="dialog" aria-expanded={activeModal === 'sync'}>🔄 İşCep Sync</Button>
            <Button variant="primary" onClick={() => openModal('trade')} aria-haspopup="dialog" aria-expanded={activeModal === 'trade'}>+ Quick Log Trade</Button>
          </>
        )}

        {isAuthenticated ? (
          <div className="flex items-center gap-2 ml-2 pl-2 border-l border-[var(--color-card-border)]">
            <span className="hidden sm:inline flex items-center gap-1.5 text-xs text-[var(--color-text-secondary)] font-medium bg-slate-900/50 px-2.5 py-1.5 rounded-lg border border-[var(--color-card-border)]">
              <User className="w-3.5 h-3.5 text-[var(--color-primary)]" />
              {user?.name || user?.email?.split('@')[0] || 'Kullanıcı'}
            </span>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => logoutMutation.mutate()}
              disabled={logoutMutation.isPending}
              className="text-red-400 hover:text-red-300 hover:bg-red-500/10"
              aria-label="Oturumu Kapat"
            >
              <LogOut className="w-4 h-4" />
            </Button>
          </div>
        ) : (
          location.pathname !== '/login' && location.pathname !== '/register' && (
            <Button variant="secondary" onClick={() => navigate('/login')} className="ml-2 gap-1.5">
              <LogIn className="w-4 h-4" />
              Giriş Yap
            </Button>
          )
        )}
      </div>
    </header>
  );
}
