import React from 'react';
import * as Dialog from '@radix-ui/react-dialog';
import { X } from 'lucide-react';
import { useTranslation } from 'react-i18next';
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
  const { t } = useTranslation();

  return (
    <Dialog.Root open={isOpen} onOpenChange={(open) => !open && onClose()}>
      <Dialog.Portal>
        <Dialog.Overlay className="z-modal-backdrop animate-in fade-in fixed inset-0 bg-black/70 backdrop-blur-sm duration-200" />
        <div className="z-modal pointer-events-none fixed inset-0 flex items-center justify-center overflow-hidden p-2 sm:p-4">
          <Dialog.Content
            className={cn(
              'border-border-card bg-surface-elevated shadow-modal animate-in zoom-in-95 pointer-events-auto relative flex max-h-[90dvh] w-full flex-col overflow-hidden rounded-2xl border p-4 duration-200 sm:p-5',
              maxWidth
            )}
          >
            <Dialog.Description className="sr-only">
              {description || `${title} modal`}
            </Dialog.Description>
            <div className="border-border-subtle mb-3 flex shrink-0 items-center justify-between border-b pb-2.5">
              <Dialog.Title className="font-heading text-text-main text-base font-bold">
                {title}
              </Dialog.Title>
              <Dialog.Close asChild>
                <button
                  className="text-text-muted hover:bg-surface-subtle-hover hover:text-text-main focus-visible:ring-primary cursor-pointer rounded-lg p-1.5 transition-colors focus-visible:ring-2 focus-visible:outline-none"
                  aria-label={t('common:aria.closeModal', 'Pencereyi Kapat')}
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
