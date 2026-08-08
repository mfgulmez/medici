import io
import logging
import re
import typing
from datetime import datetime
from decimal import Decimal

import pandas as pd

from src.core.models import AssetType
from src.sync.models import ParsedHolding, ParsedPortfolio

logger = logging.getLogger(__name__)


class ExcelStatementParser:
    """
    Parses İş Bankası / İş Yatırım Excel (.xlsx, .xls) and CSV statement exports.
    Extracts holdings list (ticker, quantity, cost, current nav) and cash balance.
    """

    def _parse_turkish_number(self, val: typing.Any) -> Decimal:
        from src.core.utils import parse_turkish_number

        return parse_turkish_number(str(val))

    def _deduce_asset_type(self, code: str) -> AssetType:
        from src.core.taxonomy import TaxonomyRegistry

        return TaxonomyRegistry.classify(code)

    def parse_excel_statement(
        self, file_bytes: bytes, filename: str
    ) -> ParsedPortfolio | None:
        """
        Parses an uploaded Excel or CSV statement file.
        Returns a ParsedPortfolio object containing holdings and cash balance.
        """
        holdings = []
        cash_balance = Decimal("0")
        statement_date = datetime.now()

        try:
            # Read into pandas DataFrame
            if filename.lower().endswith(".csv"):
                try:
                    df = pd.read_csv(
                        io.BytesIO(file_bytes), encoding="utf-8-sig", dtype=str
                    )
                except Exception:
                    df = pd.read_csv(
                        io.BytesIO(file_bytes), encoding="iso-8859-9", dtype=str
                    )
            else:
                df = pd.read_excel(io.BytesIO(file_bytes), dtype=str)

            # Convert all column names to lowercase stripped strings
            df.columns = [str(col).strip().lower() for col in df.columns]

            # Iterate through rows searching for holdings and cash
            for _index, row in df.iterrows():
                row_vals = [str(val).strip() for val in row.values if pd.notna(val)]
                row_str = " ".join(row_vals).lower()

                # Check for cash balance keywords
                if any(
                    keyword in row_str
                    for keyword in [
                        "vadesiz",
                        "cari bakiye",
                        "kullanılabilir bakiye",
                        "serbest nakit",
                        "nakit bakiye",
                    ]
                ):
                    for val in row_vals:
                        parsed_num = self._parse_turkish_number(val)
                        if parsed_num > 0 and parsed_num != Decimal("0"):
                            cash_balance = parsed_num

                # Check for fund / stock holdings
                # Find ticker pattern like TIV, AFA, TTE, YAY, THYAO
                ticker = None
                for val in row_vals:
                    match = re.match(r"^([A-Z]{3,5})\b", val.upper())
                    if match:
                        possible_code = match.group(1)
                        if possible_code not in (
                            "TRY",
                            "USD",
                            "EUR",
                            "GBP",
                            "TL",
                            "TOPLAM",
                            "PORTFÖY",
                            "HESAP",
                        ):
                            ticker = possible_code
                            break

                if ticker:
                    # Extract numeric cells in the row
                    nums = [
                        self._parse_turkish_number(val)
                        for val in row_vals
                        if re.search(r"\d", val)
                    ]
                    nums = [n for n in nums if n > 0]

                    if len(nums) >= 2:
                        # Typically: [Quantity, Cost, Price, TotalValue] or [Quantity, Price/Cost, TotalValue]
                        qty = nums[0]
                        cost = nums[1]
                        price = nums[2] if len(nums) > 2 else cost

                        holdings.append(
                            ParsedHolding(
                                asset_code=ticker,
                                asset_type=self._deduce_asset_type(ticker),
                                quantity=qty,
                                cost_basis=cost,
                                current_nav=price,
                            )
                        )

            return ParsedPortfolio(
                holdings=holdings,
                cash_balance=cash_balance,
                statement_date=statement_date,
            )
        except Exception as e:
            logger.error(f"Error parsing Excel/CSV statement: {e}", exc_info=True)
            return None
