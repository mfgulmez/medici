import React from 'react';
import { Routes, Route } from 'react-router-dom';
import { Layout } from './components/layout/Layout';
import { Dashboard } from './pages/Dashboard';
import { Backtest } from './pages/Backtest';
import { Toaster } from 'sonner';

function App() {
  return (
    <>
      <Toaster position="top-right" theme="dark" richColors />
      <Layout>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/backtest" element={<Backtest />} />
        </Routes>
      </Layout>
    </>
  );
}

export default App;
