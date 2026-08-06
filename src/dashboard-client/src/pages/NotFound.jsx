import React from 'react';
import { Link } from 'react-router-dom';

export default function NotFound() {
  return (
    <div className="flex flex-col items-center justify-center min-h-[60vh]">
      <div className="text-center">
        <h1 className="text-6xl font-['Outfit'] font-bold text-[var(--color-text-main)] mb-4">404</h1>
        <h2 className="text-2xl font-semibold text-[var(--color-text-secondary)] mb-6">Page Not Found</h2>
        <p className="text-[var(--color-text-muted)] mb-8">
          The page you are looking for doesn't exist or has been moved.
        </p>
        <Link 
          to="/"
          className="inline-flex items-center justify-center font-semibold rounded-md transition-all duration-150 px-6 py-3 text-base bg-[var(--color-primary)] hover:bg-[var(--color-primary-hover)] text-white shadow-[0_0_15px_rgba(59,130,246,0.3)]"
        >
          Return to Dashboard
        </Link>
      </div>
    </div>
  );
}
