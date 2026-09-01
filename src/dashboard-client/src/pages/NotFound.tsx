import React from 'react';
import { Link } from 'react-router-dom';

export default function NotFound() {
  return (
    <div className="flex min-h-[60vh] flex-col items-center justify-center">
      <div className="text-center">
        <h1 className="text-text-main mb-4 font-['Outfit'] text-6xl font-bold">404</h1>
        <h2 className="text-text-secondary mb-6 text-2xl font-semibold">Page Not Found</h2>
        <p className="text-text-muted mb-8">
          The page you are looking for doesn't exist or has been moved.
        </p>
        <Link
          to="/"
          className="bg-primary hover:bg-primary-hover inline-flex items-center justify-center rounded-md px-6 py-3 text-base font-semibold text-white shadow-[0_0_15px_rgba(59,130,246,0.3)] transition-all duration-150"
        >
          Return to Dashboard
        </Link>
      </div>
    </div>
  );
}
