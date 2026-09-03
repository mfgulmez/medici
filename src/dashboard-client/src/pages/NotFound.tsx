import React from 'react';
import { Link } from 'react-router-dom';
import { Button } from '../components/ui/Button';

export default function NotFound() {
  return (
    <div className="flex min-h-[60vh] flex-col items-center justify-center">
      <div className="text-center">
        <h1 className="font-heading text-text-main mb-4 text-6xl font-bold">404</h1>
        <h2 className="text-text-secondary mb-6 text-2xl font-semibold">Sayfa Bulunamadı</h2>
        <p className="text-text-muted mb-8 max-w-sm text-sm">
          Aradığınız sayfa mevcut değil veya taşınmış olabilir.
        </p>
        <Link to="/">
          <Button variant="primary" size="md">
            Panele Geri Dön
          </Button>
        </Link>
      </div>
    </div>
  );
}
