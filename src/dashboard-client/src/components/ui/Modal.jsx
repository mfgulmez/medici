import React from 'react';
import * as Dialog from '@radix-ui/react-dialog';

export function Modal({ isOpen, onClose, title, children, maxWidth = 'max-w-xl' }) {
  return (
    <Dialog.Root open={isOpen} onOpenChange={(open) => !open && onClose()}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm animate-in fade-in duration-200" />
        <div className="fixed inset-0 z-50 flex items-center justify-center p-2 sm:p-4 overflow-hidden pointer-events-none">
          <Dialog.Content className={`pointer-events-auto relative w-full ${maxWidth} max-h-[92vh] flex flex-col bg-[var(--color-bg-color)] border border-[var(--color-card-border)] rounded-2xl shadow-2xl p-4 sm:p-5 overflow-hidden animate-in zoom-in-95 duration-200`}>
            <div className="flex justify-between items-center pb-2.5 border-b border-white/10 shrink-0 mb-3">
              <Dialog.Title className="text-base font-['Outfit'] font-bold text-[var(--color-text-main)]">
                {title}
              </Dialog.Title>
              <Dialog.Close asChild>
                <button className="text-[var(--color-text-muted)] hover:text-white transition-colors p-1 rounded-lg hover:bg-white/10" aria-label="Close">
                  <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>
                </button>
              </Dialog.Close>
            </div>
            <div className="overflow-y-auto overflow-x-hidden flex-1 min-h-0 pr-1 space-y-3">
              {children}
            </div>
          </Dialog.Content>
        </div>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
