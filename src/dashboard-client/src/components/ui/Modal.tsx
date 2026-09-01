import React from 'react';
import * as Dialog from '@radix-ui/react-dialog';

export interface ModalProps {
  isOpen: boolean;
  onClose: () => void;
  title: string;
  children: React.ReactNode;
  maxWidth?: string;
}

export function Modal({ isOpen, onClose, title, children, maxWidth = 'max-w-xl' }: ModalProps) {
  return (
    <Dialog.Root open={isOpen} onOpenChange={(open) => !open && onClose()}>
      <Dialog.Portal>
        <Dialog.Overlay className="animate-in fade-in fixed inset-0 z-50 bg-black/60 backdrop-blur-sm duration-200" />
        <div className="pointer-events-none fixed inset-0 z-50 flex items-center justify-center overflow-hidden p-2 sm:p-4">
          <Dialog.Content
            className={`pointer-events-auto relative w-full ${maxWidth} animate-in zoom-in-95 flex max-h-[92vh] flex-col overflow-hidden rounded-2xl border border-[var(--color-card-border)] bg-[var(--color-bg-color)] p-4 shadow-2xl duration-200 sm:p-5`}
          >
            <div className="mb-3 flex shrink-0 items-center justify-between border-b border-white/10 pb-2.5">
              <Dialog.Title className="font-['Outfit'] text-base font-bold text-[var(--color-text-main)]">
                {title}
              </Dialog.Title>
              <Dialog.Close asChild>
                <button
                  className="rounded-lg p-1 text-[var(--color-text-muted)] transition-colors hover:bg-white/10 hover:text-white"
                  aria-label="Close"
                >
                  <svg
                    xmlns="http://www.w3.org/2000/svg"
                    width="18"
                    height="18"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  >
                    <line x1="18" y1="6" x2="6" y2="18"></line>
                    <line x1="6" y1="6" x2="18" y2="18"></line>
                  </svg>
                </button>
              </Dialog.Close>
            </div>
            <div className="min-h-0 flex-1 space-y-3 overflow-x-hidden overflow-y-auto pr-1">
              {children}
            </div>
          </Dialog.Content>
        </div>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
