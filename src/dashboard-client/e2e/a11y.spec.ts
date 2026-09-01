import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { setupAuthMocks, setupUnauthenticatedMocks } from './fixtures/mock-api';

test.describe('Automated Accessibility (a11y) Audits', () => {
  test('Login Page meets WCAG 2.1 Level AA accessibility standards', async ({ page }) => {
    await setupUnauthenticatedMocks(page);
    await page.goto('/login');
    await page.waitForSelector('form');

    const accessibilityScanResults = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa'])
      .analyze();

    expect(accessibilityScanResults.violations).toEqual([]);
  });

  test('Dashboard View meets WCAG 2.1 Level AA accessibility standards', async ({ page }) => {
    await setupAuthMocks(page);
    await page.goto('/');
    await page.waitForSelector('text=2.450.850', { timeout: 10000 });

    const accessibilityScanResults = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa'])
      .exclude('canvas') // Exclude internal third-party canvas viewports
      .analyze();

    expect(accessibilityScanResults.violations).toEqual([]);
  });

  test('Backtest Page meets WCAG 2.1 Level AA accessibility standards', async ({ page }) => {
    await setupAuthMocks(page);
    await page.goto('/backtest');
    await page.waitForSelector('form', { timeout: 10000 });

    const accessibilityScanResults = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa'])
      .exclude('canvas')
      .analyze();

    expect(accessibilityScanResults.violations).toEqual([]);
  });
});
