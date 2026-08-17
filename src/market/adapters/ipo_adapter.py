import logging
import typing
from decimal import Decimal

import httpx

try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoupClass: typing.Any = None

from src.core.resilience import CircuitBreaker

logger = logging.getLogger(__name__)


class IPOAdapter:
    """Fetches upcoming and active IPOs from halkarz.com."""

    def __init__(self, base_url: str = "https://halkarz.com/"):
        self.base_url = base_url
        self.client = httpx.Client(
            timeout=10.0,
            follow_redirects=True,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            },
        )
        self.circuit_breaker = CircuitBreaker(
            failure_threshold=5, recovery_timeout=60.0
        )
        self._page_cache: dict[str, tuple[str, float]] = {}
        self._page_cache_ttl = 600  # 10 minutes

    def _fetch_page(self, url: str) -> str:
        """Fetch URL with short-lived in-memory caching."""
        import time

        now = time.time()
        if url in self._page_cache:
            text, ts = self._page_cache[url]
            if (now - ts) < self._page_cache_ttl:
                return str(text)
        with self.circuit_breaker.guard():
            response = self.client.get(url)
            response.raise_for_status()
            self._page_cache[url] = (response.text, now)
            return response.text

    def get_active_ipos(self) -> list[dict[typing.Any, typing.Any]]:
        """
        Scrapes halkaarz.net for IPOs.
        Returns a list of dictionaries with IPO details.
        """
        if BeautifulSoup is None:
            logger.warning("BeautifulSoup not installed. Returning empty IPO list.")
            return []

        try:
            html = self._fetch_page(self.base_url)
            soup = BeautifulSoup(html, "html.parser")

            ipos = []
            # Extract cards. Don't limit to 10 so we capture drafts too.
            cards = soup.find_all("article", class_="index-list")

            for card in cards:
                try:
                    title_elem = card.find(class_="il-halka-arz-sirket")
                    code_elem = card.find(class_="il-bist-kod")
                    date_elem = card.find("time")
                    badge_elem = card.find(class_="il-badge")

                    if title_elem and code_elem:
                        # Extract the text
                        title_text = title_elem.text.strip()
                        code_text = code_elem.text.strip()
                        date_text = (
                            date_elem.text.strip() if date_elem else "Belli Değil"
                        )
                        badge_text = badge_elem.text.strip() if badge_elem else ""

                        # Fetch IPO offering price from detail page
                        price = self.get_ipo_price(code_text)

                        # Determine formal status
                        if "Yeni! Talep toplan" in badge_text or "Aktif" in badge_text:
                            status = "ACTIVE"
                        elif "Yeni!" in badge_text or "Yaklaşan" in badge_text:
                            status = "UPCOMING"
                        elif (
                            "İptal" in badge_text
                            or "Ertelendi" in badge_text
                            or "Reddedildi" in badge_text
                        ):
                            status = "CANCELLED"
                        elif (
                            "Başvuru" in badge_text
                            or "Taslak" in badge_text
                            or "Onay" in badge_text
                            or price == 0.0
                        ):
                            status = "DRAFT"
                        elif "Dağıtım" in badge_text or "Sonuç" in badge_text:
                            status = "PROCESSING"
                        else:
                            status = "LISTED"

                        # Force status to LISTED if book building date has passed
                        if status in ("ACTIVE", "UPCOMING"):
                            import re
                            from datetime import datetime

                            months_map = {
                                "Ocak": 1,
                                "Şubat": 2,
                                "Mart": 3,
                                "Nisan": 4,
                                "Mayıs": 5,
                                "Haziran": 6,
                                "Temmuz": 7,
                                "Ağustos": 8,
                                "Eylül": 9,
                                "Ekim": 10,
                                "Kasım": 11,
                                "Aralık": 12,
                            }
                            match = re.search(
                                r"(\d+)\s+([A-Za-zÇĞİÖŞÜçğıöşü]+)\s+(\d{4})", date_text
                            )
                            if match:
                                day = int(match.group(1))
                                month_str = match.group(2).capitalize()
                                year = int(match.group(3))
                                if month_str in months_map:
                                    end_date = datetime(
                                        year, months_map[month_str], day
                                    ).date()
                                    if end_date < datetime.now().date():
                                        status = "LISTED"

                        # Only include if there is an actual ticker (skips empty blocks)
                        if code_text:
                            ipo_dict: dict[str, typing.Any] = {
                                "company": title_text,
                                "asset_code": code_text,
                                "book_building_dates": date_text,
                                "status": status,
                            }
                            if price > 0:
                                ipo_dict["price"] = price

                            ipos.append(ipo_dict)
                except Exception:
                    continue

            return ipos

        except Exception as e:
            logger.error(f"Failed to fetch IPOs via HTTPX: {e}")
            return []

    def get_ipo_price(self, asset_code: str) -> Decimal:
        """
        Fetches the specific price of an IPO by searching for its detail page.
        """
        if BeautifulSoup is None:
            return Decimal("0")

        try:
            # First, find the detail page URL from the main list
            html = self._fetch_page(self.base_url)
            soup = BeautifulSoup(html, "html.parser")

            detail_url = None
            for card in soup.find_all("article", class_="index-list"):
                code_elem = card.find(class_="il-bist-kod")
                if code_elem and code_elem.text.strip().upper() == asset_code.upper():
                    a_tag = card.find("a")
                    if a_tag and "href" in a_tag.attrs:
                        href_val = a_tag["href"]
                        detail_url = (
                            str(href_val[0])
                            if isinstance(href_val, list)
                            else str(href_val)
                        )
                        break

            if not detail_url:
                return Decimal("0")

            # Fetch the detail page
            detail_html = self._fetch_page(detail_url)
            detail_soup = BeautifulSoup(detail_html, "html.parser")

            # The price is usually in a table row containing "Halka Arz Fiyatı"
            for tr in detail_soup.find_all("tr"):
                tds = tr.find_all("td")
                if len(tds) >= 2:
                    if "Halka Arz Fiyatı" in tds[0].text:
                        price_text = (
                            tds[1].text.replace("TL", "").replace("₺", "").strip()
                        )
                        import re

                        match = re.search(r"([0-9]+,[0-9]+|[0-9]+\.[0-9]+)", price_text)
                        if match:
                            num_str = match.group(1).replace(",", ".")
                            return Decimal(num_str)

            return Decimal("0")
        except Exception as e:
            logger.error(f"Failed to fetch IPO price for {asset_code}: {e}")
            return Decimal("0")

    def get_ipo_history(
        self, asset_code: str, start_date: typing.Any, end_date: typing.Any
    ) -> list[typing.Any]:
        """Fetch historical IPO pricing points (static issue price during offering)."""
        from datetime import date, timedelta

        from src.core.models import PricePoint

        price = self.get_ipo_price(asset_code)
        if price <= 0:
            return []

        cur = (
            start_date
            if isinstance(start_date, date)
            else date.fromisoformat(str(start_date))
        )
        end = (
            end_date
            if isinstance(end_date, date)
            else date.fromisoformat(str(end_date))
        )

        history = []
        while cur <= end:
            history.append(PricePoint(date=cur, price=price, high=price, low=price))
            cur += timedelta(days=1)
        return history
