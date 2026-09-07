import { test, expect } from '@playwright/test';
import { setupAuthMocks } from './fixtures/mock-api';

test.describe('Mobile First Responsive Ergonomics & Zero Overflow', () => {
  test.beforeEach(async ({ page }) => {
    await setupAuthMocks(page);
  });

  test('asserts zero horizontal overflow across all core routes', async ({ page }) => {
    const routes = ['/', '/backtest', '/strategies', '/login'];

    for (const route of routes) {
      await page.goto(route);
      await page.waitForLoadState('networkidle');

      const isOverflowing = await page.evaluate(() => {
        return (
          document.documentElement.scrollWidth > document.documentElement.clientWidth ||
          document.body.scrollWidth > window.innerWidth
        );
      });

      expect(
        isOverflowing,
        `Route ${route} should not have horizontal scrolling overflow`
      ).toBe(false);
    }
  });

  test('displays BottomTabBar with thumb zone ergonomics on mobile', async ({ page, isMobile }) => {
    await page.goto('/');
    await page.waitForLoadState('networkidle');

    const bottomBar = page.getByRole('navigation', { name: /Mobil Alt Navigasyon/i });

    if (isMobile) {
      await expect(bottomBar).toBeVisible();

      // Check central Quick Trade FAB
      const fab = bottomBar.getByRole('button', { name: /Hızlı İşlem/i });
      await expect(fab).toBeVisible();

      // Assert touch target size is at least 44x44
      const box = await fab.boundingBox();
      expect(box).not.toBeNull();
      if (box) {
        expect(box.width).toBeGreaterThanOrEqual(44);
        expect(box.height).toBeGreaterThanOrEqual(44);
      }
    } else {
      await expect(bottomBar).not.toBeVisible();
    }
  });

  test('renders Persistent Header Safety Pill without header distortion', async ({ page }) => {
    await page.goto('/');
    await page.waitForLoadState('networkidle');

    const safetyPill = page.getByRole('button', { name: /Acil Durum Kilidi/i });
    await expect(safetyPill).toBeVisible();

    // Clicking opens institutional safety modal
    await safetyPill.click();
    await expect(
      page.getByRole('heading', { name: /Kurumsal Acil Durum Kilidi/i })
    ).toBeVisible();

    // Close modal
    const closeBtn = page.getByRole('button', { name: /Kapat/i });
    if (await closeBtn.isVisible()) {
      await closeBtn.click();
    }
  });

  test('renders mobile progressive disclosure cards for holdings on mobile', async ({
    page,
    isMobile,
  }) => {
    await page.goto('/');
    await page.waitForLoadState('networkidle');

    if (isMobile) {
      // On mobile, holdings are rendered as card items
      const holdingCards = page.getByRole('listitem');
      await expect(holdingCards.first()).toBeVisible({ timeout: 10000 });

      // Check presence of asset code inside card
      await expect(page.locator('text=THYAO').first()).toBeVisible();

      // Toggle progressive disclosure
      const detailsBtn = page.getByRole('button', { name: /Maliyet ve Aksiyonlar/i }).first();
      if (await detailsBtn.isVisible()) {
        await detailsBtn.click();
        await expect(page.getByText('Birim Maliyet:').first()).toBeVisible();
        await expect(page.getByText('Grafik ve Derinlik İncele').first()).toBeVisible();
      }
    } else {
      // On desktop, holdings are rendered inside table cells
      await expect(page.getByRole('cell', { name: 'THYAO' })).toBeVisible({ timeout: 10000 });
    }
  });

  test('opens UpgradeModal with annual billing discount anchor', async ({ page }) => {
    await page.goto('/');
    await page.waitForLoadState('networkidle');

    // Click on membership / plan button (either from header or bottom tab bar)
    const planBtn = page.getByRole('button', { name: /Planlar|Üyelik Planı|Pro/i }).first();
    await planBtn.click();

    await expect(
      page.getByRole('heading', { name: /Medici Quant Trader — Üyelik Planları/i })
    ).toBeVisible();

    // Verify annual discount anchor and trust badges
    await expect(page.getByText(/%20 Tasarruf/i)).toBeVisible();
    await expect(page.getByText(/799 ₺/i)).toBeVisible();
    await expect(page.getByText(/256-bit SSL Güvenli/i)).toBeVisible();
  });
});
