import { Page } from '@playwright/test';

export const mockUser = {
  id: 'usr_mock_123',
  email: 'investor@medici.local',
  name: 'Medici Yatırımcı',
  username: 'investor',
  tier: 'pro',
  is_active: true,
};

export const mockPortfolioData = {
  total_value: '2450850.00',
  total_cost: '1980000.00',
  total_return: '470850.00',
  total_return_pct: 23.78,
  holdings: [
    {
      asset_code: 'THYAO',
      asset_type: 'BIST',
      quantity: '1500',
      cost_basis: '280.50',
      current_price: '342.00',
      current_value: '513000.00',
      pnl: '92250.00',
      pnl_pct: 21.92,
      weight: 20.93,
    },
    {
      asset_code: 'TI2',
      asset_type: 'TEFAS',
      quantity: '250000',
      cost_basis: '3.45',
      current_price: '4.28',
      current_value: '1070000.00',
      pnl: '207500.00',
      pnl_pct: 24.05,
      weight: 43.65,
    },
  ],
  allocation: {
    BIST: 20.93,
    TEFAS: 43.65,
    Nakit: 35.42,
  },
  cash_balance: '867850.00',
  pending_cash: '0',
  pending_settlements: [],
};

export const mockSignals = [
  {
    id: 'sig_001',
    signal_type: 'MOMENTUM_BREAKOUT',
    asset_code: 'BIMAS',
    action: 'BUY',
    confidence: 88,
    message: '200 Günlük Ortalamanın üzerinde güçlü hacimli kırılım.',
    created_at: '2026-08-31T09:30:00Z',
    is_active: true,
  },
  {
    id: 'sig_002',
    signal_type: 'RSI_DIVERGENCE',
    asset_code: 'KCHOL',
    action: 'BUY',
    confidence: 75,
    message: 'Pozitif RSI uyumsuzluğu tespit edildi.',
    created_at: '2026-08-31T10:15:00Z',
    is_active: true,
  },
];

export const mockMarketData = {
  prices: {
    'BIST:XU100': '10850.40',
    'USD/TRY': '38.45',
    'EUR/TRY': '41.80',
    'ALTIN/GR': '3120.50',
  },
  policy_rate: '45.00',
  last_updated: '2026-08-31T14:00:00Z',
};

/**
 * Sets up authenticated routes for happy-path testing
 */
export async function setupAuthMocks(page: Page) {
  // Pre-seed localStorage auth state
  await page.addInitScript(() => {
    localStorage.setItem(
      'medici_auth',
      JSON.stringify({
        user: { id: 'usr_mock_123', email: 'investor@medici.local', name: 'Medici Yatırımcı', tier: 'pro' },
        isAuthenticated: true,
      })
    );
  });

  // Catch-all API mocker
  await page.route('**/api/**', async (route) => {
    const url = route.request().url();

    if (url.includes('/api/v1/auth/me') || url.includes('/api/v1/auth/login')) {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ user: mockUser, token: 'mock_jwt_token_123' }),
      });
    }

    if (url.includes('/api/v1/auth/logout')) {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ status: 'ok' }),
      });
    }

    if (url.includes('/api/portfolio/kill-switch')) {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          is_tripped: false,
          tripped_at: null,
          tripped_by: null,
          reason: null,
        }),
      });
    }

    if (url.includes('/api/portfolio')) {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockPortfolioData),
      });
    }

    if (url.includes('/api/signals')) {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockSignals),
      });
    }

    if (url.includes('/api/market')) {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockMarketData),
      });
    }

    if (url.includes('/api/subscription')) {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ tier: 'pro', is_active: true }),
      });
    }

    if (url.includes('/api/performance')) {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ data: [] }),
      });
    }

    if (url.includes('/api/kap')) {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify([]),
      });
    }

    if (url.includes('/api/trades')) {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify([]),
      });
    }

    if (url.includes('/api/backtest/history')) {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ results: [] }),
      });
    }

    return route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ status: 'ok' }),
    });
  });
}

/**
 * Sets up unauthenticated routes (401 on auth endpoints)
 */
export async function setupUnauthenticatedMocks(page: Page) {
  await page.addInitScript(() => {
    localStorage.removeItem('medici_auth');
  });

  await page.route('**/api/**', async (route) => {
    const url = route.request().url();

    if (url.includes('/api/v1/auth/login')) {
      const postData = route.request().postDataJSON();
      if (postData?.password === 'wrong_password') {
        return route.fulfill({
          status: 401,
          contentType: 'application/json',
          body: JSON.stringify({ detail: 'Geçersiz kullanıcı adı veya şifre' }),
        });
      }
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ user: mockUser, token: 'mock_jwt_token_123' }),
      });
    }

    if (url.includes('/api/v1/auth/me')) {
      return route.fulfill({
        status: 401,
        contentType: 'application/json',
        body: JSON.stringify({ detail: 'Yetkilendirme gerekli' }),
      });
    }

    return route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({}),
    });
  });
}
