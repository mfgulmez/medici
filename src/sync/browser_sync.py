import atexit
import logging
import os
import random
import shutil
import subprocess
import time
from collections.abc import Callable
from datetime import datetime
from decimal import Decimal
from typing import Any

from src.sync.models import ParsedPortfolio

logger = logging.getLogger(__name__)

_SENSITIVE_FIELDS = {"password", "customer_id", "ISBANK_PASSWORD", "ISBANK_CUSTOMER_ID"}


class _CredentialFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        msg = str(record.msg)
        args_str = str(record.args)
        for field in _SENSITIVE_FIELDS:
            if field.lower() in msg.lower() or field.lower() in args_str.lower():
                record.msg = "[REDACTED — credential field detected in log output]"
                record.args = ()
                break
        return True


logger.addFilter(_CredentialFilter())

# Default Chrome profile directory for persistent sessions
_DEFAULT_PROFILE_DIR = os.path.join(
    os.path.dirname(__file__), "..", "..", "data", "chrome_profile"
)


def _find_chrome_path() -> str | None:
    """Auto-detect Chrome executable path on Windows and Linux."""
    candidates = [
        os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
        "/usr/bin/google-chrome",
        "/usr/bin/google-chrome-stable",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
    ]
    for path in candidates:
        if os.path.isfile(path):
            return path
    # Try 'which' / 'where' command as fallback
    chrome_in_path = (
        shutil.which("chrome")
        or shutil.which("google-chrome")
        or shutil.which("google-chrome-stable")
        or shutil.which("chromium")
        or shutil.which("chromium-browser")
    )
    if chrome_in_path:
        return chrome_in_path
    return None


def _human_delay(min_s: float = 0.3, max_s: float = 1.0) -> None:
    """Sleep for a random human-like duration."""
    time.sleep(random.uniform(min_s, max_s))


def _human_type(
    locator: Any, text: str, delay_min: int = 60, delay_max: int = 140
) -> None:
    """Type text character by character with random human-like delays."""
    for char in text:
        locator.press(char, delay=random.randint(delay_min, delay_max))
        time.sleep(random.uniform(0.02, 0.08))


class BrowserStatementScraper:
    """
    Playwright-based live browser scraper for İş Bankası İnternet Şubesi.

    Supports two modes:
    - CDP mode (default): Launches real Chrome with --remote-debugging-port, connects Playwright
      via CDP. This bypasses bot detection because it uses the real Chrome binary with real
      fingerprints (TLS/JA3, Canvas, WebGL).
    - Stealth mode (fallback): Uses Playwright's own Chromium with playwright-stealth patches
      and persistent context for session reuse.

    Auto-fills TCKN and Password with human-like typing, focuses CAPTCHA box for user input,
    waits for 2FA phone approval, and scrapes Accounts (Cash/Gold) & Portfolio (Funds).
    """

    def __init__(
        self,
        customer_id: str = "",
        password: str = "",
        headless: bool = False,
        browser_mode: str = "cdp",
        chrome_profile_dir: str = "",
    ):
        self.customer_id = customer_id
        self.password = password
        self.headless = headless
        self.browser_mode = browser_mode  # "cdp" or "stealth"
        self.chrome_profile_dir = chrome_profile_dir or os.path.abspath(
            _DEFAULT_PROFILE_DIR
        )
        self._chrome_process: subprocess.Popen[bytes] | None = None
        atexit.register(self._cleanup_chrome)

    def _parse_turkish_number(self, val_str: str) -> Decimal:
        from src.core.utils import parse_turkish_number

        return parse_turkish_number(str(val_str))

    def _extract_all_text(self, context: Any) -> str:
        """Extracts text from all open pages and nested iframes in browser context."""
        texts = []
        js_extract = """
        () => {
            let res = [];
            if (document.body && document.body.innerText) {
                res.push(document.body.innerText);
            }
            document.querySelectorAll('iframe').forEach(f => {
                try {
                    if (f.contentDocument && f.contentDocument.body && f.contentDocument.body.innerText) {
                        res.push(f.contentDocument.body.innerText);
                    } else if (f.getAttribute('srcdoc')) {
                        let parser = new DOMParser();
                        let doc = parser.parseFromString(f.getAttribute('srcdoc'), 'text/html');
                        if (doc && doc.body && doc.body.innerText) {
                            res.push(doc.body.innerText);
                        }
                    }
                } catch (e) {}
            });
            return res.join('\\n\\n');
        }
        """
        for pg in context.pages:
            try:
                t = pg.evaluate(js_extract)
                if t:
                    texts.append(t)
            except Exception as _e:
                pass

            for frame in pg.frames:
                try:
                    ft = frame.evaluate(js_extract)
                    if ft and ft not in texts:
                        texts.append(ft)
                except Exception as _e:
                    pass
        return "\n".join(texts)

    def _launch_chrome_cdp(self, port: int = 9222) -> bool:
        """Launch real Chrome with remote debugging enabled."""
        chrome_path = _find_chrome_path()
        if not chrome_path:
            logger.warning("Chrome bulunamadı, stealth moduna düşülüyor.")
            return False

        os.makedirs(self.chrome_profile_dir, exist_ok=True)

        try:
            self._chrome_process = subprocess.Popen(
                [
                    chrome_path,
                    f"--remote-debugging-port={port}",
                    f"--user-data-dir={self.chrome_profile_dir}",
                    "--no-first-run",
                    "--no-default-browser-check",
                    "--disable-default-apps",
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            # Wait for Chrome to start and open the debug port
            time.sleep(3)
            return True
        except Exception as e:
            logger.error(f"Chrome başlatılamadı: {e}")
            return False

    def _cleanup_chrome(self) -> None:
        """Terminate the Chrome process we launched."""
        if self._chrome_process:
            try:
                self._chrome_process.terminate()
                self._chrome_process.wait(timeout=5)
            except Exception:
                try:
                    self._chrome_process.kill()
                except Exception as _e:
                    pass
            self._chrome_process = None

    def _connect_cdp(self, p: Any, port: int = 9222) -> tuple[Any, Any, Any]:
        """Connect to Chrome via CDP and return (browser, context, page)."""
        browser = p.chromium.connect_over_cdp(f"http://localhost:{port}")
        context = (
            browser.contexts[0]
            if browser.contexts
            else browser.new_context(viewport={"width": 1280, "height": 800})
        )
        page = context.new_page()
        return browser, context, page

    def _launch_stealth(self, p: Any) -> tuple[Any, Any, Any]:
        """Launch Playwright Chromium with stealth patches and persistent context."""
        os.makedirs(self.chrome_profile_dir, exist_ok=True)

        try:
            context = p.chromium.launch_persistent_context(
                user_data_dir=self.chrome_profile_dir,
                headless=self.headless,
                viewport={"width": 1280, "height": 800},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                ],
                ignore_default_args=["--enable-automation"],
            )
        except Exception as e:
            err_str = str(e)
            if "Executable doesn't exist" in err_str or "playwright install" in err_str:
                logger.warning(
                    "[BrowserScraper] ⚠️ Playwright Chromium tarayıcısı eksik. Otomatik indiriliyor..."
                )
                import subprocess
                import sys

                subprocess.run(
                    [sys.executable, "-m", "playwright", "install", "chromium"],
                    check=True,
                )
                logger.info(
                    "[BrowserScraper] ✅ Chromium başarıyla indirildi, yeniden başlatılıyor..."
                )
                context = p.chromium.launch_persistent_context(
                    user_data_dir=self.chrome_profile_dir,
                    headless=self.headless,
                    viewport={"width": 1280, "height": 800},
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
                    args=[
                        "--disable-blink-features=AutomationControlled",
                        "--no-sandbox",
                        "--disable-dev-shm-usage",
                    ],
                    ignore_default_args=["--enable-automation"],
                )
            else:
                raise

        # Apply stealth patches if available
        try:
            from playwright_stealth import stealth_sync

            for pg in context.pages:
                stealth_sync(pg)
            logger.info("playwright-stealth uygulandı")
        except ImportError:
            logger.warning(
                "playwright-stealth yüklü değil, temel anti-detection kullanılıyor"
            )
            # Fallback: basic anti-detection
            context.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]});
                Object.defineProperty(navigator, 'languages', {get: () => ['tr-TR', 'tr', 'en-US', 'en']});
                window.chrome = {runtime: {}};
            """)

        page = context.pages[0] if context.pages else context.new_page()
        return None, context, page  # No separate browser object for persistent context

    def _fill_credentials(
        self, context: Any, update_status: Callable[[str], None]
    ) -> bool:
        """Find and fill login fields with human-like typing. Returns True if filled."""
        filled = False
        has_captcha = False
        fill_start = time.time()

        if not (self.customer_id or self.password):
            return False

        update_status("Giriş kutuları taranıyor ve dolduruluyor...")

        while time.time() - fill_start < 20 and not filled:
            # Collect all targets: pages + their frames
            all_targets = []
            for pg in context.pages:
                all_targets.append(pg)
                all_targets.extend(pg.frames)

            for target in all_targets:
                try:
                    cust_field = target.query_selector(
                        "input[placeholder*='Müşteri'], input[placeholder*='TCKN'], "
                        "input[id*='Musteri'], input[id*='tckn'], "
                        "input[placeholder*='YKN'], input[name*='Musteri'], "
                        "input[name*='tckn']"
                    )
                    pass_field = target.query_selector(
                        "input[placeholder*='Şifre'], input[type='password'], "
                        "input[name*='pass'], input[id*='pass']"
                    )
                    captcha_field = target.query_selector(
                        "input[placeholder*='Doğrulama'], input[name*='captcha'], "
                        "input[id*='captcha'], input[placeholder*='doğrulama']"
                    )

                    if cust_field and self.customer_id:
                        # Click to focus, clear, then type like a human
                        cust_field.click()
                        _human_delay(0.3, 0.6)
                        # Triple-click to select all, then delete
                        cust_field.click(click_count=3)
                        cust_field.press("Backspace")
                        _human_delay(0.2, 0.4)
                        # Type character by character with random delays
                        _human_type(cust_field, self.customer_id)
                        _human_delay(0.1, 0.3)
                        # Tab to next field (like a real user)
                        cust_field.press("Tab")
                        filled = True
                        _human_delay(0.4, 0.8)

                    if pass_field and self.password:
                        pass_field.click()
                        _human_delay(0.2, 0.5)
                        pass_field.click(click_count=3)
                        pass_field.press("Backspace")
                        _human_delay(0.2, 0.4)
                        _human_type(pass_field, self.password)
                        _human_delay(0.1, 0.3)
                        pass_field.press("Tab")
                        filled = True
                        _human_delay(0.3, 0.6)

                    if captcha_field:
                        captcha_field.click()
                        has_captcha = True

                    if filled:
                        break
                except Exception as _e:
                    pass
            time.sleep(1)

        if filled:
            if has_captcha:
                update_status(
                    "🔑 TCKN ve Şifreniz otomatik dolduruldu! Lütfen ekrandaki Doğrulama Kodunu yazıp Giriş'e basın..."
                )
            else:
                update_status(
                    "🔑 Bilgiler dolduruldu! Lütfen Giriş'e basıp İşCep Onayını verin..."
                )
        else:
            update_status(
                "🔑 Lütfen TCKN/Şifrenizi ve Doğrulama Kodunu girip İşCep Onayını verin..."
            )

        if filled:
            # Zero out credentials in memory as soon as typing is complete
            self.password = ""
            self.customer_id = ""

        return filled

    def _wait_for_login(
        self, context: Any, update_status: Callable[[str], None], max_wait: int = 180
    ) -> bool:
        """Wait for successful login detection. Returns True if logged in."""
        start_time = time.time()

        while time.time() - start_time < max_wait:
            try:
                all_text = self._extract_all_text(context).lower()
                for pg in context.pages:
                    curr_url = pg.url.lower()
                    if any(
                        k in all_text
                        for k in [
                            "vadesiz",
                            "yatırım",
                            "portföy",
                            "bakiye",
                            "çıkış",
                            "güvenli çıkış",
                            "hesaplarım",
                            "varlıklarım",
                        ]
                    ) or (
                        "isbank.com.tr" in curr_url
                        and "internet/" not in curr_url
                        and curr_url != "https://www.isbank.com.tr/"
                    ):
                        update_status(
                            "✅ Giriş algılandı! Hesaplar ve varlıklar taranıyor..."
                        )
                        return True
            except Exception as _e:
                pass
            time.sleep(2)

        return False

    def _dump_navigation(self, context: Any, output_file: Any) -> None:
        """Dump all page URLs, links, and menu items for diagnostics."""
        output_file.write("\n=== PAGE URLs ===\n")
        for idx, pg in enumerate(context.pages):
            output_file.write(f"Page {idx}: {pg.url}\n")

        for pg in context.pages:
            output_file.write(f"\n=== LINKS in {pg.url} ===\n")
            try:
                items = pg.evaluate("""() => {
                    const results = [];
                    document.querySelectorAll('a[href]').forEach(a => {
                        const text = a.innerText?.trim();
                        if (text && text.length > 1 && text.length < 100) {
                            results.push({text: text, href: a.href});
                        }
                    });
                    return results.slice(0, 80);
                }""")
                for item in items:
                    output_file.write(
                        f"  [{item.get('text', '')}] -> {item.get('href', '')}\n"
                    )
            except Exception as _e:
                pass

            for fidx, frame in enumerate(pg.frames):
                try:
                    frame_items = frame.evaluate("""() => {
                        const results = [];
                        document.querySelectorAll('a[href]').forEach(a => {
                            const text = a.innerText?.trim();
                            if (text && text.length > 1 && text.length < 100) {
                                results.push({text: text, href: a.href});
                            }
                        });
                        return results.slice(0, 50);
                    }""")
                    if frame_items:
                        output_file.write(
                            f"\n=== FRAME {fidx} LINKS ({frame.url}) ===\n"
                        )
                        for item in frame_items:
                            output_file.write(
                                f"  [{item.get('text', '')}] -> {item.get('href', '')}\n"
                            )
                except Exception as _e:
                    pass

    def _js_click_by_id(
        self, target: Any, element_id: str, timeout: float = 3.0
    ) -> bool:
        """Click a DOM element by its ID using JavaScript. Works even if element is not visible.
        Returns True if the element was found and clicked."""
        try:
            result = target.evaluate(
                """(id) => {
                const el = document.getElementById(id);
                if (!el) return false;
                el.scrollIntoView({behavior: 'instant', block: 'center'});
                el.click();
                return true;
            }""",
                element_id,
            )
            return bool(result)
        except Exception as e:
            logger.debug(f"JS click by ID '{element_id}' failed: {e}")
            return False

    def _js_click_by_text(
        self, target: Any, text: str, tag_filter: str | None = None
    ) -> bool:
        """Click a DOM element by its text content using JavaScript.
        Optionally filter by tag name. Works even if element is not visible."""
        try:
            tag_cond = (
                f"&& node.tagName === '{tag_filter.upper()}'" if tag_filter else ""
            )
            result = target.evaluate(
                f"""(params) => {{
                const text = params.text;
                const tagCond = params.tagCond;
                const walker = document.createTreeWalker(
                    document.body, NodeFilter.SHOW_ELEMENT, null, false
                );
                let node;
                while (node = walker.nextNode()) {{
                    const nodeText = node.textContent?.trim();
                    if (nodeText === text {tag_cond}) {{
                        node.scrollIntoView({{behavior: 'instant', block: 'center'}});
                        node.click();
                        return true;
                    }}
                }}
                return false;
            }}""",
                {"text": text, "tagCond": tag_filter or ""},
            )
            return bool(result)
        except Exception as e:
            logger.debug(f"JS click by text '{text}' failed: {e}")
            return False

    def _open_side_menu(self, context: Any) -> bool:
        """Try to open the left side menu panel by clicking the hamburger icon."""
        for pg in context.pages:
            targets = [pg] + list(pg.frames)
            for target in targets:
                try:
                    opened = target.evaluate("""() => {
                        // Try 1: İşBank specific hamburger button (from DOM debug)
                        const isbankSelectors = [
                            '.main-header-menu-button',
                            '[class*="main-header-menu"]'
                        ];
                        for (const sel of isbankSelectors) {
                            const el = document.querySelector(sel);
                            if (el) {
                                el.click();
                                return 'isbank-menu:' + sel;
                            }
                        }
                        
                        // Try 2: Generic hamburger icon selectors
                        const selectors = [
                            '.hamburger-menu', '.hamburger', '.menu-toggle',
                            '.nav-toggle', '.sidebar-toggle', '.menu-icon',
                            '[class*="hamburger"]', '[class*="menu-toggle"]',
                            '.menu-btn', '#menuToggle', '#hamburgerMenu'
                        ];
                        for (const sel of selectors) {
                            const el = document.querySelector(sel);
                            if (el) {
                                el.click();
                                return 'hamburger:' + sel;
                            }
                        }
                        
                        // Try 3: Check if menu is already visible
                        const mainMenu = document.getElementById('MM_YATIRIM__03_');
                        if (mainMenu) {
                            const rect = mainMenu.getBoundingClientRect();
                            if (rect.width > 0 && rect.height > 0) {
                                return 'already-visible';
                            }
                        }
                        
                        // Try 4: Force the mainMenu's parent container visible via CSS
                        const menuContainer = document.querySelector('.mainMenu, .main-menu, [class*="mainMenu"], #mainMenuContainer, .menu-container');
                        if (menuContainer) {
                            menuContainer.style.display = 'block';
                            menuContainer.style.visibility = 'visible';
                            menuContainer.style.opacity = '1';
                            menuContainer.style.left = '0px';
                            menuContainer.style.transform = 'translateX(0)';
                            menuContainer.classList.remove('hidden', 'closed', 'collapsed');
                            return 'forced-visible';
                        }
                        
                        return null;
                    }""")
                    if opened:
                        logger.info(f"[BrowserScraper] Side menu opened via: {opened}")
                        return True
                except Exception as e:
                    logger.debug(f"Error opening side menu in {target.url}: {e}")
        return False

    def _navigate_to_portfolio(
        self, context: Any, update_status: Callable[[str], None]
    ) -> bool:
        """Navigate to Yatırım > Yatırım Fonu > Fon Portföyüm(Yeni) using exact DOM IDs.
        Returns True if navigation succeeded."""

        # Known DOM IDs from isbank_menu_debug.html analysis:
        MENU_IDS = {
            "yatirim": "MM_YATIRIM__03_",
            "yatirim_fonu": "SM_YATIRIM_FONU__03_02_",
            "fon_portfolyo": "InvestmentFunds.InvestmentFundPortfolio.Steps.InvestmentFundPortfolioMenuRequest__03_02_13_",
        }

        # Alternative portfolio keywords to try if exact ID fails
        PORTFOLIO_KEYWORDS = [
            "Fon Portföyüm(Yeni)",
            "Fon Portföyüm",
            "Portföyüm",
            "Yatırım Fonu Portföyüm",
        ]

        # Step 0: Try to open the side menu panel
        update_status("🔍 Sol menü paneli açılıyor...")
        self._open_side_menu(context)
        time.sleep(1)

        # Step 1: Click 'Yatırım' main menu item
        update_status("🔍 'Yatırım' menüsüne gidiliyor...")
        yatirim_clicked = False

        for pg in context.pages:
            targets = [pg] + list(pg.frames)
            for target in targets:
                # Method A: Click by known ID
                if self._js_click_by_id(target, MENU_IDS["yatirim"]):
                    logger.info(
                        f"[BrowserScraper] ✅ Clicked 'Yatırım' by ID: {MENU_IDS['yatirim']}"
                    )
                    yatirim_clicked = True
                    break

                # Method B: Try by class 'mainMenuItem' with text containing Yatırım
                try:
                    clicked = target.evaluate("""() => {
                        const items = document.querySelectorAll('.mainMenuItem, [class*="mainMenu"]');
                        for (const item of items) {
                            const text = item.textContent?.trim();
                            if (text && text.startsWith('Yatırım')) {
                                item.click();
                                return true;
                            }
                        }
                        return false;
                    }""")
                    if clicked:
                        logger.info(
                            "[BrowserScraper] ✅ Clicked 'Yatırım' by class selector"
                        )
                        yatirim_clicked = True
                        break
                except Exception as _e:
                    pass
            if yatirim_clicked:
                break

        if not yatirim_clicked:
            update_status("❌ 'Yatırım' menüsü bulunamadı veya tıklanamadı.")
            return False

        update_status("✅ 'Yatırım' menüsüne tıklandı. Alt menü açılıyor...")
        time.sleep(2)

        # Step 2: Click 'Yatırım Fonu' submenu to expand it
        fonu_clicked = False
        for pg in context.pages:
            targets = [pg] + list(pg.frames)
            for target in targets:
                # Method A: Click by known ID
                if self._js_click_by_id(target, MENU_IDS["yatirim_fonu"]):
                    logger.info(
                        f"[BrowserScraper] ✅ Clicked 'Yatırım Fonu' by ID: {MENU_IDS['yatirim_fonu']}"
                    )
                    fonu_clicked = True
                    break

                # Method B: Click by subMenuItemTitle text
                try:
                    clicked = target.evaluate("""() => {
                        const titles = document.querySelectorAll('.subMenuItemTitle, .subMenuItem');
                        for (const el of titles) {
                            const text = el.textContent?.trim();
                            if (text && text.startsWith('Yatırım Fonu')) {
                                el.click();
                                return true;
                            }
                        }
                        return false;
                    }""")
                    if clicked:
                        logger.info(
                            "[BrowserScraper] ✅ Clicked 'Yatırım Fonu' by class selector"
                        )
                        fonu_clicked = True
                        break
                except Exception as _e:
                    pass
            if fonu_clicked:
                break

        if not fonu_clicked:
            update_status("⚠️ 'Yatırım Fonu' alt menüsü bulunamadı.")
            # Don't return False — still try to find portfolio directly
        else:
            time.sleep(1.5)

        # Step 3: Click 'Fon Portföyüm(Yeni)'
        portfoy_clicked = False
        for pg in context.pages:
            targets = [pg] + list(pg.frames)
            for target in targets:
                # Method A: Click by known ID
                if self._js_click_by_id(target, MENU_IDS["fon_portfolyo"]):
                    logger.info(
                        "[BrowserScraper] ✅ Clicked 'Fon Portföyüm(Yeni)' by ID"
                    )
                    portfoy_clicked = True
                    break

                # Method B: Try by text content with each keyword
                for keyword in PORTFOLIO_KEYWORDS:
                    try:
                        clicked = target.evaluate(
                            """(keyword) => {
                            // Search in thirdMenuLink anchors and their children
                            const links = document.querySelectorAll('.thirdMenuLink, .thirdMenuLink div, a[class*="Menu"] div');
                            for (const el of links) {
                                if (el.textContent?.trim() === keyword) {
                                    el.click();
                                    return true;
                                }
                            }
                            // Broader search
                            const all = document.querySelectorAll('*');
                            for (const el of all) {
                                if (el.children.length === 0 && el.textContent?.trim() === keyword) {
                                    el.click();
                                    return true;
                                }
                            }
                            return false;
                        }""",
                            keyword,
                        )
                        if clicked:
                            logger.info(
                                f"[BrowserScraper] ✅ Clicked portfolio link '{keyword}' by text"
                            )
                            portfoy_clicked = True
                            break
                    except Exception as _e:
                        pass
                if portfoy_clicked:
                    break
            if portfoy_clicked:
                break

        if portfoy_clicked:
            update_status(
                "✅ 'Fon Portföyüm(Yeni)' sayfasına gidildi. Veriler yükleniyor..."
            )
            time.sleep(5)
            return True
        else:
            update_status(
                "⚠️ Portföy sayfasına ulaşılamadı. Mevcut sayfa verileri okunacak."
            )
            return False

    def _navigate_to_accounts(
        self, context: Any, update_status: Callable[[str], None]
    ) -> bool:
        """Navigate to Hesaplarım > Hesap Bilgilerim to get cash balance.
        Returns True if navigation succeeded."""

        MENU_IDS = {
            "hesaplar": "MM_HESAPLAR__01_",
            "hesap_bilgilerim": "AccountOperations.AccountShowOperationsOpenBanking.Steps.AccountShowOperationsMenuRequest__01_01_",
        }

        # Step 0: Open side menu
        update_status("🔍 Sol menü paneli açılıyor (Hesaplarım)...")
        self._open_side_menu(context)
        time.sleep(1)

        # Step 1: Click 'Hesaplarım' main menu item
        update_status("🏦 'Hesaplarım' menüsüne gidiliyor...")
        hesap_clicked = False

        for pg in context.pages:
            targets = [pg] + list(pg.frames)
            for target in targets:
                if self._js_click_by_id(target, MENU_IDS["hesaplar"]):
                    logger.info(
                        f"[BrowserScraper] ✅ Clicked 'Hesaplarım' by ID: {MENU_IDS['hesaplar']}"
                    )
                    hesap_clicked = True
                    break

                # Fallback: class selector
                try:
                    clicked = target.evaluate("""() => {
                        const items = document.querySelectorAll('.mainMenuItem, [class*="mainMenu"]');
                        for (const item of items) {
                            const text = item.textContent?.trim();
                            if (text === 'Hesaplarım') {
                                item.click();
                                return true;
                            }
                        }
                        return false;
                    }""")
                    if clicked:
                        logger.info(
                            "[BrowserScraper] ✅ Clicked 'Hesaplarım' by class selector"
                        )
                        hesap_clicked = True
                        break
                except Exception as _e:
                    pass
            if hesap_clicked:
                break

        if not hesap_clicked:
            update_status("⚠️ 'Hesaplarım' menüsü bulunamadı.")
            return False

        update_status("✅ 'Hesaplarım' menüsüne tıklandı. Hesap Bilgilerim açılıyor...")
        time.sleep(2)

        # Step 2: Click 'Hesap Bilgilerim'
        bilgi_clicked = False
        for pg in context.pages:
            targets = [pg] + list(pg.frames)
            for target in targets:
                if self._js_click_by_id(target, MENU_IDS["hesap_bilgilerim"]):
                    logger.info("[BrowserScraper] ✅ Clicked 'Hesap Bilgilerim' by ID")
                    bilgi_clicked = True
                    break

                # Fallback: text search
                try:
                    clicked = target.evaluate("""() => {
                        const items = document.querySelectorAll('.subMenuItem, .subMenuItemTitle, .secondMenuLink');
                        for (const el of items) {
                            if (el.textContent?.trim() === 'Hesap Bilgilerim') {
                                el.click();
                                return true;
                            }
                        }
                        return false;
                    }""")
                    if clicked:
                        logger.info(
                            "[BrowserScraper] ✅ Clicked 'Hesap Bilgilerim' by text"
                        )
                        bilgi_clicked = True
                        break
                except Exception as _e:
                    pass
            if bilgi_clicked:
                break

        if bilgi_clicked:
            update_status("✅ 'Hesap Bilgilerim' sayfasına gidildi. Bakiye okunuyor...")
            time.sleep(5)
            return True
        else:
            update_status("⚠️ 'Hesap Bilgilerim' bulunamadı.")
            return False

    def _extract_cash_from_page(self, context: Any) -> Decimal:
        """Extract Vadesiz TL cash balance from the current page text."""
        import re

        text = self._extract_all_text(context)
        # Normalize DOM-fragmented balances and numbers (e.g. "563 . 19 TL" -> "563.19 TL")
        text = re.sub(
            r"(\d+)\s*[\r\n]*\s*([.,])\s*[\r\n]*\s*(\d{2})\s*[\r\n]*\s*(TL|USD|EUR|XAU|GBP)\b",
            r"\1\2\3 \4",
            text,
            flags=re.IGNORECASE,
        )
        text = re.sub(r"(\d+)\s+([.,])\s+(\d+)", r"\1\2\3", text)
        lines = [line.strip() for line in text.split("\n") if line.strip()]

        cash_balance = Decimal("0")

        for idx, line in enumerate(lines):
            line_lower = line.lower()
            # Look for Vadesiz TL account lines
            if any(
                k in line_lower
                for k in [
                    "vadesiz tl",
                    "kullanılabilir bakiye",
                    "cari bakiye",
                    "vadesiz bakiye",
                    "serbest nakit",
                    "nakit bakiye",
                    "kullanılabilir",
                ]
            ):
                # Search nearby lines for a TL amount
                start_i = max(0, idx - 2)
                end_i = min(len(lines), idx + 5)
                for cl in lines[start_i:end_i]:
                    if "tl" in cl.lower() or re.search(r"[\d.,]+", cl):
                        matches = re.findall(r"[\d\.]+,\d{2}", cl)
                        if not matches:
                            matches = re.findall(r"[\d.,]+", cl)
                        for m in matches:
                            parsed = self._parse_turkish_number(m)
                            if parsed > cash_balance and parsed < Decimal("100000000"):
                                cash_balance = parsed
                if cash_balance > 0:
                    break

        logger.info("[BrowserScraper] Extracted cash balance successfully")
        logger.debug(f"[BrowserScraper] Extracted cash balance: {cash_balance} TL")
        return cash_balance

    def _dump_raw_text(
        self, context: Any, update_status: Callable[[str], None], label: str = ""
    ) -> None:
        """Dump raw text from all pages/frames to a diagnostics file."""
        suffix = f"_{label}" if label else ""
        dump_path = os.path.join(
            os.path.dirname(__file__),
            "..",
            "..",
            "data",
            f"isbank_raw_dump{suffix}.txt",
        )
        try:
            os.makedirs(os.path.dirname(dump_path), exist_ok=True)
            with open(dump_path, "w", encoding="utf-8") as f:
                f.write(
                    f"=== İşBank Raw Page Dump - {label} ({datetime.now().isoformat()}) ===\n\n"
                )

                self._dump_navigation(context, f)

                for idx, pg in enumerate(context.pages):
                    f.write(
                        f"\n{'=' * 60}\n=== PAGE {idx} TEXT: {pg.url} ===\n{'=' * 60}\n"
                    )
                    try:
                        text = pg.evaluate(
                            "() => document.body ? document.body.innerText : ''"
                        )
                        f.write(text + "\n")
                    except Exception as e:
                        f.write(f"Error: {e}\n")

                    for fidx, frame in enumerate(pg.frames):
                        try:
                            ft = frame.evaluate(
                                "() => document.body ? document.body.innerText : ''"
                            )
                            if ft and ft.strip():
                                f.write(f"\n--- FRAME {fidx} TEXT ({frame.url}) ---\n")
                                f.write(ft + "\n")
                        except Exception as _e:
                            pass

            update_status(
                f"📝 Ham sayfa verisi kaydedildi: data/isbank_raw_dump{suffix}.txt"
            )
            logger.info(f"Raw page dump saved to {dump_path}")
        except Exception as e:
            logger.warning(f"Could not dump raw text: {e}")

    def _expand_investment_account_row(self, context: Any) -> bool:
        """Safely expand ONLY the Yatırım TL / Investment account row on Hesaplarım page.
        Returns True if the row was expanded (expander clicked)."""
        import time

        for pg in context.pages:
            targets = [pg] + list(pg.frames)
            for target in targets:
                try:
                    # Step 1: Use robust JS to find the correct row/arrow and inject IDs
                    found = target.evaluate("""() => {
                        const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_ELEMENT, null, false);
                        let node;
                        while (node = walker.nextNode()) {
                            const text = node.textContent?.trim();
                            if (text === 'Yatırım TL') {
                                let container = node.closest('.data-list-table-row, tr, li, .account-row, .grid-row');
                                if (!container) continue;
                                container.id = 'my-investment-row';
                                
                                for (let depth = 0; depth < 10 && container; depth++) {
                                    // Specifically target the real arrow container, avoiding 'data-list-table-options-arrow'
                                    const expander = container.querySelector('.data-list-arrow-container, .data-list-arrow, .datalist-opened-row-arrow');
                                    if (expander) {
                                        expander.id = 'my-investment-arrow';
                                        break;
                                    }
                                    container = container.parentElement;
                                }
                                return true;
                            }
                        }
                        return false;
                    }""")

                    if found:
                        # Step 2: Try multiple click strategies and verify expansion
                        click_targets = [
                            ("#my-investment-row", False),
                            ("#my-investment-arrow", False),
                            ("#my-investment-row", True),
                            ("#my-investment-arrow", True),
                        ]

                        for selector, force in click_targets:
                            try:
                                target.locator(selector).click(
                                    timeout=1000, force=force
                                )
                                time.sleep(1.5)  # Wait for accordion animation

                                # Verify if it expanded by checking if Hesap Detayı is VISIBLE in this row
                                is_expanded = target.evaluate("""() => {
                                    const row = document.getElementById('my-investment-row');
                                    if (!row) return false;
                                    const btns = row.querySelectorAll('.data-list-expanded-button, a, button, span, div');
                                    for (const b of btns) {
                                        if (b.textContent && b.textContent.trim() === 'Hesap Detayı' && b.offsetParent !== null) return true;
                                    }
                                    return false;
                                }""")

                                if is_expanded:
                                    logger.info(
                                        f"[BrowserScraper] ✅ Safely expanded Investment Account row via {selector} (force={force})"
                                    )
                                    return True
                            except Exception as _e:
                                pass

                        logger.debug(
                            "Tried all click targets, but row did not expand on this frame."
                        )
                except Exception as _e:
                    pass
        return False

    def _click_hesap_detayi(self, context: Any) -> bool:
        """After expanding the investment row, wait for the 'Hesap Detayı' button to appear and click it.
        Returns True if clicked successfully."""
        import time

        # Give the row expansion animation a moment to reveal the buttons in the DOM
        time.sleep(2)

        for pg in context.pages:
            targets = [pg] + list(pg.frames)
            for target in targets:
                try:
                    # Step 1: Inject ID into the exact button inside the Yatırım row via JS
                    found = target.evaluate("""() => {
                        const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_ELEMENT, null, false);
                        let node;
                        while (node = walker.nextNode()) {
                            const text = node.textContent?.trim();
                            if (text === 'Yatırım TL') {
                                let container = node.closest('.data-list-table-row, tr, li, .account-row, .grid-row');
                                if (!container) continue;
                                
                                // Look for the 'Hesap Detayı' button strictly INSIDE this specific row
                                const candidates = container.querySelectorAll('.data-list-expanded-button, a, button, span, div');
                                for (const el of candidates) {
                                    if (el.textContent && el.textContent.trim() === 'Hesap Detayı' && el.offsetParent !== null) {
                                        el.id = 'my-hesap-detayi-btn';
                                        return true;
                                    }
                                }
                            }
                        }
                        return false;
                    }""")

                    if found:
                        # Step 2: Native Playwright click with force=True to bypass actionability checks
                        target.locator("#my-hesap-detayi-btn").click(
                            timeout=5000, force=True
                        )
                        logger.info(
                            "[BrowserScraper] ✅ Clicked 'Hesap Detayı' button exactly via native injected ID click (forced)"
                        )
                        return True
                except Exception as _e:
                    pass
        logger.debug("Could not click Hesap Detayı on any frame.")
        return False

    def _extract_investment_detail_from_iframe(self, context: Any) -> str:
        """Extract text from the 'icerik' iframe's srcdoc content.
        The investment detail page loads into iframe#icerik as srcdoc HTML."""
        for pg in context.pages:
            targets = [pg] + list(pg.frames)
            for target in targets:
                try:
                    text = target.evaluate("""() => {
                        // Method 1: Try to read srcdoc from iframe#icerik
                        const iframe = document.getElementById('icerik');
                        if (iframe) {
                            // Try contentDocument first (same-origin)
                            try {
                                if (iframe.contentDocument && iframe.contentDocument.body) {
                                    const t = iframe.contentDocument.body.innerText;
                                    if (t && t.trim().length > 50) return t;
                                }
                            } catch(e) {}
                            
                            // Try srcdoc attribute
                            const srcdoc = iframe.getAttribute('srcdoc');
                            if (srcdoc && srcdoc.length > 100) {
                                const parser = new DOMParser();
                                const doc = parser.parseFromString(srcdoc, 'text/html');
                                if (doc && doc.body) {
                                    return doc.body.innerText || doc.body.textContent || '';
                                }
                            }
                        }
                        
                        // Method 2: Check all iframes
                        const iframes = document.querySelectorAll('iframe');
                        for (const f of iframes) {
                            try {
                                if (f.contentDocument && f.contentDocument.body) {
                                    const t = f.contentDocument.body.innerText;
                                    if (t && t.includes('Mevcut Adet')) return t;
                                }
                            } catch(e) {}
                            const sd = f.getAttribute('srcdoc');
                            if (sd && sd.includes('Mevcut Adet')) {
                                const parser = new DOMParser();
                                const doc = parser.parseFromString(sd, 'text/html');
                                if (doc && doc.body) return doc.body.innerText || '';
                            }
                        }
                        
                        return '';
                    }""")
                    if text and len(str(text).strip()) > 50:
                        logger.info(
                            f"[BrowserScraper] ✅ Extracted investment detail text ({len(str(text))} chars) from iframe"
                        )
                        return str(text)
                except Exception as e:
                    logger.debug(f"Could not extract iframe text: {e}")

        # Fallback: also check playwright frames
        for pg in context.pages:
            for frame in pg.frames:
                try:
                    ft = frame.evaluate(
                        "() => document.body ? document.body.innerText : ''"
                    )
                    if ft and "Mevcut Adet" in ft:
                        logger.info(
                            f"[BrowserScraper] ✅ Extracted investment detail text ({len(str(ft))} chars) from playwright frame"
                        )
                        return str(ft)
                except Exception as _e:
                    pass
        return ""

    def _scan_portfolio(
        self, context: Any, update_status: Callable[[str], None]
    ) -> tuple[list[Any], Decimal]:
        """Scan portfolio and account data:
        1. Read cash balance from Hesaplarım > Hesap Bilgilerim
        2. Expand Yatırım TL row and click 'Hesap Detayı' to open investment detail iframe
        3. Read all holdings (funds + stocks) from the detail iframe
        4. FALLBACK: If step 2-3 fail, navigate to Fon Portföyüm(Yeni)
        Returns (holdings, cash_balance).
        """
        from src.sync.text_parser import TextStatementParser

        text_parser = TextStatementParser()
        seen_codes = set()
        holdings = []
        cash_balance = Decimal("0")

        # ═══ Step 1: Open Hesaplarım > Hesap Bilgilerim for Cash & Account Info ═══
        update_status("🏦 'Hesaplarım > Hesap Bilgilerim' ekranı açılıyor...")
        nav_ok = self._navigate_to_accounts(context, update_status)

        if nav_ok:
            time.sleep(2)
            # Read cash + GLD from accounts page (before clicking Hesap Detayı)
            current_text = self._extract_all_text(context)
            parsed = text_parser.parse_text_statement(current_text)

            if parsed.cash_balance > 0:
                cash_balance = parsed.cash_balance
                update_status(f"💰 Vadesiz TL bakiye: {cash_balance:,.2f} TL")

            for h in parsed.holdings:
                if h.asset_code not in seen_codes:
                    holdings.append(h)
                    seen_codes.add(h.asset_code)
                    update_status(f"Bulunan Varlık: {h.asset_code} ({h.quantity} adet)")

            # ═══ Step 2: Expand Yatırım TL row → Click Hesap Detayı ═══
            update_status("📊 Yatırım hesap detayı açılıyor...")
            expanded = self._expand_investment_account_row(context)
            if expanded:
                time.sleep(2)  # Wait for action buttons to appear

                detail_clicked = self._click_hesap_detayi(context)
                if detail_clicked:
                    time.sleep(5)  # Wait for iframe content to load
                    self._dump_raw_text(context, update_status, label="hesaplar")

                    # ═══ Step 3: Extract holdings from investment detail iframe ═══
                    detail_text = self._extract_investment_detail_from_iframe(context)
                    if detail_text and (
                        "Mevcut Adet" in detail_text or "Fon Kodu" in detail_text
                    ):
                        update_status("✅ Yatırım hesap detayı okundu!")
                        parsed_detail = text_parser.parse_text_statement(detail_text)
                        for h in parsed_detail.holdings:
                            if h.asset_code not in seen_codes:
                                holdings.append(h)
                                seen_codes.add(h.asset_code)
                                update_status(
                                    f"Bulunan Varlık: {h.asset_code} ({h.quantity} adet)"
                                )
                    else:
                        update_status("⚠️ Yatırım hesap detayı içeriği okunamadı.")
                else:
                    update_status("⚠️ 'Hesap Detayı' butonu tıklanamadı.")
            else:
                update_status("⚠️ Yatırım hesabı satırı genişletilemedi.")

        # Check if we got detailed fund/equity symbols (excluding GLD/YATIRIM summary)
        has_detailed_symbols = any(
            h.asset_code not in ("GLD", "YATIRIM") for h in holdings
        )

        # ═══ Step 4 (FALLBACK): If detailed symbols missing, try Fon Portföyüm(Yeni) ═══
        if not has_detailed_symbols:
            update_status(
                "🔍 Fallback: Detaylı fon sembolleri okunuyor (Yatırım > Fon Portföyüm)..."
            )
            if self._navigate_to_portfolio(context, update_status):
                self._dump_raw_text(context, update_status, label="portfolio")
                scan_start = time.time()
                while time.time() - scan_start < 10:
                    try:
                        p_text = self._extract_all_text(context)
                        parsed_p = text_parser.parse_text_statement(p_text)
                        for h in parsed_p.holdings:
                            if h.asset_code not in seen_codes:
                                holdings.append(h)
                                seen_codes.add(h.asset_code)
                                update_status(
                                    f"Bulunan Varlık: {h.asset_code} ({h.quantity} adet)"
                                )
                    except Exception as e:
                        logger.warning(f"Error reading portfolio page: {e}")
                    time.sleep(2)

        # Final cleanup: if specific fund/equity holdings exist, remove dummy YATIRIM summary holding
        if any(h.asset_code not in ("GLD", "YATIRIM") for h in holdings):
            holdings = [h for h in holdings if h.asset_code != "YATIRIM"]

        return holdings, cash_balance

    def scrape_portfolio(
        self, status_callback: Callable[[str], None] | None = None
    ) -> ParsedPortfolio:
        from playwright.sync_api import sync_playwright

        def update_status(msg: str) -> None:
            logger.info(f"[BrowserScraper] {msg}")
            if status_callback:
                status_callback(msg)

        holdings: list[Any] = []
        cash_balance = Decimal("0")
        statement_date = datetime.now()
        browser = None
        context = None
        used_cdp = False

        import sys

        if sys.platform == "win32":
            import asyncio

            asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

        with sync_playwright() as p:
            try:
                # ─── Plan A: CDP with real Chrome ───
                if self.browser_mode == "cdp":
                    update_status(
                        "🌐 Gerçek Chrome tarayıcısı başlatılıyor (CDP modu)..."
                    )
                    if self._launch_chrome_cdp():
                        try:
                            browser, context, page = self._connect_cdp(p)
                            used_cdp = True
                            update_status("✅ Gerçek Chrome'a bağlandı!")
                        except Exception as e:
                            logger.warning(
                                f"CDP bağlantısı başarısız: {e}, stealth moduna düşülüyor..."
                            )
                            self._cleanup_chrome()
                            update_status(
                                "⚠️ CDP bağlantısı başarısız, stealth moduna geçiliyor..."
                            )
                    else:
                        update_status(
                            "⚠️ Chrome bulunamadı, stealth modu kullanılıyor..."
                        )

                # ─── Plan B: Stealth fallback ───
                if context is None:
                    update_status("🛡️ Stealth Chrome tarayıcısı başlatılıyor...")
                    browser, context, page = self._launch_stealth(p)
                    update_status("✅ Stealth tarayıcı hazır!")

                # ─── Navigate to login page ───
                update_status("İş Bankası İnternet Şubesi giriş sayfası açılıyor...")
                page.goto(
                    "https://www.isbank.com.tr/Internet/",
                    wait_until="domcontentloaded",
                    timeout=60000,
                )
                _human_delay(2.0, 4.0)

                # ─── Fill credentials ───
                self._fill_credentials(context, update_status)

                # ─── Wait for login (user enters captcha + 2FA) ───
                logged_in = self._wait_for_login(context, update_status, max_wait=180)

                if not logged_in:
                    update_status("❌ Giriş işlemi zaman aşımına uğradı.")
                    return ParsedPortfolio(
                        holdings=[],
                        cash_balance=Decimal("0"),
                        statement_date=statement_date,
                    )

                # ─── Scan portfolio data ───
                holdings, cash_balance = self._scan_portfolio(context, update_status)

                update_status(
                    f"🎉 Eşitleme tamamlandı! {len(holdings)} varlık ve {cash_balance} TL nakit eşitlendi."
                )
                time.sleep(1)

            except Exception as e:
                logger.error(f"Browser scraping error: {e}", exc_info=True)
                update_status(f"❌ Tarayıcı otomasyon hatası: {e}")
            finally:
                # Clear credentials from memory post-scraping
                self.password = ""
                self.customer_id = ""
                # Clean up browser sessions
                try:
                    if used_cdp:
                        if browser:
                            browser.close()
                        self._cleanup_chrome()
                    else:
                        if context:
                            context.close()
                        if browser:
                            browser.close()
                except Exception as _e:
                    pass

        return ParsedPortfolio(
            holdings=holdings, cash_balance=cash_balance, statement_date=statement_date
        )
