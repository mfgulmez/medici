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

    out = []
    links = page.query_selector_all("a, button, div.btn, span")
    for link in links:
        try:
            txt = link.inner_text().strip() if link.inner_text() else ""
            href = link.get_attribute("href") or ""
            cls = link.get_attribute("class") or ""
            if any(
                k in txt.lower() for k in ["internet", "bireysel", "şube", "giriş"]
            ) or any(
                k in href.lower() for k in ["isube", "bireysel", "giris", "login"]
            ):
                out.append(f"HREF: {href} | CLASS: {cls} | TEXT: {repr(txt[:50])}")
        except Exception:
            pass

    with open("data/dom_links.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print("DONE writing dom_links.txt")
    browser.close()
