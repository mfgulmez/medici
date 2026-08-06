import time

from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(
        headless=False, args=["--disable-blink-features=AutomationControlled"]
    )
    context = browser.new_context(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        viewport={"width": 1280, "height": 800},
    )
    context.add_init_script(
        "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
    )
    page = context.new_page()
    page.goto("https://www.isbank.com.tr/", wait_until="domcontentloaded")
    time.sleep(3)

    print("Hovering ek_intsubeBtn...")
    page.hover(".ek_intsubeBtn")
    time.sleep(1)

    print("Clicking anchorbireyselSube with force...")
    page.click(
        "#ctl00_IsbankDVPlaceHolderBody_IsbankDVPlaceHolderTop_IsbankMainHeader_anchorbireyselSube",
        force=True,
    )
    time.sleep(5)

    print("ALL PAGES:", [p.url for p in context.pages])
    browser.close()
