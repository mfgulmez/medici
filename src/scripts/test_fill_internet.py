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
    time.sleep(3)

    for idx, target in enumerate([page] + list(page.frames)):
        inputs = target.query_selector_all(
            'input[type="text"], input[type="password"], input:not([type="hidden"])'
        )
        print(f"Target {idx} has {len(inputs)} visible inputs:")
        for inp in inputs:
            try:
                name = inp.get_attribute("name") or ""
                id_attr = inp.get_attribute("id") or ""
                ph = inp.get_attribute("placeholder") or ""
                print(f"  Input -> name: {name} | id: {id_attr} | placeholder: {ph}")
            except Exception:
                pass

    browser.close()
