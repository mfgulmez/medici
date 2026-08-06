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
    page.goto("https://www.isbank.com.tr/Internet/", wait_until="domcontentloaded")
    time.sleep(4)

    print("ALL CONTEXT PAGES:")
    for idx, pg in enumerate(context.pages):
        print(
            f"Page {idx}: URL={pg.url} | TITLE={pg.title().encode('ascii', 'ignore').decode('ascii')}"
        )
        all_inputs = pg.query_selector_all("input")
        for inp in all_inputs:
            try:
                if inp.is_visible():
                    print(
                        f"  Visible Input in Page {idx} -> placeholder: {inp.get_attribute('placeholder')} | name: {inp.get_attribute('name')} | id: {inp.get_attribute('id')}"
                    )
            except Exception:
                pass
    browser.close()
