import { test, expect } from '@playwright/test';
import { setupAuthMocks } from './fixtures/mock-api';

test.describe('Internationalization & Language Toggle Verification', () => {
  test.beforeEach(async ({ page }) => {
    await setupAuthMocks(page);
  });

  test('asserts default Turkish locale and toggles cleanly to English with zero missing keys', async ({ page }) => {
    const missingKeys: string[] = [];

    page.on('console', (msg) => {
      const text = msg.text();
      if (text.includes('missingKey') || text.includes('i18next::translator: missingKey')) {
        missingKeys.push(text);
      }
    });

    await page.addInitScript(() => {
      window.localStorage.setItem('i18nextLng', 'tr');
    });

    await page.goto('/');
    await page.waitForLoadState('networkidle');

    // 1. Verify default Turkish navigation and headers
    const langToggle = page.getByTestId('language-toggle');
    await expect(langToggle).toBeVisible();
    await expect(langToggle).toContainText('TR');

    // Assert Turkish navigation button and dashboard widgets
    const portfolioNavTR = page.getByRole('button', { name: /Portföy/i }).first();
    await expect(portfolioNavTR).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Piyasa Genel Bakış' })).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Aktif Sinyaller' })).toBeVisible();

    // 2. Toggle to English
    await langToggle.click();

    // Assert Language toggle now shows EN active
    await expect(langToggle).toContainText('EN');

    // Assert English navigation button and dashboard widgets
    const portfolioNavEN = page.getByRole('button', { name: /Portfolio/i }).first();
    await expect(portfolioNavEN).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Market Overview' })).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Active Signals' })).toBeVisible();

    // 3. Toggle back to Turkish
    await langToggle.click();
    await expect(langToggle).toContainText('TR');
    await expect(portfolioNavTR).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Piyasa Genel Bakış' })).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Aktif Sinyaller' })).toBeVisible();

    // 4. Assert zero missing translation keys across execution
    expect(missingKeys).toEqual([]);
  });
});
