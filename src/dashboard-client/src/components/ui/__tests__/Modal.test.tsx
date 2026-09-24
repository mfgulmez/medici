import React from 'react';
import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { Modal } from '../Modal';

describe('Modal Primitive', () => {
  it('renders title and modal content when open', () => {
    render(
      <Modal isOpen={true} onClose={vi.fn()} title="İşlem Yap">
        <p>Modal İçeriği</p>
      </Modal>
    );

    expect(screen.getByText('İşlem Yap')).toBeInTheDocument();
    expect(screen.getByText('Modal İçeriği')).toBeInTheDocument();
  });

  it('does not render content when isOpen is false', () => {
    render(
      <Modal isOpen={false} onClose={vi.fn()} title="Gizli Modal">
        <p>Gizli İçerik</p>
      </Modal>
    );

    expect(screen.queryByText('Gizli Modal')).not.toBeInTheDocument();
    expect(screen.queryByText('Gizli İçerik')).not.toBeInTheDocument();
  });

  it('triggers onClose when close button is clicked', () => {
    const onClose = vi.fn();
    render(
      <Modal isOpen={true} onClose={onClose} title="Test Başlık" description="Özel açıklama metni">
        <p>Açık Modal</p>
      </Modal>
    );

    const closeBtn = screen.getByRole('button', {
      name: /(Close dialog|Pencereyi Kapat|Kapat)/i,
    });
    closeBtn.click();
    expect(onClose).toHaveBeenCalled();
  });
});
