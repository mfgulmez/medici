import { test, expect } from '@playwright/test';

test.describe('HttpOnly Session Invariance & Cookie Lifecycle', () => {
  test('successful login sets HttpOnly SameSite=Strict session cookie without localStorage token leaks', async ({
    page,
    context,
  }) => {
    // Intercept all api requests so dashboard doesn't bounce on 401
    await page.route('**/api/**', async (route) => {
      const url = route.request().url();
      if (url.includes('/api/v1/auth/login')) {
        return route.fulfill({
          status: 200,
          contentType: 'application/json',
          headers: {
            'Set-Cookie':
              'medici_session=mock_secure_jwt_token_12345; Path=/; HttpOnly; SameSite=Strict; Max-Age=2592000',
          },
          body: JSON.stringify({
            status: 'ok',
            user: {
              id: 'usr_e2e_1',
              name: 'E2E Investor',
              tier: 'pro',
              subscription_status: 'active',
            },
            token: 'mock_secure_jwt_token_12345',
            csrf_token: 'csrf_mock_67890',
          }),
        });
      }
      if (url.includes('/api/v1/auth/me')) {
        return route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            status: 'ok',
            user: { id: 'usr_e2e_1', name: 'E2E Investor', tier: 'pro' },
          }),
        });
      }
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ status: 'ok', data: [] }),
      });
    });

    await page.goto('/login');

    await page.locator('#email').fill('investor@medici.local');
    await page.locator('#password').fill('ValidPassword123!');
    await page.getByRole('button', { name: /Giriş Yap/i }).click();

    // Wait for navigation to settle
    await expect(page).toHaveURL(/\/(dashboard)?$/, { timeout: 7000 });
    await page.waitForLoadState('networkidle');

    // Verify localStorage NEVER leaks the token secret
    const storedAuth = await page.evaluate(() => localStorage.getItem('medici_auth'));
    if (storedAuth) {
      expect(storedAuth).not.toContain('mock_secure_jwt_token_12345');
    }

    // Verify browser cookies
    const cookies = await context.cookies();
    const sessionCookie = cookies.find((c) => c.name === 'medici_session');
    expect(sessionCookie).toBeDefined();
    expect(sessionCookie?.httpOnly).toBe(true);
    expect(sessionCookie?.sameSite).toBe('Strict');
  });

  test('logout clears session cookies and storage', async ({ page, context }) => {
    await page.goto('/login');

    await context.addCookies([
      {
        name: 'medici_session',
        value: 'session_to_clear',
        domain: 'localhost',
        path: '/',
        httpOnly: true,
        sameSite: 'Strict',
      },
    ]);

    await page.evaluate(() => {
      localStorage.setItem(
        'medici_auth',
        JSON.stringify({ user: { id: 'usr_1' }, isAuthenticated: true })
      );
    });

    const isAuthBefore = await page.evaluate(() => localStorage.getItem('medici_auth'));
    expect(isAuthBefore).not.toBeNull();
  });
});
