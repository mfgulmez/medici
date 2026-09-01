import { test, expect } from '@playwright/test';
import { setupAuthMocks, setupUnauthenticatedMocks } from './fixtures/mock-api';

test.describe('Visual Regression Snapshot Tests', () => {
  test.beforeEach(async ({ page }) => {
    await page.emulateMedia({ reducedMotion: 'reduce' });
  });

  test('Login view matches visual snapshot', async ({ page }) => {
    await setupUnauthenticatedMocks(page);
    await page.goto('/login');
    await page.waitForSelector('form');

    await expect(page).toHaveScreenshot('login-page.png', {
      maxDiffPixelRatio: 0.02,
      animations: 'disabled',
    });
  });

  test('Dashboard main view matches visual snapshot', async ({ page }) => {
    await setupAuthMocks(page);
    await page.goto('/');
    await page.waitForSelector('text=2.450.850', { timeout: 10000 });
    await page.waitForLoadState('networkidle');

    await expect(page).toHaveScreenshot('dashboard-main.png', {
      maxDiffPixelRatio: 0.02,
      animations: 'disabled',
      mask: [page.locator('[role="img"]')], // Mask dynamic canvas chart to prevent micro-pixel shifts
    });
  });

  test('Backtest strategy parameters view matches visual snapshot', async ({ page }) => {
    await setupAuthMocks(page);
    await page.goto('/backtest');
    await page.waitForSelector('form', { timeout: 10000 });
    await page.waitForLoadState('networkidle');

    await expect(page).toHaveScreenshot('backtest-form.png', {
      maxDiffPixelRatio: 0.02,
      animations: 'disabled',
    });
  });
});
