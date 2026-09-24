import React from 'react';
import { Header } from './Header';
import { BottomTabBar } from '../ui/BottomTabBar';
import { UpgradeModal } from '../modals/UpgradeModal';
import { AgentChatDrawer } from '../agent/AgentChatDrawer';
import { useModalStore } from '../../stores/useModalStore';

export interface LayoutProps {
  children: React.ReactNode;
}

export function Layout({ children }: LayoutProps) {
  const { activeModal, modalData, closeModal, openModal } = useModalStore();

  return (
    <div className="mx-auto max-w-[1600px] px-4 py-4 pb-24 sm:px-6 sm:py-6 md:pb-6 lg:px-8">
      <a
        href="#main-content"
        className="bg-primary sr-only rounded-md px-4 py-2 text-white shadow-lg focus:not-sr-only focus:fixed focus:top-4 focus:left-4 focus:z-[60]"
      >
        Skip to main content
      </a>
      <Header />
      <main id="main-content">{children}</main>
      <BottomTabBar onQuickTradeClick={() => openModal('trade')} />
      <UpgradeModal
        isOpen={activeModal === 'upgrade' || activeModal === 'subscription'}
        onClose={closeModal}
      />
      <AgentChatDrawer
        isOpen={activeModal === 'agent'}
        onClose={closeModal}
        contextTicker={modalData?.contextTicker}
        initialPrompt={modalData?.initialPrompt}
      />
    </div>
  );
}
