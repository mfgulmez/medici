import React from 'react';
import { Header } from './Header';
import { UpgradeModal } from '../modals/UpgradeModal';
import { useModalStore } from '../../stores/useModalStore';

export function Layout({ children }) {
  const { activeModal, closeModal } = useModalStore();

  return (
    <div className="max-w-[1600px] mx-auto py-6 px-8">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-4 focus:left-4 focus:z-[60] bg-[var(--color-primary)] text-white px-4 py-2 rounded-md shadow-lg"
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

