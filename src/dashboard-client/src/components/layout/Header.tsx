import React from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { LogOut, User, LogIn, Sparkles, Crown, Zap } from 'lucide-react';
import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { Button } from '../ui/Button';
import { LanguageToggle } from '../ui/LanguageToggle';
import { useModalStore } from '../../stores/useModalStore';
import { useAuthStore } from '../../stores/useAuthStore';
import { useLogout } from '../../hooks/useAuth';
import { useKillSwitch } from '../../hooks/useKillSwitch';
import { KillSwitchControl } from '../strategies/KillSwitchControl';
import { subscriptionApi } from '../../services/api';

export function Header() {
  const { t } = useTranslation('common');
  const location = useLocation();
  const navigate = useNavigate();
  const { activeModal, openModal } = useModalStore();
  const { isAuthenticated, user } = useAuthStore();
  const logoutMutation = useLogout();
  const { isTripped, toggleKillSwitch, isToggling } = useKillSwitch();

  const isAuthPage = location.pathname === '/login' || location.pathname === '/register';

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
    <header className="border-border-card bg-surface-card shadow-card mb-6 flex items-center justify-between rounded-xl border px-3 py-2.5 backdrop-blur-md transition-all sm:px-6 sm:py-3.5 md:mb-8">
      {/* 1. Brand Logo & Subscription Badge */}
      <div className="flex items-center gap-2 sm:gap-3">
        <Link
          to="/"
          className="font-heading from-text-main bg-gradient-to-br to-indigo-300 bg-clip-text text-xl font-bold tracking-tight text-transparent drop-shadow-[0_2px_10px_rgba(255,255,255,0.1)] sm:text-2xl"
        >
          Medici
        </Link>

        {isAuthenticated && !isAuthPage && (
          <button
            onClick={() => openModal('upgrade')}
            className={`text-2xs inline-flex cursor-pointer items-center gap-1 rounded-full border px-2 py-0.5 font-bold tracking-wider uppercase shadow-sm transition-all sm:px-2.5 sm:py-1 ${
              tier === 'admin'
                ? 'border-warning-border bg-warning-muted text-warning hover:bg-warning-subtle'
                : tier === 'pro'
                  ? 'border-primary/40 bg-primary-muted text-primary hover:bg-primary-subtle'
                  : 'border-success-border bg-success-muted text-success hover:bg-success-subtle'
            }`}
            title="Üyelik ve Plan Detayları"
            aria-label={t('common:aria.membershipPlan', 'Üyelik Planı')}
          >
            {tier === 'admin' ? (
              <>
                <Crown className="text-warning h-3 w-3" />
                <span className="hidden sm:inline">Admin</span>
              </>
            ) : tier === 'pro' ? (
              <>
                <Sparkles className="text-primary h-3 w-3" />
                <span>Pro</span>
              </>
            ) : (
              <>
                <Zap className="text-success h-3 w-3" />
                <span>Free</span>
              </>
            )}
          </button>
        )}
      </div>

      {/* 2. Desktop Navigation (Hidden on mobile; bottom tab bar handles mobile navigation) */}
      {!isAuthPage && (
        <nav
          className="hidden items-center gap-1.5 md:flex"
          aria-label={t('aria.mainNav', 'Ana Navigasyon')}
        >
          <Button
            variant={location.pathname === '/' ? 'primary' : 'secondary'}
            size="sm"
            onClick={() => navigate('/')}
          >
            📊 {t('nav.portfolio', 'Portföy')}
          </Button>
          <Button
            variant={location.pathname === '/backtest' ? 'primary' : 'secondary'}
            size="sm"
            onClick={() => navigate('/backtest')}
          >
            🧪 {t('nav.backtest', 'Backtest')}
          </Button>
          <Button
            variant={location.pathname === '/strategies' ? 'primary' : 'secondary'}
            size="sm"
            onClick={() => navigate('/strategies')}
          >
            🛡️ {t('nav.strategies', 'Stratejiler')}
          </Button>
        </nav>
      )}

      {/* 3. Right Actions: Safety Pill + Quick Actions + Language + User */}
      <div className="flex items-center gap-2">
        {!isAuthPage && (
          <KillSwitchControl
            variant="pill"
            isTripped={isTripped}
            onToggle={toggleKillSwitch}
            isLoading={isToggling}
          />
        )}

        <LanguageToggle />

        {!isAuthPage && (
          <>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => openModal('agent')}
              aria-haspopup="dialog"
              aria-expanded={activeModal === 'agent'}
              className="border-primary/40 text-primary hover:bg-primary-muted inline-flex items-center gap-1.5"
              aria-label={t('aria.agentTrigger', 'AI Asistanı Aç')}
              data-testid="agent-chat-trigger-btn"
            >
              <Sparkles className="h-4 w-4" />
              <span className="hidden sm:inline">{t('agent.title', 'AI Asistan')}</span>
            </Button>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => openModal('sync')}
              aria-haspopup="dialog"
              aria-expanded={activeModal === 'sync'}
              className="hidden xl:inline-flex"
            >
              🔄 İşCep Sync
            </Button>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => openModal('upgrade')}
              aria-haspopup="dialog"
              aria-expanded={activeModal === 'upgrade'}
              className="hidden lg:inline-flex"
            >
              💎 Planlar
            </Button>
            <Button
              variant="primary"
              size="sm"
              onClick={() => openModal('trade')}
              aria-haspopup="dialog"
              aria-expanded={activeModal === 'trade'}
              className="hidden sm:inline-flex"
            >
              + Quick Log Trade
            </Button>
          </>
        )}

        {isAuthenticated ? (
          <div className="border-border-card ml-1 flex items-center gap-1.5 border-l pl-2 sm:gap-2">
            <span className="border-border-subtle text-text-secondary bg-surface-subtle hidden items-center gap-1.5 rounded-lg border px-2 py-1 text-xs font-medium xl:inline-flex">
              <User className="text-primary h-3.5 w-3.5" />
              {user?.username || user?.email?.split('@')[0] || 'Kullanıcı'}
            </span>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => logoutMutation.mutate()}
              disabled={logoutMutation.isPending}
              className="text-danger hover:bg-danger-muted hover:text-danger min-h-[38px] min-w-[38px] p-2"
              aria-label={t('common:aria.logout', 'Çıkış Yap')}
            >
              <LogOut className="h-4 w-4" />
            </Button>
          </div>
        ) : (
          !isAuthPage && (
            <Button
              variant="secondary"
              size="sm"
              onClick={() => navigate('/login')}
              className="ml-1 gap-1.5"
            >
              <LogIn className="h-4 w-4" />
              <span className="hidden sm:inline">{t('nav.login', 'Giriş Yap')}</span>
            </Button>
          )
        )}
      </div>
    </header>
  );
}
