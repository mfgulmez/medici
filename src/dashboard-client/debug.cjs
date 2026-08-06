const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  
  await page.goto('http://localhost:5173/', { waitUntil: 'networkidle' });
  
  // Find all buttons in header
  const buttons = await page.locator('header button').all();
  if (buttons.length >= 2) {
    console.log('Clicking second button in header...');
    await buttons[1].click(); // The Sync button
    await page.waitForTimeout(1000);
    await page.screenshot({ path: 'C:\\Users\\mfgul\\.gemini\\antigravity\\brain\\413c9dd4-48cd-479d-a60c-5a28e6ade106\\screenshot.png' });
    console.log('Screenshot saved to artifact folder!');
  } else {
    console.log('Could not find buttons');
  }
  
  await browser.close();
})();
