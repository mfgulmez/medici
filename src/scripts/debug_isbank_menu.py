import os
import subprocess
import sys
import time
from typing import Any, TextIO

from playwright.sync_api import Page, sync_playwright

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from src.sync.browser_sync import _find_chrome_path


def safe_print(msg: Any) -> None:
    try:
        print(msg)
    except Exception:
        try:
            print(str(msg).encode("ascii", "replace").decode("ascii"))
        except Exception as _e:
            pass


def main() -> None:
    chrome_path = _find_chrome_path()
    if not chrome_path:
        safe_print("Chrome not found!")
        return

    profile_dir = os.path.join(
        os.path.dirname(__file__), "..", "..", "data", "chrome_profile_debug_menu"
    )
    output_path = os.path.join(
        os.path.dirname(__file__), "..", "..", "data", "isbank_menu_debug.html"
    )
    os.makedirs(profile_dir, exist_ok=True)

    safe_print(f"Launching Chrome: {chrome_path}")
    chrome_proc = subprocess.Popen(
        [
            chrome_path,
            "--remote-debugging-port=9225",
            f"--user-data-dir={profile_dir}",
            "--no-first-run",
            "--no-default-browser-check",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    time.sleep(3)

    with sync_playwright() as p:
        try:
            browser = p.chromium.connect_over_cdp("http://localhost:9225")
            context = browser.contexts[0] if browser.contexts else browser.new_context()
            page = context.new_page()

            safe_print("Navigating to IsBank login page...")
            page.goto(
                "https://www.isbank.com.tr/Internet/", wait_until="domcontentloaded"
            )

            safe_print("\n*** LUTFEN MANUEL GIRIS YAPIN VE ISCEP ONAYI VERIN ***")
            safe_print("Giris yapildiktan sonra script otomatik devam edecektir.")

            # Wait for login
            logged_in = False
            for _ in range(120):
                try:
                    all_text = ""
                    for pg in context.pages:
                        all_text += pg.evaluate(
                            "() => document.body ? document.body.innerText.toLowerCase() : ''"
                        )
                        for frame in pg.frames:
                            all_text += frame.evaluate(
                                "() => document.body ? document.body.innerText.toLowerCase() : ''"
                            )
                    if "vadesiz" in all_text and "hesaplarım" in all_text:
                        logged_in = True
                        safe_print("Giris algilandi!")
                        time.sleep(3)
                        break
                except Exception as _e:
                    pass
                time.sleep(2)

            if not logged_in:
                safe_print("Giris zaman asimi.")
                browser.close()
                chrome_proc.terminate()
                return

            # Find active page
            bank_page = page
            for pg in context.pages:
                if "Dashboard.aspx" in pg.url:
                    bank_page = pg
                    break

            safe_print(f"Dumping menus in page: {bank_page.url}")
            with open(output_path, "w", encoding="utf-8") as f:
                f.write("<html><body>\n")
                f.write(f"<h1>Dashboard Page: {bank_page.url}</h1>\n")

                # 1. Click Yatırım
                f.write("<h2>--- BEFORE CLICKING YATIRIM ---</h2>\n")
                _dump_all_elements(bank_page, f)

                # Try clicking Yatırım
                clicked_yatirim = False
                for target in [bank_page] + list(bank_page.frames):
                    try:
                        xpath_sel = "xpath=(//*[text()='Yatırım' or .='Yatırım'])"
                        el = target.locator(xpath_sel).first
                        if el.count() > 0:
                            safe_print("Attempting to click Yatırım...")
                            el.click(timeout=3000)
                            clicked_yatirim = True
                            time.sleep(3)
                            break
                    except Exception as e:
                        safe_print(f"Click Yatırım failed in frame: {e}")

                if clicked_yatirim:
                    f.write("<h2>--- AFTER CLICKING YATIRIM ---</h2>\n")
                    _dump_all_elements(bank_page, f)

                    # Try clicking Yatırım Fonu
                    clicked_fon = False
                    for target in [bank_page] + list(bank_page.frames):
                        try:
                            xpath_sel = (
                                "xpath=//*[text()='Yatırım Fonu' or .='Yatırım Fonu']"
                            )
                            el = target.locator(xpath_sel).first
                            if el.count() > 0:
                                safe_print("Attempting to click Yatırım Fonu...")
                                el.click(timeout=3000)
                                clicked_fon = True
                                time.sleep(3)
                                break
                        except Exception as e:
                            safe_print(f"Click Yatırım Fonu failed in frame: {e}")

                    if clicked_fon:
                        f.write("<h2>--- AFTER CLICKING YATIRIM FONU ---</h2>\n")
                        _dump_all_elements(bank_page, f)

                f.write("</body></html>\n")

            safe_print(f"HTML debug file written to: {output_path}")
            safe_print("Tarayiciyi kapatmak icin Enter'a basin...")
            input()
            browser.close()
        except Exception as err:
            safe_print(f"Hata: {err}")
        finally:
            chrome_proc.terminate()


def _dump_all_elements(page: Page, f: TextIO) -> None:
    for idx, frame in enumerate([page] + list(page.frames)):
        f.write(f"<h3>Frame {idx}: {frame.url}</h3>\n")
        try:
            html = frame.evaluate("""() => {
                let out = "";
                document.querySelectorAll('a, button, [role="button"], .menu-item-cell, .menu-item-content, li, span, div').forEach(el => {
                    const text = el.innerText ? el.innerText.trim() : "";
                    if (text.length > 0 && text.length < 80) {
                        out += `<div>Tag: ${el.tagName}, Class: ${el.className}, Text: ${text}, HTML: ${el.outerHTML.substring(0,350).replace(/</g, '&lt;')}</div><hr>`;
                    }
                });
                return out;
            }""")
            f.write(html + "\n")
        except Exception as e:
            f.write(f"<p>Error: {e}</p>\n")


if __name__ == "__main__":
    main()
