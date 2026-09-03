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
    <header className="border-border-card bg-surface-card shadow-card mb-8 flex items-center justify-between rounded-xl border px-6 py-4 backdrop-blur-md">
      <div className="logo flex items-center gap-3">
        <Link
          to="/"
          className="font-heading bg-gradient-to-br from-text-main to-indigo-300 bg-clip-text text-2xl font-bold tracking-tight text-transparent drop-shadow-[0_2px_10px_rgba(255,255,255,0.1)]"
        >
          Medici
        </Link>
        {isAuthenticated && (
          <button
            onClick={() => openModal('upgrade')}
            className={`hidden cursor-pointer items-center gap-1 rounded-full border px-2.5 py-1 text-2xs font-bold tracking-wider uppercase shadow-sm transition-all sm:flex ${
              tier === 'admin'
                ? 'border-warning-border bg-warning-muted text-warning hover:bg-warning-subtle'
                : tier === 'pro'
                  ? 'border-primary/40 bg-primary-muted text-primary hover:bg-primary-subtle'
                  : 'border-success-border bg-success-muted text-success hover:bg-success-subtle'
            }`}
            title="Üyelik ve Plan Detayları"
          >
            {tier === 'admin' ? (
              <>
                <Crown className="h-3 w-3 text-warning" />
                <span>Admin</span>
              </>
            ) : tier === 'pro' ? (
              <>
                <Sparkles className="h-3 w-3 text-primary" />
                <span>Pro Trader</span>
              </>
            ) : (
              <>
                <Zap className="h-3 w-3 text-success" />
                <span>Free Plan</span>
              </>
            )}
          </button>
        )}
      </div>

      <div className="flex items-center gap-2">
        <Button
          variant={location.pathname === '/' ? 'primary' : 'secondary'}
          onClick={() => navigate('/')}
        >
          📊 Dashboard
        </Button>
        <Button
          variant={location.pathname === '/backtest' ? 'primary' : 'secondary'}
          onClick={() => navigate('/backtest')}
        >
          🧪 Backtest
        </Button>
        <Button
          variant={location.pathname === '/strategies' ? 'primary' : 'secondary'}
          onClick={() => navigate('/strategies')}
        >
          🛡️ Strateji & Risk
        </Button>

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
          <div className="border-border-card ml-2 flex items-center gap-2 border-l pl-2">
            <span className="border-border-subtle text-text-secondary hidden items-center gap-1.5 rounded-lg border bg-surface-subtle px-2.5 py-1.5 text-xs font-medium sm:inline-flex">
              <User className="text-primary h-3.5 w-3.5" />
              {user?.username || user?.email?.split('@')[0] || 'Kullanıcı'}
            </span>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => logoutMutation.mutate()}
              disabled={logoutMutation.isPending}
              className="text-danger hover:bg-danger-muted hover:text-danger"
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
