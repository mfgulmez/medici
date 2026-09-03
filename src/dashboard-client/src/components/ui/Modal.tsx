import React from 'react';
import * as Dialog from '@radix-ui/react-dialog';
import { X } from 'lucide-react';
import { cn } from '../../lib/utils';

export interface ModalProps {
  isOpen: boolean;
  onClose: () => void;
  title: string;
  description?: string;
  children: React.ReactNode;
  maxWidth?: string;
}

export function Modal({
  isOpen,
  onClose,
  title,
  description,
  children,
  maxWidth = 'max-w-xl',
}: ModalProps) {
  return (
    <Dialog.Root open={isOpen} onOpenChange={(open) => !open && onClose()}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-modal-backdrop bg-black/70 backdrop-blur-sm animate-in fade-in duration-200" />
        <div className="pointer-events-none fixed inset-0 z-modal flex items-center justify-center overflow-hidden p-2 sm:p-4">
          <Dialog.Content
            className={cn(
              'pointer-events-auto relative flex w-full max-h-[90dvh] flex-col overflow-hidden rounded-2xl border border-border-card bg-surface-elevated p-4 shadow-modal duration-200 sm:p-5 animate-in zoom-in-95',
              maxWidth
            )}
          >
            <Dialog.Description className="sr-only">
              {description || `${title} modal`}
            </Dialog.Description>
            <div className="mb-3 flex shrink-0 items-center justify-between border-b border-border-subtle pb-2.5">
              <Dialog.Title className="font-heading text-base font-bold text-text-main">
                {title}
              </Dialog.Title>
              <Dialog.Close asChild>
                <button
                  className="cursor-pointer rounded-lg p-1.5 text-text-muted transition-colors hover:bg-surface-subtle-hover hover:text-text-main focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                  aria-label="Kapat"
                >
                  <X className="h-4 w-4" />
                </button>
              </Dialog.Close>
            </div>
            <div className="min-h-0 flex-1 space-y-3 overflow-x-hidden overflow-y-auto overscroll-contain pr-1">
              {children}
            </div>
          </Dialog.Content>
        </div>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
