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
    print("Navigating directly to /online-bireysel-internet-subesi...")
    page.goto(
        "https://www.isbank.com.tr/online-bireysel-internet-subesi",
        wait_until="domcontentloaded",
    )
    time.sleep(5)
    print("FINAL URL:", page.url)
    print("TITLE:", page.title().encode("ascii", "ignore").decode("ascii"))
    inputs = page.query_selector_all("input")
    print("INPUT COUNT:", len(inputs))
    for i in inputs:
        try:
            print(
                "INPUT:",
                i.get_attribute("placeholder"),
                i.get_attribute("name"),
                i.get_attribute("id"),
            )
        except Exception:
            pass
    browser.close()
