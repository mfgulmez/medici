import React from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { PieChart, Zap, Plus, FlaskConical, Shield } from 'lucide-react';

export interface BottomTabBarProps {
  onQuickTradeClick: () => void;
}

/**
 * 5-Tab Persistent Mobile Bottom Navigation Bar with Center Action FAB.
 * Compliant with ADR 0026 & WCAG 2.5.5 touch target size standards.
 */
export function BottomTabBar({ onQuickTradeClick }: BottomTabBarProps) {
  const { t } = useTranslation(['common', 'strategies']);
  const location = useLocation();
  const navigate = useNavigate();

  const isAuthPage = location.pathname === '/login' || location.pathname === '/register';
  if (isAuthPage) return null;

  const tabs = [
    {
      id: 'dashboard',
      label: t('common:nav.portfolio', 'Portföy'),
      icon: PieChart,
      path: '/',
      isActive: location.pathname === '/',
    },
    {
      id: 'signals',
      label: t('common:nav.signals', 'Sinyaller'),
      icon: Zap,
      onClick: () => {
        if (location.pathname !== '/') {
          navigate('/');
        }
        setTimeout(() => {
          const el = document.querySelector('[data-widget="signals"]');
          el?.scrollIntoView({ behavior: 'smooth' });
        }, 100);
      },
      isActive: false,
    },
    {
      id: 'backtest',
      label: t('common:nav.backtest', 'Backtest'),
      icon: FlaskConical,
      path: '/backtest',
      isActive: location.pathname === '/backtest',
    },
    {
      id: 'strategies',
      label: t('common:nav.strategies', 'Strateji'),
      icon: Shield,
      path: '/strategies',
      isActive: location.pathname === '/strategies',
    },
  ];

  return (
    <nav
      aria-label={t('common:aria.bottomTabs', 'Mobil Alt Navigasyon')}
      className="border-border-card bg-surface-card/95 pb-safe fixed right-0 bottom-0 left-0 z-40 block border-t shadow-[0_-4px_20px_rgba(0,0,0,0.3)] backdrop-blur-xl md:hidden"
    >
      <div className="relative mx-auto flex h-16 max-w-md items-center justify-around px-2">
        {/* Tab 1: Portföy */}
        <button
          onClick={() => navigate(tabs[0].path!)}
          className={`flex min-h-[44px] min-w-[44px] flex-1 flex-col items-center justify-center gap-1 transition-colors ${
            tabs[0].isActive ? 'text-primary font-semibold' : 'text-text-muted hover:text-text-main'
          }`}
          aria-label={tabs[0].label}
        >
          <PieChart className="h-5 w-5" />
          <span className="text-2xs">{tabs[0].label}</span>
        </button>

        {/* Tab 2: Sinyaller */}
        <button
          onClick={tabs[1].onClick}
          className="text-text-muted hover:text-text-main flex min-h-[44px] min-w-[44px] flex-1 flex-col items-center justify-center gap-1 transition-colors"
          aria-label={tabs[1].label}
        >
          <Zap className="h-5 w-5" />
          <span className="text-2xs">{tabs[1].label}</span>
        </button>

        {/* Center Floating Action Button (FAB): Hızlı İşlem */}
        <div className="relative -top-5 flex flex-1 items-center justify-center">
          <button
            onClick={onQuickTradeClick}
            className="from-primary to-accent-purple shadow-glow-primary focus-visible:ring-primary flex h-14 w-14 items-center justify-center rounded-full bg-gradient-to-tr text-white transition-all duration-200 hover:scale-105 focus-visible:ring-2 focus-visible:outline-none active:scale-95"
            aria-label={t(
              'common:aria.quickActionFAB',
              'Hızlı İşlem — Hızlı Emir İletimi (Quick Log Trade)'
            )}
            data-testid="bottom-tab-fab"
          >
            <Plus className="h-7 w-7 stroke-[2.5]" />
          </button>
        </div>

        {/* Tab 3: Backtest */}
        <button
          onClick={() => navigate(tabs[2].path!)}
          className={`flex min-h-[44px] min-w-[44px] flex-1 flex-col items-center justify-center gap-1 transition-colors ${
            tabs[2].isActive ? 'text-primary font-semibold' : 'text-text-muted hover:text-text-main'
          }`}
          aria-label={tabs[2].label}
        >
          <FlaskConical className="h-5 w-5" />
          <span className="text-2xs">{tabs[2].label}</span>
        </button>

        {/* Tab 4: Strateji & Risk */}
        <button
          onClick={() => navigate(tabs[3].path!)}
          className={`flex min-h-[44px] min-w-[44px] flex-1 flex-col items-center justify-center gap-1 transition-colors ${
            tabs[3].isActive ? 'text-primary font-semibold' : 'text-text-muted hover:text-text-main'
          }`}
          aria-label={tabs[3].label}
        >
          <Shield className="h-5 w-5" />
          <span className="text-2xs">{tabs[3].label}</span>
        </button>
      </div>
    </nav>
  );
}
