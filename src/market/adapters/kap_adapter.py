import json
import logging
import os
import typing
from datetime import date
from typing import Any

import httpx

from src.core.exceptions import DataFetchError
from src.core.resilience import CircuitBreaker

try:
    from bs4 import BeautifulSoup
    has_bs4 = True
except ImportError:
    has_bs4 = False

logger = logging.getLogger(__name__)


class KAPAdapter:
    """Fetches public disclosures (KAP) from Borsa Istanbul / kap.org.tr."""

    MEMBER_DISCLOSURE_QUERY_URL = (
        "https://www.kap.org.tr/tr/api/disclosure/members/byCriteria"
    )
    ATTACHMENT_DETAIL_URL = (
        "https://www.kap.org.tr/tr/api/notification/attachment-detail"
    )

    def __init__(self) -> None:
        self.client = httpx.Client(
            timeout=15.0,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            },
        )
        self.circuit_breaker = CircuitBreaker(failure_threshold=5, recovery_timeout=60.0)

    def fetch_recent_disclosures(
        self, query_date: date | None = None
    ) -> list[dict[str, Any]]:
        """
        Fetch all material disclosures (category 4) for a given date.
        If no date is provided, defaults to today.
        """
        target_date = query_date or date.today()
        date_str = target_date.isoformat()

        payload = {
            "fromDate": date_str,
            "toDate": date_str,
            "memberType": "",
            "mkkMemberOidList": [],
            "inactiveMkkMemberOidList": [],
            "disclosureClass": "",
            "subjectList": [],
            "isLate": "",
            "mainSector": "",
            "sector": "",
            "subSector": "",
            "marketOid": "",
            "index": "",
            "bdkReview": "",
            "bdkMemberOidList": [],
            "year": "",
            "term": "",
            "ruleType": "",
            "period": "",
            "fromSrc": False,
            "srcCategory": "4",  # Material disclosures
            "disclosureIndexList": [],
        }

        try:
            logger.info(f"Fetching KAP disclosures for {date_str}...")
            response = self.client.post(self.MEMBER_DISCLOSURE_QUERY_URL, json=payload)
            response.raise_for_status()
            data = response.json()

            # Industry Standard: Save raw payload to Data Lake before processing
            raw_dir = os.path.join("data", "raw", "kap")
            os.makedirs(raw_dir, exist_ok=True)
            raw_file = os.path.join(raw_dir, f"{date_str}.json")
            try:
                with open(raw_file, "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
            except Exception as e:
                logger.warning(f"Could not save raw KAP data to {raw_file}: {e}")

            return typing.cast(list[dict[str, Any]], data)
        except Exception as e:
            logger.error(f"Failed to fetch KAP disclosures: {e}")
            return []

    def fetch_disclosure_body(self, disclosure_index: int) -> str:
        """
        Fetch the detail of a disclosure and clean its HTML body.
        """
        url = f"{self.ATTACHMENT_DETAIL_URL}/{disclosure_index}"
        try:
            logger.info(f"Fetching detail for KAP disclosure {disclosure_index}...")
            response = self.client.get(url)
            response.raise_for_status()
            data = response.json()

            if not data or not isinstance(data, list):
                logger.warning(
                    f"No detail returned for KAP disclosure {disclosure_index}"
                )
                return ""

            body_list = data[0].get("disclosureBody", [])
            body_html = "".join(body_list)

            if not body_html.strip():
                return ""

            if not has_bs4:
                logger.warning("BeautifulSoup not installed. Returning raw HTML body.")
                return body_html

            soup = BeautifulSoup(body_html, "html.parser")
            clean_text = soup.get_text(separator="\n").strip()
            return clean_text

        except Exception as e:
            logger.error(
                f"Failed to fetch body for KAP disclosure {disclosure_index}: {e}"
            )
            return ""

    def close(self) -> None:
        """Close the underlying HTTP client session."""
        try:
            self.client.close()
            logger.info("KAPAdapter HTTP client closed.")
        except Exception as e:
            logger.warning(f"Error closing KAPAdapter HTTP client: {e}")

