import imaplib
import email
from email.header import decode_header
import io
import re
import logging
import xml.etree.ElementTree as ET
from decimal import Decimal
from datetime import datetime
import pdfplumber

from src.core.models import AssetType, TradeAction
from src.sync.models import ParsedPortfolio, ParsedHolding, ParsedTrade

logger = logging.getLogger(__name__)

class EmailStatementParser:
    """
    Fetches and parses İş Bankası statements and trade confirmations from email.
    """
    def __init__(self, imap_host: str, imap_port: int, username: str, password: str):
        self.imap_host = imap_host
        self.imap_port = imap_port
        self.username = username
        self.password = password

    def fetch_unread_attachments(self, sender_filter: str = "isbank.com.tr", subject_filter: str = "") -> list[tuple[str, bytes]]:
        """
        Connects via IMAP, searches for unread emails from the specified sender/subject,
        downloads PDF attachments, and marks the emails as read.
        Returns a list of tuples: (filename, pdf_content_bytes).
        """
        attachments = []
        if not self.username or not self.password:
            logger.warning("Email parser credentials not configured.")
            return attachments

        try:
            # Connect to the IMAP server
            mail = imaplib.IMAP4_SSL(self.imap_host, self.imap_port)
            mail.login(self.username, self.password)
            mail.select("inbox")

            # Build search query
            search_parts = ["UNSEEN"]
            if sender_filter:
                search_parts.append(f'FROM "{sender_filter}"')
            if subject_filter:
                search_parts.append(f'SUBJECT "{subject_filter}"')
            
            search_query = " ".join(search_parts)
            status, messages = mail.search(None, search_query)
            
            if status != "OK" or not messages[0]:
                mail.close()
                mail.logout()
                return attachments

            mail_ids = messages[0].split()
            for mail_id in mail_ids:
                status, msg_data = mail.fetch(mail_id, "(RFC822)")
                if status != "OK":
                    continue

                for response_part in msg_data:
                    if isinstance(response_part, tuple):
                        msg = email.message_from_bytes(response_part[1])
                        
                        # Process attachments
                        for part in msg.walk():
                            if part.get_content_maintype() == "multipart":
                                continue
                            if part.get("Content-Disposition") is None:
                                continue
                            
                            filename = part.get_filename()
                            if filename:
                                # Decode filename if encoded
                                decoded_filename, encoding = decode_header(filename)[0]
                                if isinstance(decoded_filename, bytes):
                                    decoded_filename = decoded_filename.decode(encoding or "utf-8", errors="ignore")
                                
                                if decoded_filename.lower().endswith((".pdf", ".xml")):
                                    file_data = part.get_payload(decode=True)
                                    attachments.append((decoded_filename, file_data))
                
                # Mark email as read / seen
                mail.store(mail_id, "+FLAGS", "\\Seen")

            mail.close()
            mail.logout()
        except Exception as e:
            logger.error(f"Error fetching emails via IMAP: {e}", exc_info=True)

        return attachments

    def _parse_turkish_number(self, val_str: str) -> Decimal:
        """
        Parses a Turkish formatted number string (e.g. 1.234,56 or 1234,56)
        or standard decimal string (e.g. 20.0000) to Decimal.
        """
        if not val_str:
            return Decimal('0')
        # Clean whitespaces
        cleaned = val_str.strip()
        if "," in cleaned:
            # Turkish format: remove dots (thousands) and replace comma with dot
            cleaned = cleaned.replace(".", "").replace(",", ".")
        else:
            # Standard format: keep dot as decimal separator
            pass
        # Keep only numbers, negative signs, and dot
        cleaned = re.sub(r'[^\d.-]', '', cleaned)
        try:
            return Decimal(cleaned) if cleaned else Decimal('0')
        except Exception:
            return Decimal('0')

    def parse_portfolio_statement(self, pdf_bytes: bytes) -> ParsedPortfolio | None:
        """
        Parses an İş Bankası Portfolio Statement PDF.
        Extracts holdings list and cash balance.
        """
        holdings = []
        cash_balance = Decimal('0')
        statement_date = datetime.now()

        try:
            with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
                full_text = ""
                for page in pdf.pages:
                    text = page.extract_text() or ""
                    full_text += text + "\n"
                    
                    # Also try to extract tables for high precision parsing
                    tables = page.extract_tables()
                    for table in tables:
                        for row in table:
                            if not row or len(row) < 3:
                                continue
                            
                            # Clean row elements
                            cleaned_row = [str(cell).strip() for cell in row if cell is not None]
                            if not cleaned_row:
                                continue
                            
                            # Standard İşBank Portfolio Row structure:
                            # [Fund Code/Name, Quantity, Unit Cost, Current Price, Current Value]
                            # Example: ["TIV - İŞ PORTFÖY...", "10.000", "1,2345", "1,3456", "13.456,00"]
                            # Let's match if the first item starts with a standard 3-letter uppercase fund ticker
                            first_cell = cleaned_row[0]
                            match = re.match(r'^([A-Z]{3})\b', first_cell)
                            if match:
                                code = match.group(1)
                                # Skip common words or bank terms that look like tickers but aren't
                                if code in ("TRY", "USD", "EUR", "GBP"):
                                    continue
                                
                                # Try to identify quantity and cost basis
                                # Typically the next cells contain numbers
                                num_cells = []
                                for cell in cleaned_row[1:]:
                                    # check if it looks like a number
                                    if re.search(r'\d', cell):
                                        num_cells.append(cell)
                                
                                if len(num_cells) >= 2:
                                    qty = self._parse_turkish_number(num_cells[0])
                                    cost = self._parse_turkish_number(num_cells[1])
                                    price = self._parse_turkish_number(num_cells[2]) if len(num_cells) > 2 else Decimal('0')
                                    
                                    # Deduce AssetType
                                    asset_type = AssetType.MONEY_MARKET if code == "TIV" else AssetType.EQUITY
                                    # Standard fallback rules
                                    if code in ("AFA", "YAY"):
                                        asset_type = AssetType.FOREIGN_EQUITY
                                    elif code == "GLD":
                                        asset_type = AssetType.GOLD
                                    elif code in ("IPV", "TI1"):
                                        asset_type = AssetType.FIXED_INCOME
                                    
                                    if qty > 0:
                                        holdings.append(ParsedHolding(
                                            asset_code=code,
                                            asset_type=asset_type,
                                            quantity=qty,
                                            cost_basis=cost,
                                            current_nav=price
                                        ))

                # Extract cash balance from text fallback
                # Look for patterns like "Yatırım Hesabı Cari Bakiye" or "Kullanılabilir Bakiye" or "Vadesiz Hesap"
                cash_matches = re.findall(
                    r'(?:kullanılabilir bakiye|cari bakiye|nakit bakiye|vadesiz bakiye|toplam nakit)\s*[:\-]?\s*([\d\.,]+)\s*(?:tl|try)?',
                    full_text.lower()
                )
                if cash_matches:
                    cash_balance = self._parse_turkish_number(cash_matches[-1])
                else:
                    # Alternative regex search for cash
                    cash_match = re.search(r'(?:hesap bakiyesi|serbest tutar)\s*[:\-]?\s*([\d\.,]+)', full_text.lower())
                    if cash_match:
                        cash_balance = self._parse_turkish_number(cash_match.group(1))

                # Extract statement date
                date_match = re.search(r'(\d{2})[/\.](\d{2})[/\.](\d{4})', full_text)
                if date_match:
                    try:
                        statement_date = datetime.strptime(
                            f"{date_match.group(1)}.{date_match.group(2)}.{date_match.group(3)}",
                            "%d.%m.%Y"
                        )
                    except ValueError:
                        pass

            # If we extracted text but table extraction missed some funds, do a regex line fallback scan
            if not holdings:
                for line in full_text.split('\n'):
                    # Match pattern like: "TIV - İŞ PORTFÖY PARA PİYASASI FONU 12.345,67 1,234567 15.234,89"
                    line_match = re.search(
                        r'\b([A-Z]{3})\s*-\s*[A-ZĞÜŞİÖÇ\s]+\s+([\d\.,]+)\s+([\d\.,]+)\s+([\d\.,]+)', 
                        line, 
                        re.IGNORECASE
                    )
                    if line_match:
                        code = line_match.group(1).upper()
                        if code in ("TRY", "USD", "EUR", "GBP"):
                            continue
                        qty = self._parse_turkish_number(line_match.group(2))
                        cost = self._parse_turkish_number(line_match.group(3))
                        price = self._parse_turkish_number(line_match.group(4))
                        
                        asset_type = AssetType.MONEY_MARKET if code == "TIV" else AssetType.EQUITY
                        if code in ("AFA", "YAY"):
                            asset_type = AssetType.FOREIGN_EQUITY
                        elif code == "GLD":
                            asset_type = AssetType.GOLD
                        elif code in ("IPV", "TI1"):
                            asset_type = AssetType.FIXED_INCOME

                        if qty > 0:
                            holdings.append(ParsedHolding(
                                asset_code=code,
                                asset_type=asset_type,
                                quantity=qty,
                                cost_basis=cost,
                                current_nav=price
                            ))

            return ParsedPortfolio(
                holdings=holdings,
                cash_balance=cash_balance,
                statement_date=statement_date
            )
        except Exception as e:
            logger.error(f"Error parsing portfolio PDF statement: {e}", exc_info=True)
            return None

    def parse_trade_confirmation(self, pdf_bytes: bytes) -> list[ParsedTrade]:
        """
        Parses an İş Bankası Trade Confirmation PDF.
        Extracts list of executed trades.
        """
        trades = []
        try:
            with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
                full_text = ""
                for page in pdf.pages:
                    full_text += (page.extract_text() or "") + "\n"

                # Look for trade lines in the PDF
                # Typical transaction confirmation lists details like:
                # "İşlem Tarihi: 22.07.2026"
                # "Fon Kodu: TIV"
                # "İşlem Tipi: Alış" (or Satış)
                # "Adet: 5.000,00"
                # "Fiyat: 1,5134"
                
                # Check for single-trade confirmation letter format
                date_match = re.search(r'(?:işlem tarihi|tarih)\s*[:\-]?\s*(\d{2})[/\.](\d{2})[/\.](\d{4})', full_text.lower())
                code_match = re.search(r'(?:fon kodu|menkul kıymet)\s*[:\-]?\s*\b([A-Z]{3})\b', full_text.upper())
                action_match = re.search(r'(?:işlem tipi|yönü)\s*[:\-]?\s*(alış|satış|al|sat)', full_text.lower())
                qty_match = re.search(r'(?:adet|miktar)\s*[:\-]?\s*([\d\.,]+)', full_text.lower())
                price_match = re.search(r'(?:fiyat|birim fiyat)\s*[:\-]?\s*([\d\.,]+)', full_text.lower())

                trade_date = datetime.now()
                if date_match:
                    try:
                        trade_date = datetime.strptime(
                            f"{date_match.group(1)}.{date_match.group(2)}.{date_match.group(3)}",
                            "%d.%m.%Y"
                        )
                    except ValueError:
                        pass

                if code_match and action_match and qty_match and price_match:
                    code = code_match.group(1)
                    action_str = action_match.group(1).lower()
                    action = TradeAction.BUY if "al" in action_str else TradeAction.SELL
                    qty = self._parse_turkish_number(qty_match.group(1))
                    price = self._parse_turkish_number(price_match.group(1))
                    
                    asset_type = AssetType.MONEY_MARKET if code == "TIV" else AssetType.EQUITY
                    if code in ("AFA", "YAY"):
                        asset_type = AssetType.FOREIGN_EQUITY
                    elif code == "GLD":
                        asset_type = AssetType.GOLD
                    elif code in ("IPV", "TI1"):
                        asset_type = AssetType.FIXED_INCOME

                    if qty > 0 and price > 0:
                        trades.append(ParsedTrade(
                            asset_code=code,
                            asset_type=asset_type,
                            action=action,
                            quantity=qty,
                            price=price,
                            date=trade_date,
                            notes="Parsed from email confirmation"
                        ))
                
                # Also support multi-row table parser fallback
                # "22/07/2026 TIV Alış 10.000,00 1,5134"
                lines = full_text.split('\n')
                for line in lines:
                    row_match = re.search(
                        r'(\d{2})[/\.](\d{2})[/\.](\d{4})\s+\b([A-Z]{3})\b\s+(alış|satış)\s+([\d\.,]+)\s+([\d\.,]+)',
                        line,
                        re.IGNORECASE
                    )
                    if row_match:
                        try:
                            t_date = datetime.strptime(
                                f"{row_match.group(1)}.{row_match.group(2)}.{row_match.group(3)}",
                                "%d.%m.%Y"
                            )
                        except ValueError:
                            t_date = datetime.now()
                            
                        code = row_match.group(4).upper()
                        action_str = row_match.group(5).lower()
                        action = TradeAction.BUY if "al" in action_str else TradeAction.SELL
                        qty = self._parse_turkish_number(row_match.group(6))
                        price = self._parse_turkish_number(row_match.group(7))
                        
                        asset_type = AssetType.MONEY_MARKET if code == "TIV" else AssetType.EQUITY
                        if code in ("AFA", "YAY"):
                            asset_type = AssetType.FOREIGN_EQUITY
                        elif code == "GLD":
                            asset_type = AssetType.GOLD
                        elif code in ("IPV", "TI1"):
                            asset_type = AssetType.FIXED_INCOME

                        trades.append(ParsedTrade(
                            asset_code=code,
                            asset_type=asset_type,
                            action=action,
                            quantity=qty,
                            price=price,
                            date=t_date,
                            notes="Parsed from email trade statement table"
                        ))

        except Exception as e:
            logger.error(f"Error parsing trade confirmation PDF: {e}", exc_info=True)

        return trades

    def parse_xml_trade_confirmation(self, xml_bytes: bytes) -> list[ParsedTrade]:
        """
        Parses an İş Bankası Trade Confirmation XML (UBL CreditNote format).
        Extracts list of executed trades.
        """
        trades = []
        try:
            content = xml_bytes.decode('utf-8', errors='ignore')
            root = ET.fromstring(content)
            
            def find_val(elem, local_name):
                for child in elem:
                    if child.tag.split('}')[-1] == local_name:
                        return child.text
                return None

            def find_all_elems(elem, local_name):
                res = []
                for child in elem:
                    if child.tag.split('}')[-1] == local_name:
                        res.append(child)
                    res.extend(find_all_elems(child, local_name))
                return res

            issue_date_str = find_val(root, "IssueDate")
            issue_time_str = find_val(root, "IssueTime")
            
            trade_date = datetime.now()
            if issue_date_str:
                try:
                    if issue_time_str:
                        time_cleaned = issue_time_str.split('+')[0].split('.')[0].strip()
                        trade_date = datetime.strptime(f"{issue_date_str} {time_cleaned}", "%Y-%m-%d %H:%M:%S")
                    else:
                        trade_date = datetime.strptime(issue_date_str, "%Y-%m-%d")
                except ValueError:
                    try:
                        trade_date = datetime.strptime(issue_date_str, "%Y-%m-%d")
                    except ValueError:
                        pass

            notes = []
            for note in find_all_elems(root, "Note"):
                if note.text:
                    notes.append(note.text)
            
            note_text = " ".join(notes)
            action = TradeAction.BUY if "al" in note_text.lower() else TradeAction.SELL

            lines = find_all_elems(root, "CreditNoteLine")
            asset_code = None
            price = Decimal('0')
            total_amount = Decimal('0')
            explicit_quantity = None

            monetary_totals = find_all_elems(root, "LegalMonetaryTotal")
            if monetary_totals:
                payable = find_val(monetary_totals[0], "PayableAmount")
                if payable:
                    total_amount = Decimal(payable)

            for line in lines:
                items = find_all_elems(line, "Item")
                if not items:
                    continue
                item = items[0]
                name = find_val(item, "Name")
                desc = find_val(item, "Description")
                
                if name:
                    name_lower = name.lower()
                    if "kıymet kodu" in name_lower or "fon kodu" in name_lower:
                        if desc:
                            asset_code = desc.split("-")[-1].strip().upper()
                    elif "fiyat" in name_lower:
                        if desc:
                            price = self._parse_turkish_number(desc)
                    elif "tutar" in name_lower or "bloke" in name_lower or "teminat" in name_lower or "bedel" in name_lower:
                        val = Decimal('0')
                        prices = find_all_elems(line, "Price")
                        if prices:
                            price_amount = find_val(prices[0], "PriceAmount")
                            if price_amount:
                                val = Decimal(price_amount)
                        if val == 0 and desc:
                            val = self._parse_turkish_number(desc)
                        if val > 0:
                            total_amount = val
                    elif "adet" in name_lower or "aded" in name_lower or "miktar" in name_lower:
                        if desc:
                            explicit_quantity = self._parse_turkish_number(desc)

            if asset_code and price > 0:
                if explicit_quantity is not None and explicit_quantity > 0:
                    quantity = explicit_quantity
                else:
                    quantity = total_amount / price
                    
                quantity = quantity.quantize(Decimal('1.000000'))
                
                asset_type = AssetType.MONEY_MARKET if asset_code == "TIV" else AssetType.EQUITY
                if asset_code in ("AFA", "YAY"):
                    asset_type = AssetType.FOREIGN_EQUITY
                elif asset_code == "GLD":
                    asset_type = AssetType.GOLD
                elif asset_code in ("IPV", "TI1"):
                    asset_type = AssetType.FIXED_INCOME

                trades.append(ParsedTrade(
                    asset_code=asset_code,
                    asset_type=asset_type,
                    action=action,
                    quantity=quantity,
                    price=price,
                    date=trade_date,
                    notes=f"Parsed from e-dekont XML ({find_val(root, 'ID') or ''})"
                ))
        except Exception as e:
            logger.error(f"Error parsing trade confirmation XML: {e}", exc_info=True)
            
        return trades

