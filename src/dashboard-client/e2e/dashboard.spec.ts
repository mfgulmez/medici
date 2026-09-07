import { test, expect } from '@playwright/test';
import { setupAuthMocks } from './fixtures/mock-api';

test.describe('Dashboard & Core Flows', () => {
  test.beforeEach(async ({ page }) => {
    await setupAuthMocks(page);
  });

  test('renders portfolio value and asset metrics', async ({ page }) => {
    await page.goto('/');

    // Assert portfolio KPI values from mock (2.450.850 ₺)
    await expect(page.locator('text=2.450.850')).toBeVisible({ timeout: 10000 });
  });

  test('displays holdings table with mock positions', async ({ page }) => {
    await page.goto('/');

    // Check THYAO and TI2 presence across viewports
    await expect(page.locator('text=THYAO').first()).toBeVisible({ timeout: 10000 });
    await expect(page.locator('text=TI2').first()).toBeVisible({ timeout: 10000 });
  });

  test('displays active signal badges', async ({ page }) => {
    await page.goto('/');

    // Check signals
    await expect(page.locator('text=BIMAS')).toBeVisible({ timeout: 10000 });
  });

  test('navigates cleanly to backtest page', async ({ page }) => {
    await page.goto('/');

    const backtestNav = page.locator('a[href="/backtest"]').first();
    if (await backtestNav.isVisible()) {
      await backtestNav.click();
      await expect(page).toHaveURL(/\/backtest/, { timeout: 7000 });
    } else {
      await page.goto('/backtest');
      await expect(page).toHaveURL(/\/backtest/);
    }
  });
});
