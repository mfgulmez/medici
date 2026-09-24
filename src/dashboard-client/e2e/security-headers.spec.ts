import { test, expect } from '@playwright/test';

test.describe('Defense-in-Depth Security Headers', () => {
  test('login page serves strict security headers with dynamic CSP nonce', async ({ page }) => {
    const response = await page.goto('/login');
    expect(response).not.toBeNull();

    if (response) {
      const headers = response.headers();

      // Verify Content-Security-Policy
      const csp = headers['content-security-policy'];
      expect(csp).toBeDefined();
      expect(csp).toContain("default-src 'self'");
      expect(csp).toContain("frame-ancestors 'none'");
      expect(csp).toContain("object-src 'none'");
      expect(csp).toContain("base-uri 'self'");

      // Verify Nonce is present and 'unsafe-inline' is absent from script-src
      expect(csp).toContain("'nonce-");
      expect(csp).not.toContain("script-src 'unsafe-inline'");

      // Verify Google Fonts CDNs are completely purged
      expect(csp).not.toContain("fonts.googleapis.com");
      expect(csp).not.toContain("fonts.gstatic.com");

      // Verify Sentry report endpoint is present
      expect(csp).toContain("report-uri https://");

      // Verify Clickjacking protection
      expect(headers['x-frame-options']).toBe('DENY');

      // Verify MIME-sniffing protection
      expect(headers['x-content-type-options']).toBe('nosniff');

      // Verify Referrer Policy
      expect(headers['referrer-policy']).toBe('strict-origin-when-cross-origin');
    }
  });

  test('frame ancestors and clickjacking embedding protection is enforced', async ({ page }) => {
    const response = await page.goto('/login');
    expect(response).not.toBeNull();
    const headers = response?.headers() || {};

    expect(headers['x-frame-options']).toBe('DENY');
    expect(headers['content-security-policy']).toContain("frame-ancestors 'none'");
  });

  test('zero CSP violations logged in browser console during navigation', async ({ page }) => {
    const cspErrors: string[] = [];
    page.on('console', (msg) => {
      const text = msg.text();
      if (
        text.toLowerCase().includes('content security policy') ||
        text.toLowerCase().includes('violates the following content security policy') ||
        text.toLowerCase().includes('refused to execute') ||
        text.toLowerCase().includes('refused to load')
      ) {
        cspErrors.push(text);
      }
    });

    await page.goto('/login');
    await page.waitForLoadState('domcontentloaded');
    await expect(page.locator('#root')).toBeVisible();

    expect(cspErrors).toEqual([]);
  });
});
