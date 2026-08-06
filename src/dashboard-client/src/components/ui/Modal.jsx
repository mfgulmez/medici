import React from 'react';
import * as Dialog from '@radix-ui/react-dialog';

export function Modal({ isOpen, onClose, title, children, maxWidth = 'max-w-md' }) {
  return (
    <Dialog.Root open={isOpen} onOpenChange={(open) => !open && onClose()}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm" />
        <Dialog.Content className={`fixed top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 z-50 w-full ${maxWidth} bg-[var(--color-bg-color)] border border-[var(--color-card-border)] rounded-2xl shadow-2xl p-6`}>
          <div className="flex justify-between items-center mb-6">
            <Dialog.Title className="text-xl font-['Outfit'] font-bold text-[var(--color-text-main)]">
              {title}
            </Dialog.Title>
            <Dialog.Close asChild>
              <button className="text-[var(--color-text-muted)] hover:text-white transition-colors" aria-label="Close">
                <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>
              </button>
            </Dialog.Close>
          </div>
          <div>
            {children}
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
