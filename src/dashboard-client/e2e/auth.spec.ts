import { test, expect } from '@playwright/test';
import { setupUnauthenticatedMocks } from './fixtures/mock-api';

test.describe('Authentication Flows', () => {
  test.beforeEach(async ({ page }) => {
    await setupUnauthenticatedMocks(page);
  });

  test('login page renders form inputs and brand header', async ({ page }) => {
    await page.goto('/login');

    await expect(page.getByRole('heading', { name: /Medici Quant/i })).toBeVisible();
    await expect(page.locator('#email')).toBeVisible();
    await expect(page.locator('#password')).toBeVisible();
    await expect(page.getByRole('button', { name: /Giriş Yap/i })).toBeVisible();
  });

  test('displays error alert on invalid credentials', async ({ page }) => {
    await page.goto('/login');

    await page.locator('#email').fill('investor@medici.local');
    await page.locator('#password').fill('wrong_password');

    await page.getByRole('button', { name: /Giriş Yap/i }).click();

    // Verify error banner is visible
    await expect(page.locator('form, div').filter({ hasText: /Geçersiz|başarısız|hata/i }).first()).toBeVisible({ timeout: 5000 });
  });

  test('successful login navigates to dashboard', async ({ page }) => {
    await page.goto('/login');

    await page.locator('#email').fill('investor@medici.local');
    await page.locator('#password').fill('valid_password');

    await page.getByRole('button', { name: /Giriş Yap/i }).click();

    await expect(page).toHaveURL(/\/(dashboard)?$/, { timeout: 7000 });
  });
});
