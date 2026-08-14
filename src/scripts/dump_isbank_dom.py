import typing

"""
Diagnostic & Dump Script for İş Bankası İnternet Şubesi / İşCep.
Captures:
- Account Summaries (Vadesiz TL/FX/Gold, Vadeli, Investment)
- Account Details (IBAN, Branch Code, Account No, Available Balance, Blocked Amount, Currency)
- Account Movements / Transactions (Hesap Hareketleri: Date, Description, Amount, Running Balance, Receipt No)
- Investment Portfolio & Fund Holdings
- Dumps both raw DOM text (data/isbank_dom_dump.txt) and structured JSON (data/isbank_dump.json)
"""

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from src.sync.browser_sync import _find_chrome_path


def parse_turkish_number(val_str: str) -> float:
    from src.core.utils import parse_turkish_number as core_parse

    return float(core_parse(str(val_str)))


def extract_tables_from_target(target: typing.Any) -> list[typing.Any]:
    """Extract all table contents as structured lists of row dicts from a page or frame."""
    tables_data = []
    try:
        raw_tables = target.evaluate("""() => {
            const results = [];
            document.querySelectorAll('table').forEach((table, tIdx) => {
                const headers = [];
                table.querySelectorAll('th').forEach(th => headers.push(th.innerText.trim()));
                const rows = [];
                table.querySelectorAll('tr').forEach(tr => {
                    const cells = [];
                    tr.querySelectorAll('td').forEach(td => cells.push(td.innerText.trim()));
                    if (cells.length > 0) rows.push(cells);
                });
                if (rows.length > 0) {
                    results.push({tableIndex: tIdx, headers: headers, rows: rows, text: table.innerText});
                }
            });
            return results;
        }""")
        for tbl in raw_tables:
            tables_data.append(tbl)
    except Exception as _e:
        pass
    return tables_data


def extract_accounts_from_page(target: typing.Any) -> list[typing.Any]:
    """Extract account summary cards/tables from the page context."""
    accounts = []
    try:
        extracted = target.evaluate("""() => {
            const accs = [];
            // Try table row matching for account listings
            document.querySelectorAll('table tr').forEach(tr => {
                const text = tr.innerText ? tr.innerText.trim() : '';
                if (text.includes('TR') || text.toLowerCase().includes('vadesiz') || text.toLowerCase().includes('bakiye')) {
                    const cells = Array.from(tr.querySelectorAll('td')).map(td => td.innerText.trim());
                    if (cells.length >= 2) {
                        accs.push({raw_row: text, cells: cells});
                    }
                }
            });
            // Try card / list item container matching
            document.querySelectorAll('.account-item, .card-item, .account-row, [id*="Account"], [class*="account"]').forEach(el => {
                const text = el.innerText ? el.innerText.trim() : '';
                if (text && text.length > 10 && text.length < 500) {
                    accs.push({raw_card: text});
                }
            });
            return accs;
        }""")
        accounts.extend(extracted)
    except Exception as _e:
        pass
    return accounts


def dump_page_text(context: typing.Any, label: str, output_file: typing.Any) -> None:
    """Dump text from all pages and frames to text file."""
    output_file.write(f"\n{'=' * 80}\n")
    output_file.write(f"=== {label} ===\n")
    output_file.write(f"{'=' * 80}\n\n")

    for idx, pg in enumerate(context.pages):
        output_file.write(f"\n--- Page {idx}: {pg.url} ---\n")
        try:
            text = pg.evaluate("() => document.body ? document.body.innerText : ''")
            output_file.write(text[:8000] + "\n")
        except Exception as e:
            output_file.write(f"Error: {e}\n")

        for fidx, frame in enumerate(pg.frames):
            try:
                frame_text = frame.evaluate(
                    "() => document.body ? document.body.innerText : ''"
                )
                if frame_text and frame_text.strip():
                    output_file.write(
                        f"\n--- Frame {fidx} in Page {idx}: {frame.url} ---\n"
                    )
                    output_file.write(frame_text[:8000] + "\n")
            except Exception as _e:
                pass


def click_menu_item(page: typing.Any, menu_id: str, text_fallback: str = "") -> bool:
    """Click a menu item by ID or text fallback across top page and all frames."""
    targets = [page] + list(page.frames)
    for target in targets:
        try:
            # 1. Try exact ID if given
            if menu_id:
                el = target.query_selector(f"#{menu_id}, [id*='{menu_id}']")
                if el:
                    el.click(timeout=3000)
                    time.sleep(2)
                    return True

            # 2. Try text fallback
            if text_fallback:
                selectors = [
                    f"a:has-text('{text_fallback}')",
                    f"button:has-text('{text_fallback}')",
                    f"span:has-text('{text_fallback}')",
                    f"div:has-text('{text_fallback}')",
                ]
                for sel in selectors:
                    el = target.query_selector(sel)
                    if el and el.is_visible():
                        el.click(timeout=3000)
                        time.sleep(2)
                        return True
        except Exception as _e:
            pass
    return False


def open_side_menu(page: typing.Any) -> None:
    """Open or force display side menu if present."""
    targets = [page] + list(page.frames)
    for target in targets:
        try:
            menu_btn = target.query_selector(
                "#sideMenuToggle, .menu-toggler, [class*='hamburger'], [id*='menu']"
            )
            if menu_btn and menu_btn.is_visible():
                menu_btn.click()
                time.sleep(1)
                break
        except Exception as _e:
            pass


def extract_transactions_from_target(target: typing.Any) -> list[typing.Any]:
    """Extract transaction history (Hesap Hareketleri) rows from target frame or page."""
    transactions = []
    try:
        tx_rows = target.evaluate("""() => {
            const results = [];
            const tables = document.querySelectorAll('table');
            tables.forEach(table => {
                const headerText = table.innerText.toLowerCase();
                if (headerText.includes('tarih') || headerText.includes('açıklama') || headerText.includes('bakiye') || headerText.includes('tutar')) {
                    const rows = table.querySelectorAll('tr');
                    rows.forEach(tr => {
                        const cells = Array.from(tr.querySelectorAll('td')).map(td => td.innerText.trim());
                        if (cells.length >= 3) {
                            results.push(cells);
                        }
                    });
                }
            });
            return results;
        }""")
        for row in tx_rows:
            if len(row) >= 3:
                tx_dict = {
                    "raw_cells": row,
                    "date": row[0] if len(row) > 0 else "",
                    "description": row[1] if len(row) > 1 else "",
                    "amount_str": row[2] if len(row) > 2 else "",
                    "balance_str": row[3] if len(row) > 3 else "",
                    "receipt_no": row[4] if len(row) > 4 else "",
                }
                transactions.append(tx_dict)
    except Exception as _e:
        pass
    return transactions


def main() -> None:
    parser = argparse.ArgumentParser(description="İşBank DOM & Account Dump Tool")
    parser.add_argument(
        "--port", type=int, default=9222, help="Chrome CDP port (default: 9222)"
    )
    parser.add_argument(
        "--non-interactive",
        action="store_true",
        help="Bypass interactive Enter key prompt on completion",
    )
    args = parser.parse_args()

    port = args.port
    txt_output_path = os.path.abspath(
        os.path.join(
            os.path.dirname(__file__), "..", "..", "data", "isbank_dom_dump.txt"
        )
    )
    json_output_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "..", "data", "isbank_dump.json")
    )
    os.makedirs(os.path.dirname(txt_output_path), exist_ok=True)

    print("==================================================")
    print("   İşBank DOM & Account Details Dump Tool")
    print("==================================================")
    print(f"Port: {port}")
    print(f"Text Dump Output: {txt_output_path}")
    print(f"JSON Dump Output: {json_output_path}\n")

    chrome_path = _find_chrome_path()
    if not chrome_path:
        print("Chrome not found on system!")
        return

    # Check if Chrome CDP is already running on port
    import socket

    cdp_active = False
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(2)
        if sock.connect_ex(("localhost", port)) == 0:
            cdp_active = True

    chrome_proc = None
    if not cdp_active:
        print(f"Starting Chrome with debugging port {port}...")
        profile_dir = os.path.abspath(
            os.path.join(
                os.path.dirname(__file__), "..", "..", "data", f"chrome_profile_{port}"
            )
        )
        os.makedirs(profile_dir, exist_ok=True)
        chrome_proc = subprocess.Popen(
            [
                chrome_path,
                f"--remote-debugging-port={port}",
                f"--user-data-dir={profile_dir}",
                "--no-first-run",
                "--no-default-browser-check",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        time.sleep(3)
    else:
        print(f"Connected to existing Chrome session on port {port}.")

    from playwright.sync_api import sync_playwright

    structured_data = {
        "timestamp": datetime.now().isoformat(),
        "cdp_port": port,
        "accounts": [],
        "transactions": [],
        "investment_holdings": [],
        "tables": [],
        "pages_summary": [],
    }

    with sync_playwright() as p:
        try:
            browser = p.chromium.connect_over_cdp(f"http://localhost:{port}")
            context = browser.contexts[0] if browser.contexts else browser.new_context()
            page = context.pages[0] if context.pages else context.new_page()

            if "isbank.com.tr" not in page.url:
                page.goto(
                    "https://www.isbank.com.tr/Internet/",
                    wait_until="domcontentloaded",
                    timeout=60000,
                )

            print(
                "\n*** LÜTFEN İNTERNET ŞUBESİNE GİRİŞ YAPIN VE İŞCEP ONAYINI TAMAMLAYIN ***"
            )
            print(
                "Giriş yapıldığında tarama otomatik başlayacaktır (Zaman aşımı: 300sn)..."
            )

            start_time = time.time()
            logged_in = False
            while time.time() - start_time < 300:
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
                    if any(
                        k in all_text
                        for k in [
                            "vadesiz",
                            "hesaplarım",
                            "güvenli çıkış",
                            "portföy",
                            "varlıklarım",
                        ]
                    ):
                        logged_in = True
                        print("\n>>> Giriş başarıyla algılandı!")
                        time.sleep(3)
                        break
                except Exception as _e:
                    pass
                time.sleep(2)

            if not logged_in:
                print("Giriş zaman aşımına uğradı!")
                if chrome_proc:
                    chrome_proc.terminate()
                return

            main_page = context.pages[-1] if context.pages else page

            # Open text dump file
            with open(txt_output_path, "w", encoding="utf-8") as f_txt:
                f_txt.write("İş Bankası İnternet Şubesi Comprehensive DOM Dump\n")
                f_txt.write(
                    f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                )

                # 1. Dump Main Page
                dump_page_text(context, "ANA SAYFA / DASHBOARD", f_txt)

                # Collect tables & accounts from main page
                for target in [main_page] + list(main_page.frames):
                    tbls = extract_tables_from_target(target)
                    structured_data["tables"].extend(tbls)

                    accs = extract_accounts_from_page(target)
                    structured_data["accounts"].extend(accs)

                # 2. Try Navigating to Hesaplarım (Accounts)
                print("1. Hesaplar sayfasına yönlendiriliyor...")
                open_side_menu(main_page)
                clicked_acc = click_menu_item(
                    main_page, menu_id="MM_HESAPLAR__01_", text_fallback="Hesaplarım"
                )
                if not clicked_acc:
                    click_menu_item(
                        main_page,
                        menu_id="AccountOperations.AccountShowOperationsOpenBanking.Steps.AccountShowOperationsMenuRequest__01_01_",
                        text_fallback="Hesap Bilgilerim",
                    )

                time.sleep(4)
                dump_page_text(context, "HESAPLARIM SAYFASI", f_txt)

                for target in [main_page] + list(main_page.frames):
                    tbls = extract_tables_from_target(target)
                    structured_data["tables"].extend(tbls)
                    accs = extract_accounts_from_page(target)
                    structured_data["accounts"].extend(accs)

                # 3. Try Navigating to Hesap Hareketleri (Transactions)
                print("2. Hesap Hareketleri taranıyor...")
                clicked_tx = click_menu_item(
                    main_page, menu_id="", text_fallback="Hesap Hareketleri"
                )
                if not clicked_tx:
                    click_menu_item(main_page, menu_id="", text_fallback="Hareketler")

                time.sleep(4)
                dump_page_text(context, "HESAP HAREKETLERİ SAYFASI", f_txt)

                for target in [main_page] + list(main_page.frames):
                    txs = extract_transactions_from_target(target)
                    structured_data["transactions"].extend(txs)

                # 4. Try Navigating to Yatırım / Portföy
                print("3. Yatırım & Portföy taranıyor...")
                open_side_menu(main_page)
                clicked_inv = click_menu_item(
                    main_page, menu_id="MM_YATIRIM__03_", text_fallback="Yatırım"
                )
                if clicked_inv:
                    time.sleep(2)
                    click_menu_item(
                        main_page,
                        menu_id="SM_YATIRIM_FONU__03_02_",
                        text_fallback="Yatırım Fonu",
                    )
                    click_menu_item(
                        main_page,
                        menu_id="InvestmentFunds.InvestmentFundPortfolio.Steps.InvestmentFundPortfolioMenuRequest__03_02_13_",
                        text_fallback="Fon Portföyüm",
                    )

                time.sleep(4)
                dump_page_text(context, "YATIRIM & PORTFÖY SAYFASI", f_txt)

                for target in [main_page] + list(main_page.frames):
                    tbls = extract_tables_from_target(target)
                    structured_data["tables"].extend(tbls)

                f_txt.write(f"\n{'=' * 80}\n=== TARAMA TAMAMLANDI ===\n")

            # Save JSON output
            with open(json_output_path, "w", encoding="utf-8") as f_json:
                json.dump(structured_data, f_json, ensure_ascii=False, indent=2)

            print("\n[BAŞARILI]")
            print(f"- Metin DOM dökümü: {txt_output_path}")
            print(f"- Yapılandırılmış JSON dökümü: {json_output_path}")
            print(f"Çıkarılan Tablo Sayısı: {len(structured_data['tables'])}")
            print(f"Çıkarılan Hesap Öğe Sayısı: {len(structured_data['accounts'])}")
            print(
                f"Çıkarılan İşlem/Hareket Sayısı: {len(structured_data['transactions'])}"
            )

            if not args.non_interactive:
                print("\nTarayıcıyı kapatmak için Enter'a basın...")
                input()
            browser.close()

        except Exception as e:
            print(f"Tarama sırasında hata oluştu: {e}")
        finally:
            if chrome_proc:
                chrome_proc.terminate()


if __name__ == "__main__":
    main()
