import React, { Suspense } from 'react';
import { Routes, Route } from 'react-router-dom';
import { Layout } from './components/layout/Layout';
import { Toaster } from 'sonner';
import { ErrorBoundary } from './components/ui/ErrorBoundary';

const Dashboard = React.lazy(() => import('./pages/Dashboard'));
const Backtest = React.lazy(() => import('./pages/Backtest'));
const Strategies = React.lazy(() => import('./pages/Strategies'));
const Login = React.lazy(() => import('./pages/Login'));
const Register = React.lazy(() => import('./pages/Register'));
const NotFound = React.lazy(() => import('./pages/NotFound'));

const LoadingFallback = () => (
  <div className="flex h-[50vh] w-full flex-col items-center justify-center gap-4">
    <div className="h-8 w-8 animate-spin rounded-full border-2 border-[var(--color-primary)] border-t-transparent"></div>
    <span className="text-sm font-semibold tracking-widest text-[var(--color-text-muted)] uppercase">
      Yükleniyor...
    </span>
  </div>
);

function App() {
  return (
    <>
      <Toaster position="top-right" theme="dark" richColors />
      <ErrorBoundary>
        <Layout>
          <Suspense fallback={<LoadingFallback />}>
            <Routes>
              <Route path="/" element={<Dashboard />} />
              <Route path="/backtest" element={<Backtest />} />
              <Route path="/strategies" element={<Strategies />} />
              <Route path="/login" element={<Login />} />
              <Route path="/register" element={<Register />} />
              <Route path="*" element={<NotFound />} />
            </Routes>
          </Suspense>
        </Layout>
      </ErrorBoundary>
    </>
  );
}


export default App;
