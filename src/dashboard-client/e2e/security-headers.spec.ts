import { test, expect } from '@playwright/test';

test.describe('Defense-in-Depth Security Headers', () => {
  test('login page serves strict security headers', async ({ page }) => {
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
});
