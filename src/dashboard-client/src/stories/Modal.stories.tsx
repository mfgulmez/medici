import React, { useState } from 'react';
import type { Meta, StoryObj } from '@storybook/react';
import { Modal } from '../components/ui/Modal';
import { Button } from '../components/ui/Button';

const meta: Meta<typeof Modal> = {
  title: 'UI/Modal',
  component: Modal,
  tags: ['autodocs'],
};

export default meta;
type Story = StoryObj<typeof Modal>;

function ModalStoryComponent() {
  const [isOpen, setIsOpen] = useState(false);
  return (
    <div className="flex items-center justify-center p-12">
      <Button onClick={() => setIsOpen(true)}>Modal Aç</Button>
      <Modal isOpen={isOpen} onClose={() => setIsOpen(false)} title="İşlem Onayı">
        <div className="space-y-4 py-2">
          <p className="text-text-secondary text-sm">
            THYAO hissesinden 1500 adet piyasa fiyatından alım yapılacaktır.
          </p>
          <div className="flex justify-end gap-2 pt-4">
            <Button variant="secondary" onClick={() => setIsOpen(false)}>
              Vazgeç
            </Button>
            <Button variant="primary" onClick={() => setIsOpen(false)}>
              Onayla & Gönder
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}

export const Default: Story = {
  render: () => <ModalStoryComponent />,
};
