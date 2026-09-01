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

  const { data: subscription } = useQuery<{ tier?: string; is_active?: boolean }>({
    queryKey: ['subscriptionStatus'],
    queryFn: async () => {
      const res: any = await subscriptionApi.getStatus();
      return res as { tier?: string; is_active?: boolean };
    },
    enabled: Boolean(isAuthenticated),
    refetchInterval: 30000,
  });

  const tier = subscription?.tier || user?.tier || 'admin';

  return (
    <header className="border-card-border bg-card-bg shadow-card mb-8 flex items-center justify-between rounded-xl border px-6 py-4 backdrop-blur-md">
      <div className="logo flex items-center gap-3">
        <Link
          to="/"
          className="font-heading bg-gradient-to-br from-white to-indigo-300 bg-clip-text text-2xl font-bold tracking-tight text-transparent drop-shadow-[0_2px_10px_rgba(255,255,255,0.1)]"
        >
          Medici
        </Link>
        {isAuthenticated && (
          <button
            onClick={() => openModal('upgrade')}
            className={`hidden cursor-pointer items-center gap-1 rounded-full border px-2.5 py-1 text-[11px] font-bold tracking-wider uppercase shadow-sm transition-all sm:flex ${
              tier === 'admin'
                ? 'border-amber-500/40 bg-amber-500/15 text-amber-300 hover:bg-amber-500/25'
                : tier === 'pro'
                  ? 'border-indigo-500/40 bg-indigo-500/20 text-indigo-300 hover:bg-indigo-500/30'
                  : 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300 hover:bg-emerald-500/20'
            }`}
            title="Üyelik ve Plan Detayları"
          >
            {tier === 'admin' ? (
              <>
                <Crown className="h-3 w-3 text-amber-400" />
                <span>Admin</span>
              </>
            ) : tier === 'pro' ? (
              <>
                <Sparkles className="h-3 w-3 text-indigo-400" />
                <span>Pro Trader</span>
              </>
            ) : (
              <>
                <Zap className="h-3 w-3 text-emerald-400" />
                <span>Free Plan</span>
              </>
            )}
          </button>
        )}
      </div>

      <div className="flex items-center gap-2">
        {location.pathname !== '/backtest' &&
          location.pathname !== '/login' &&
          location.pathname !== '/register' && (
            <Button variant="secondary" onClick={() => navigate('/backtest')}>
              🧪 Quant Backtest
            </Button>
          )}
        {location.pathname === '/backtest' && (
          <Button variant="secondary" onClick={() => navigate('/')}>
            📊 Dashboard
          </Button>
        )}

        {location.pathname !== '/login' && location.pathname !== '/register' && (
          <>
            <Button
              variant="secondary"
              onClick={() => openModal('sync')}
              aria-haspopup="dialog"
              aria-expanded={activeModal === 'sync'}
            >
              🔄 İşCep Sync
            </Button>
            <Button
              variant="secondary"
              onClick={() => openModal('upgrade')}
              aria-haspopup="dialog"
              aria-expanded={activeModal === 'upgrade'}
            >
              💎 Planlar
            </Button>
            <Button
              variant="primary"
              onClick={() => openModal('trade')}
              aria-haspopup="dialog"
              aria-expanded={activeModal === 'trade'}
            >
              + Quick Log Trade
            </Button>
          </>
        )}

        {isAuthenticated ? (
          <div className="border-card-border ml-2 flex items-center gap-2 border-l pl-2">
            <span className="border-card-border text-text-secondary hidden items-center gap-1.5 rounded-lg border bg-slate-900/50 px-2.5 py-1.5 text-xs font-medium sm:inline-flex">
              <User className="text-primary h-3.5 w-3.5" />
              {user?.username || user?.email?.split('@')[0] || 'Kullanıcı'}
            </span>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => logoutMutation.mutate()}
              disabled={logoutMutation.isPending}
              className="text-red-400 hover:bg-red-500/10 hover:text-red-300"
              aria-label="Oturumu Kapat"
            >
              <LogOut className="h-4 w-4" />
            </Button>
          </div>
        ) : (
          location.pathname !== '/login' &&
          location.pathname !== '/register' && (
            <Button variant="secondary" onClick={() => navigate('/login')} className="ml-2 gap-1.5">
              <LogIn className="h-4 w-4" />
              Giriş Yap
            </Button>
          )
        )}
      </div>
    </header>
  );
}
