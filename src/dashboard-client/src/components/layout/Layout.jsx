import React from 'react';
import { Header } from './Header';

export function Layout({ children }) {
  return (
    <div className="max-w-[1600px] mx-auto py-6 px-8">
      <Header />
      <main>
        {children}
      </main>
    </div>
  );
}
