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

    out_lines = [f"PAGE TITLE: {page.title()}"]
    elems = page.query_selector_all("a, button, div, span")
    for el in elems:
        try:
            txt = el.inner_text().strip() if el.inner_text() else ""
            if "nternet" in txt or "Bireysel" in txt or "Giri" in txt:
                href = el.get_attribute("href") or ""
                id_attr = el.get_attribute("id") or ""
                cls_attr = el.get_attribute("class") or ""
                tag = el.evaluate("e => e.tagName")
                out_lines.append(
                    f"TAG: {tag} | ID: {id_attr} | CLASS: {cls_attr} | HREF: {href} | TEXT: {repr(txt[:40])}"
                )
        except Exception:
            pass

    with open("data/dom_out.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(out_lines))

    print("DOM inspection written to data/dom_out.txt")
    browser.close()
