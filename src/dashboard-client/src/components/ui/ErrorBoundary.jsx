import React from 'react';

export class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null, errorInfo: null };
  }

  static getDerivedStateFromError(_error) {
    return { hasError: true };
  }

  componentDidCatch(error, errorInfo) {
    console.error("ErrorBoundary caught an error:", error, errorInfo);
    this.setState({ error, errorInfo });
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="flex flex-col items-center justify-center min-h-screen bg-[var(--color-bg-color)] p-6">
          <div className="max-w-2xl w-full bg-[var(--color-card-bg)] border border-[var(--color-danger)] rounded-2xl p-8 shadow-[var(--shadow-card)]">
            <div className="flex items-center gap-3 mb-4 text-[var(--color-danger)]">
              <svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="8" x2="12" y2="12"></line><line x1="12" y1="16" x2="12.01" y2="16"></line></svg>
              <h1 className="text-2xl font-bold font-['Outfit']">Something went wrong</h1>
            </div>
            
            <p className="text-[var(--color-text-muted)] mb-6">
              The application encountered an unexpected error. 
            </p>

            {this.state.error && (
              <div className="bg-black/50 p-4 rounded-lg mb-6 overflow-auto max-h-48 border border-white/5">
                <pre className="text-xs text-red-400 font-mono whitespace-pre-wrap">
                  {this.state.error.toString()}
                  {'\n'}
                  {this.state.errorInfo?.componentStack}
                </pre>
              </div>
            )}

            <div className="flex gap-4">
              <button 
                onClick={() => window.location.reload()}
                className="px-4 py-2 bg-[var(--color-danger)] hover:bg-[#dc2626] text-white rounded-md font-semibold transition-colors shadow-[0_0_15px_rgba(239,68,68,0.3)]"
              >
                Reload Page
              </button>
              <button 
                onClick={() => window.location.assign('/')}
                className="px-4 py-2 bg-[rgba(255,255,255,0.06)] hover:bg-[rgba(255,255,255,0.12)] text-white border border-[rgba(255,255,255,0.08)] rounded-md font-semibold transition-colors"
              >
                Go to Dashboard
              </button>
            </div>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}
