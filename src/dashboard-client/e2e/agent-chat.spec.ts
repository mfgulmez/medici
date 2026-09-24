import { test, expect } from '@playwright/test';
import { setupAuthMocks } from './fixtures/mock-api';

test.describe('Vercel AI SDK Client Integration & AgentChatDrawer', () => {
  test.beforeEach(async ({ page }) => {
    await setupAuthMocks(page);

    // Set Turkish locale explicitly
    await page.addInitScript(() => {
      window.localStorage.setItem('i18nextLng', 'tr');
    });

    // Mock the streaming agent route
    await page.route('**/api/agent/chat', async (route) => {
      const streamChunks = [
        '0:"THYAO teknik göstergeleri ve piyasa verileri taranıyor...\\n\\n"\n',
        '2:[{"toolCallId":"call_999","toolName":"get_stock_analysis","args":{"ticker":"THYAO"}}]\n',
        '0:"THYAO için RSI 31.8 (Aşırı Satım) ve trend pozitif desteğinde.\\n[PROPOSED_ACTION: {\\"action\\": \\"BUY\\", \\"ticker\\": \\"THYAO\\", \\"quantity\\": 20, \\"price\\": 285.0, \\"amount\\": 5700, \\"reason\\": \\"RSI aşırı satım dönüşü\\"}]\\n"\n',
        'd:{"finishReason":"stop"}\n',
      ].join('');

      return route.fulfill({
        status: 200,
        headers: {
          'Content-Type': 'text/plain; charset=utf-8',
        },
        body: streamChunks,
      });
    });
  });

  test('opens agent drawer, executes conversational query, displays tool execution card and executes proposed action gate', async ({
    page,
  }) => {
    await page.goto('/');
    await page.waitForLoadState('networkidle');

    // 1. Locate and trigger the AI Asistan button in Header
    const agentBtn = page.getByTestId('agent-chat-trigger-btn');
    await expect(agentBtn).toBeVisible();
    await agentBtn.click();

    // 2. Assert Agent Drawer opens
    const drawerTitle = page.getByRole('heading', { name: /Medici AI (Asistan|Assistant)/i });
    await expect(drawerTitle).toBeVisible();

    // 3. Type natural language analysis query
    const input = page.getByPlaceholder(/Bir hisse veya soru sorun|Ask about a stock/i);
    await expect(input).toBeVisible();
    await input.fill('THYAO hissesini analiz et');
    await input.press('Enter');

    // 4. Assert tool execution card appears
    const toolCard = page.getByTestId('tool-execution-card');
    await expect(toolCard).toBeVisible({ timeout: 5000 });
    await expect(toolCard).toHaveAttribute('data-tool-name', 'get_stock_analysis');

    // 5. Assert streamed assistant text arrives
    await expect(page.getByText(/THYAO için RSI 31.8/i)).toBeVisible();

    // 6. Assert ProposedActionCard with SlideToConfirm gate appears
    const proposedCard = page.getByTestId('proposed-action-card');
    await expect(proposedCard).toBeVisible();
    await expect(proposedCard).toHaveAttribute('data-action-type', 'BUY');
    await expect(page.getByText(/Alım Emri Önerisi: THYAO/i)).toBeVisible();

    // 7. Trigger the SlideToConfirm confirmation via keyboard / single-click accessible fallback seam
    const confirmBtn = page.getByRole('button', { name: /(Tek tıkla onayla)/i });
    await expect(confirmBtn).toBeVisible();
    await confirmBtn.click();

    // 8. Assert confirmed state
    await expect(
      page.getByText(/İşlem Başarıyla Gerçekleştirildi ve İletildi/i)
    ).toBeVisible();

    // 9. Close drawer
    const closeBtn = page.getByTestId('agent-drawer-close-btn');
    await closeBtn.click({ force: true });
    await expect(drawerTitle).not.toBeVisible();
  });

  test('opens agent drawer contextually when widget trigger is clicked and auto-submits prompt', async ({
    page,
  }) => {
    await page.goto('/');
    await page.waitForLoadState('networkidle');

    // Locate the contextual trigger on Asset Allocation card or Active Signals
    const widgetTrigger = page
      .getByRole('button', { name: /Portföy Dağılımını AI ile Değerlendir|Hakkında AI Analizi Al/i })
      .first();
    await expect(widgetTrigger).toBeVisible();
    await widgetTrigger.click();

    // Assert Agent Drawer opens
    const drawerTitle = page.getByRole('heading', { name: /Medici AI (Asistan|Assistant)/i });
    await expect(drawerTitle).toBeVisible();

    // Assert tool execution card appears from auto-submitted prompt
    const toolCard = page.getByTestId('tool-execution-card');
    await expect(toolCard).toBeVisible({ timeout: 5000 });
  });
});
