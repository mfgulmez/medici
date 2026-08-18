import React from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { LogOut, User, LogIn, Sparkles, Crown, Zap } from 'lucide-react';
import { useQuery } from '@tanstack/react-query';
import { Button } from '../ui/Button';
import { useModalStore } from '../../stores/useModalStore';
import { useAuthStore } from '../../stores/useAuthStore';
import { useLogout } from '../../hooks/useAuth';
import { subscriptionApi } from '../../services/api';

export function Header() {
  const location = useLocation();
  const navigate = useNavigate();
  const { activeModal, openModal } = useModalStore();
  const { isAuthenticated, user } = useAuthStore();
  const logoutMutation = useLogout();

  const { data: subscription } = useQuery({
    queryKey: ['subscriptionStatus'],
    queryFn: subscriptionApi.getStatus,
    enabled: Boolean(isAuthenticated),
    refetchInterval: 30000,
  });

  const tier = subscription?.tier || user?.tier || 'admin';

  return (
    <header className="flex justify-between items-center mb-8 px-6 py-4 rounded-xl bg-[var(--color-card-bg)] backdrop-blur-md border border-[var(--color-card-border)] shadow-[var(--shadow-card)]">
      <div className="logo flex items-center gap-3">
        <Link to="/" className="font-['Outfit'] text-2xl font-bold tracking-tight bg-gradient-to-br from-white to-indigo-300 bg-clip-text text-transparent drop-shadow-[0_2px_10px_rgba(255,255,255,0.1)]">
          Medici
        </Link>
        {isAuthenticated && (
          <button
            onClick={() => openModal('upgrade')}
            className={`hidden sm:flex items-center gap-1 text-[11px] font-bold uppercase tracking-wider px-2.5 py-1 rounded-full border transition-all cursor-pointer shadow-sm ${
              tier === 'admin'
                ? 'bg-amber-500/15 border-amber-500/40 text-amber-300 hover:bg-amber-500/25'
                : tier === 'pro'
                ? 'bg-indigo-500/20 border-indigo-500/40 text-indigo-300 hover:bg-indigo-500/30'
                : 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300 hover:bg-emerald-500/20'
            }`}
            title="Üyelik ve Plan Detayları"
          >
            {tier === 'admin' ? (
              <>
                <Crown className="w-3 h-3 text-amber-400" />
                <span>Admin</span>
              </>
            ) : tier === 'pro' ? (
              <>
                <Sparkles className="w-3 h-3 text-indigo-400" />
                <span>Pro Trader</span>
              </>
            ) : (
              <>
                <Zap className="w-3 h-3 text-emerald-400" />
                <span>Free Plan</span>
              </>
            )}
          </button>
        )}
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
            <Button variant="secondary" onClick={() => openModal('upgrade')} aria-haspopup="dialog" aria-expanded={activeModal === 'upgrade'}>💎 Planlar</Button>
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

