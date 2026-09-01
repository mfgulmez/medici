import React from 'react';
import { Header } from './Header';
import { UpgradeModal } from '../modals/UpgradeModal';
import { useModalStore } from '../../stores/useModalStore';

export interface LayoutProps {
  children: React.ReactNode;
}

export function Layout({ children }: LayoutProps) {
  const { activeModal, closeModal } = useModalStore();

  return (
    <div className="mx-auto max-w-[1600px] px-8 py-6">
      <a
        href="#main-content"
        className="sr-only rounded-md bg-[var(--color-primary)] px-4 py-2 text-white shadow-lg focus:not-sr-only focus:fixed focus:top-4 focus:left-4 focus:z-[60]"
      >
        Skip to main content
      </a>
      <Header />
      <main id="main-content">{children}</main>
      <UpgradeModal
        isOpen={activeModal === 'upgrade' || activeModal === 'subscription'}
        onClose={closeModal}
      />
    </div>
  );
}
