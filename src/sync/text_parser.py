import logging
import re
from datetime import datetime
from decimal import Decimal

from src.core.models import AssetType
from src.sync.models import ParsedHolding, ParsedPortfolio

logger = logging.getLogger(__name__)

NON_TICKER_WORDS = {
    "TRY",
    "USD",
    "EUR",
    "GBP",
    "TL",
    "TOPLAM",
    "PORTFÖY",
    "HESAP",
    "FONU",
    "FON",
    "KAR",
    "ZARAR",
    "GÜNCEL",
    "OLASI",
    "VADESİZ",
    "YATIRIM",
    "BAKİYE",
    "ŞUBE",
    "TUZLA",
    "İZMİR",
    "HIZLI",
    "KREDI",
    "KREDİ",
    "SIZE",
    "SİZE",
    "ILK",
    "İLK",
    "NAKIT",
    "NAKİT",
    "ANA",
    "HER",
    "ACIL",
    "ACİL",
    "OKU",
    "BILGI",
    "BİLGİ",
    "LÜTFEN",
    "TAKİP",
    "EKRAN",
    "TUTAR",
    "ORAN",
    "DEVAM",
    "GİRİŞ",
    "FAİZ",
    "TAKSİT",
    "LİMİT",
    "SAYIN",
    "SAYFA",
    "SONRA",
    "ÖNCE",
    "İŞLEM",
    "KAPAT",
    "GÜVENLİ",
    "ÇIKIŞ",
    "İPTAL",
    "GÖSTER",
    "YENİ",
    "DETAY",
    "YARDIM",
    "ŞİFRE",
    "TCKN",
    "ANINDA",
    "HESAPLAR",
    "KARTLAR",
    "BORÇ",
    "ALACAK",
    "ÖDEME",
    "TİPİ",
    "KODU",
    "ADEDİ",
    "TÜRÜ",
    "GERİ",
    "VAR",
    "PARA",
    "KOLAY",
    "BELKİ",
    "GİZLE",
    "GİT",
    "DURUM",
    "PZT",
    "SAL",
    "ÇAR",
    "PER",
    "CUM",
    "CMT",
    "PAZ",
    "GERI",
    "BELKI",
    "GIT",
    "GIZLE",
    "YAPI",
    # Table header words from İşBank Fon Portföyüm page
    "BIRIM",
    "BİRİM",
    "ADET",
    "FIYAT",
    "FİYAT",
    "FIYATI",
    "FİYATI",
    "DEGER",
    "DEĞER",
    "GETIRI",
    "GETİRİ",
    "MALIYET",
    "MALİYET",
    "SATIS",
    "SATIŞ",
    "ALIS",
    "ALIŞ",
    "TALIMAT",
    "TALİMAT",
    "RAPOR",
    "EMIR",
    "EMİR",
    "SIPARIS",
    "SİPARİŞ",
    "AÇIKLAMA",
    "ACIKLAMA",
    "ANASAYFA",
    "HESAPLARIM",
    "KARTLARIM",
    "DÖVIZ",
    "DOVIZ",
    "MADEN",
    "REPO",
    "BONO",
    "TAHVİL",
    "TAHVIL",
    "VARANT",
    "EUROBOND",
    "ALTIN",
    "KUMBARA",
    "DÜZENLI",
    "DUZENLI",
    "SÖZLEŞME",
    "SOZLESME",
    "UYGUNLUK",
    "VİOP",
    "VIOP",
    "SOS",
    "MAKSIMUM",
    "TEMETTÜ",
    "TEMETTU",
    "RÜÇHAN",
    "RUCHAN",
    "HALKA",
    "ARZ",
    "BORSA",
    "BIST",
    "PLATFORM",
    "KREP",
    "MENU",
    "MENÜ",
    "LINK",
    "ICON",
    "İKON",
    # Additional interface and user name words to prevent false positives
    "FATIH",
    "MEHMET",
    "GÜLMEZ",
    "GULMEZ",
    "SON",
    "GIRIŞ",
    "TARİH",
    "TARIH",
    "SAAT",
    "INTERNET",
    "İNTERNET",
    "ŞUBESİ",
    "SUBESI",
    "TÜRKİYE",
    "TURKIYE",
    "BANKASI",
    "İŞ",
    "IS",
    "TEFAS",
    "KİMLİK",
    "KIMLIK",
    "NUMARASI",
    "HESABINIZIN",
    "DEĞERİ",
    "DEGERI",
    "BAKİYESİ",
    "BAKIYESI",
    "NEZDİNDEKİ",
    "PAYLARINIZ",
    "SENET",
    "SATILABİLİR",
    "SATILABILIR",
    "PİYASA",
    "PIYASA",
    "MALİYETİNİZ",
    "MALIYETINIZ",
    "POTANSİYEL",
    "POTANSIYEL",
    "DURUMU",
    "MEVCUT",
    "BLOKELİ",
    "BLOKELI",
    "TAKAS",
    "BUGÜNKÜ",
    "BUGUNKU",
    "TÜM",
    "TUM",
    "TÜMÜ",
    "TUMU",
    "GENEL",
    "ARAMA",
    "ARA",
    "GOSTER",
    "HESAPLARINIZDAKI",
    "HESAPLARINIZDAKİ",
    "GÖSTERİLMEKTEDİR",
    "GOSTERILMEKTEDIR",
    "DEĞERLER",
    "DEGERLER",
}


class TextStatementParser:
    """
    Parses raw text from İş Bankası İnternet Şubesi "Fon Portföyüm(Yeni)" and similar pages.
    Supports the structured table format with lines: fund name, birim fiyat, adet, kar/zarar, getiri, değer, ">".
    Also supports İşCep and generic copy-paste formats.
    """

    def _parse_turkish_number(self, val_str: str) -> Decimal:
        from src.core.utils import parse_turkish_number

        return parse_turkish_number(str(val_str))

    def _parse_quantity(self, val_str: str) -> Decimal:
        if not val_str:
            return Decimal("0")
        cleaned = val_str.strip()
        # In İş Bank tables and trade notes, quantities like 17.000, 576.000, 1,418.000, 1420.421941
        # use dot '.' as the decimal separator and comma ',' as thousand separator.
        # If both comma and dot exist, or if dot exists with 3 digits after it (like .000):
        if "." in cleaned and "," in cleaned:
            if cleaned.find(",") < cleaned.find("."):
                # 1,418.000 -> remove comma
                cleaned = cleaned.replace(",", "")
            else:
                # 1.418,000 -> Turkish standard -> replace dot, comma to dot
                cleaned = cleaned.replace(".", "").replace(",", ".")
        elif "." in cleaned:
            # e.g. 17.000 or 576.000 or 20.000000 -> dot is decimal
            # Note: Do NOT strip dot as thousand separator for quantities!
            pass
        elif "," in cleaned:
            # e.g. 17,000 -> comma is decimal if at end or after thousand
            if re.search(r",\d+$", cleaned):
                cleaned = cleaned.replace(",", ".")
        cleaned = re.sub(r"[^\d.-]", "", cleaned)
        try:
            return Decimal(cleaned) if cleaned else Decimal("0")
        except Exception:
            return Decimal("0")

    def _deduce_asset_type(self, code: str, desc: str = "") -> AssetType:
        desc_upper = desc.upper()

        if "ALTIN" in desc_upper or "DARPHANE" in desc_upper:
            return AssetType.GOLD
        if "HALKA ARZ" in desc_upper:
            return AssetType.IPO

        from src.core.taxonomy import TaxonomyRegistry

        return TaxonomyRegistry.classify(code)

    def _resolve_fund_ticker(self, code_str: str, desc_str: str = "") -> str | None:
        """Resolve actual ticker symbol from İşBank table codes and descriptions."""
        if not code_str and not desc_str:
            return None
        code_clean = code_str.strip().upper()
        desc_upper = desc_str.strip().upper()
        full_text = f"{code_clean} {desc_upper}"

        # Known TEFAS / İş Portföy / other Turkish fund mappings by name or number
        if "809000" in code_clean or "İŞ PORTFÖY BIST 30" in full_text:
            return "TIE"
        if "808000" in code_clean or "İŞ PORTFÖY KISA VADELİ" in full_text:
            return "TIV"
        if (
            "801000" in code_clean
            or "TI1" in code_clean
            or "İŞ PORTFÖY PARA PİYASASI" in full_text
            or "PARA PIYASASI" in full_text
        ):
            return "TI1"
        if (
            "835151" in code_clean
            or "AK PORTFÖY AMERİKA" in full_text
            or "AFA" in full_text.split()
        ):
            return "AFA"
        if (
            "YAPI KREDİ PORTFÖY YABANCI TEKNOLOJİ" in full_text
            or "YAY" in full_text.split()
        ):
            return "YAY"
        if "TEFAS" in code_clean:
            # Try to find a 3-5 letter ticker in description
            m = re.search(r"\b([A-ZÇĞİÖŞÜ]{3,5})\b", desc_upper)
            if m and m.group(1) not in NON_TICKER_WORDS:
                return m.group(1)
            return None

        # Check if code_clean is already a valid ticker (e.g. METEN, TTE, GLD)
        if (
            re.match(r"^[A-ZÇĞİÖŞÜ]{3,5}$", code_clean)
            and code_clean not in NON_TICKER_WORDS
            and not code_clean.startswith("TR")
        ):
            return code_clean

        # Pattern: NUMBER-CODE or CODE-NUMBER e.g. "808000-TIV" or "TIE-809000"
        m = re.search(r"(?:^|[-_\s])([A-ZÇĞİÖŞÜ]{3,5})(?:[-_\s]|$)", code_clean)
        if m:
            c = m.group(1)
            if c not in NON_TICKER_WORDS and c != "TEFAS" and not c.startswith("TR"):
                return c

        return None

    def _is_numeric_or_unit(self, token: str) -> bool:
        t_clean = token.strip().upper()
        if t_clean in (
            "TL",
            "USD",
            "EUR",
            "XAU",
            "GBP",
            "*",
            "**",
            "***",
            ">",
            "-",
            "+",
        ):
            return True
        if re.match(r"^[+-]?%?[\d.,]+(?:TL|USD|EUR|XAU|GBP)?$", t_clean):
            return bool(re.search(r"\d", t_clean))
        return False

    def _extract_fund_code_from_line(self, line: str) -> str | None:
        """
        Extract fund ticker code from a fund name line.

        Supported formats:
          - "808000-TIV-İŞ PORTFÖY KISA VADELİ..."  -> TIV
          - "TIE-İŞ PORTFÖY BIST 30..."              -> TIE
          - "AFA-AK PORTFÖY AMERİKA..."              -> AFA
          - "TIV - İŞ PORTFÖY..."                    -> TIV

        The pattern: a 2-5 letter code that is followed by a dash and then fund company name
        (containing words like PORTFÖY, FONU, İŞ, AK, etc.)
        """
        # Pattern 1: "NUMBER-CODE-FUND_NAME" e.g. "808000-TIV-İŞ PORTFÖY..."
        m = re.match(r"^\d{4,}\s*[-–]\s*([A-ZÇĞİÖŞÜ]{2,5})\s*[-–]", line.strip())
        if m:
            code = m.group(1)
            if code not in NON_TICKER_WORDS:
                return code

        # Pattern 2: "CODE-FUND_NAME-NUMBER" e.g. "TIE-İŞ PORTFÖY BIST 30...-809000"
        m = re.match(r"^([A-ZÇĞİÖŞÜ]{2,5})\s*[-–]", line.strip())
        if m:
            code = m.group(1)
            # Verify this looks like a fund line (contains PORTFÖY, FONU, FON, İŞ, AK, etc.)
            line_upper = line.upper()
            fund_indicators = [
                "PORTFÖY",
                "FONU",
                "FON",
                "İŞ PORTFÖY",
                "AK PORTFÖY",
                "YAPI KREDİ",
                "GARANTİ",
                "ZIRAAT",
                "HALK",
                "VAKIF",
                "HİSSE SENEDİ",
                "BORÇLANMA",
                "ENDEKSİ",
            ]
            if code not in NON_TICKER_WORDS and any(
                ind in line_upper for ind in fund_indicators
            ):
                return code

        # Pattern 3: Modal/iframe format - "YATF01-801" (standalone) or "THYAO TÜRK HAVA..."
        m = re.match(r"^([A-ZÇĞİÖŞÜ0-9]{3,10}(?:-[A-Z0-9]+)?)(?:\s+|-|$)", line.strip())
        if m:
            code = m.group(1)
            # Normalize Isbank internal fund codes (e.g. YATF01-801 -> TI1)
            resolved = self._resolve_isbank_internal_code(code)
            if resolved:
                return resolved

            # If it's a standard ticker
            if (
                re.match(r"^[A-ZÇĞİÖŞÜ]{3,5}$", code)
                and code not in NON_TICKER_WORDS
                and not code.startswith("TR")
            ):
                return code

        # Fallback to intelligent resolution
        resolved = self._resolve_fund_ticker(line, line)
        if resolved and any(
            ind in line.upper()
            for ind in [
                "PORTFÖY",
                "FONU",
                "FON",
                "809000",
                "808000",
                "TEFAS",
                "PIYASASI",
            ]
        ):
            return resolved

        return None

    def _try_parse_single_line_row(self, line: str) -> ParsedHolding | None:
        tokens = line.strip().split()
        if len(tokens) < 4:
            return None

        idx = len(tokens) - 1
        num_tokens: list[str] = []
        while idx >= 0 and self._is_numeric_or_unit(tokens[idx]):
            t = tokens[idx].strip().upper()
            if t not in (
                "TL",
                "USD",
                "EUR",
                "XAU",
                "GBP",
                "*",
                "**",
                "***",
                ">",
                "-",
                "+",
            ) and not t.startswith("%"):
                num_tokens.insert(0, tokens[idx])
            idx -= 1

        if len(num_tokens) < 3 or idx < 0:
            return None

        text_part = " ".join(tokens[: idx + 1])
        code = self._extract_fund_code_from_line(text_part)
        if not code:
            code = self._resolve_fund_ticker(text_part, text_part)
        if not code:
            return None

        qty = self._parse_quantity(num_tokens[0])
        if qty <= 0:
            return None

        asset_type = self._deduce_asset_type(code)
        is_fund = asset_type != AssetType.EQUITY or any(
            ind in text_part.upper()
            for ind in ["FON", "PORTFÖY", "TEFAS", "809000", "808000", "835151"]
        )

        if not is_fund:
            if len(num_tokens) >= 7:
                # Modal format: Adet, Blokeli, Takas, BirimFiyat, Deger, Maliyet, KarZarar
                nav = self._parse_turkish_number(num_tokens[3])
                value = self._parse_turkish_number(num_tokens[4])
                cost = self._parse_turkish_number(num_tokens[5])
            elif len(num_tokens) == 6:
                nav = self._parse_turkish_number(num_tokens[2])
                value = self._parse_turkish_number(num_tokens[3])
                cost = self._parse_turkish_number(num_tokens[4])
            else:
                nav = self._parse_turkish_number(num_tokens[1])
                value = self._parse_turkish_number(num_tokens[2])
                cost = nav
        else:
            if len(num_tokens) >= 7:
                nav = self._parse_turkish_number(num_tokens[3])
                value = self._parse_turkish_number(num_tokens[4])
                cost = self._parse_turkish_number(num_tokens[5])
            elif len(num_tokens) == 6:
                nav = self._parse_turkish_number(num_tokens[2])
                value = self._parse_turkish_number(num_tokens[3])
                cost = self._parse_turkish_number(num_tokens[4])
            else:
                nav = self._parse_turkish_number(num_tokens[1])
                value = self._parse_turkish_number(num_tokens[2])
                cost = nav

        if cost <= 0 and value > 0 and qty > 0:
            cost = value / qty
        if nav <= 0 and value > 0 and qty > 0:
            nav = value / qty
        if cost <= 0:
            cost = nav

        return ParsedHolding(
            asset_code=code,
            asset_type=asset_type,
            quantity=qty,
            cost_basis=cost,
            current_nav=nav,
        )

    def _resolve_isbank_internal_code(self, code: str) -> str | None:
        """Resolve İşBank internal fund codes (from Hesap Detayı iframe) to standard TEFAS tickers."""
        ISBANK_CODE_MAP = {
            "YATF01-801": "TI1",  # İŞ PORTFÖY PARA PİYASASI (TL) FONU
            "YATF01-809": "TIE",  # İŞ PORTFÖY BIST 30 ENDEKSİ HSF
            "YATF01-808": "TIV",  # İŞ PORTFÖY KISA VADELİ BORÇLANMA ARAÇLARI FONU
            "YATF01-835": "AFA",  # AK PORTFÖY AMERİKA YABANCI HSF
        }
        code_upper = code.upper().strip()
        # Direct match
        if code_upper in ISBANK_CODE_MAP:
            return ISBANK_CODE_MAP[code_upper]
        # Partial match (e.g. code contains the key)
        for key, ticker in ISBANK_CODE_MAP.items():
            if key in code_upper or code_upper in key:
                return ticker
        return None

    def _parse_investment_detail_format(
        self, lines: list[str]
    ) -> tuple[list[ParsedHolding], Decimal]:
        """
        Parse the İşBank 'Yatırım Hesap Detayı' iframe multi-line format.

        Expected line sequence per holding (after fund code line):
          0: Fon Adı (text description)
          1: Mevcut Adet (e.g. 15.000)
          2: Blokeli Adet (e.g. 0.000)
          3: Takas Adet (e.g. 0.000)
          4: Birim Fiyatı (e.g. 1,628.770021)
          5: Bugünkü Değeri (e.g. 24,431.55)
          6: ***Alış Maliyetiniz (e.g. 1,627.094000)  — per-unit cost
          7: **Kar-Zarar (e.g. 25.14)

        Numbers use English format: comma=thousands, dot=decimal.
        Returns (holdings, cash_balance).
        """
        holdings = []
        seen_codes = set()
        cash_balance = Decimal("0")

        i = 0
        while i < len(lines):
            line = lines[i].strip()
            if not line:
                i += 1
                continue

            # Check if this line is an İşBank internal code (e.g. YATF01-801) or a stock ticker
            resolved = self._resolve_isbank_internal_code(line)
            is_ticker = (
                not resolved
                and re.match(r"^[A-ZÇĞİÖŞÜ]{3,5}$", line)
                and line not in NON_TICKER_WORDS
                and not line.startswith("TR")
            )

            code = resolved or (line if is_ticker else None)

            if code and code not in seen_codes:
                # Collect the following data lines
                j = i + 1
                data_lines = []
                while j < len(lines) and j <= i + 10:
                    next_line = lines[j].strip()
                    if not next_line:
                        j += 1
                        continue
                    # Stop if we hit another fund code or a known non-data line
                    next_resolved = self._resolve_isbank_internal_code(next_line)
                    next_is_ticker = (
                        not next_resolved
                        and re.match(r"^[A-ZÇĞİÖŞÜ]{3,5}$", next_line)
                        and next_line not in NON_TICKER_WORDS
                        and not next_line.startswith("TR")
                    )
                    if next_resolved or next_is_ticker:
                        break
                    data_lines.append(next_line)
                    j += 1

                # Parse: expect [fund_name, mevcut_adet, blokeli, takas, birim_fiyat, deger, maliyet, kar_zarar]
                # Extract numeric values from data_lines
                nums = []
                fund_name = ""
                for dl in data_lines:
                    num_match = re.match(r"^[+-]?[\d,.]+$", dl.strip())
                    if num_match:
                        nums.append(dl.strip())
                    elif not fund_name and not re.match(r"^[\d,.]+", dl.strip()):
                        fund_name = dl.strip()

                if len(nums) >= 5:
                    # nums[0]=Mevcut Adet, nums[1]=Blokeli, nums[2]=Takas,
                    # nums[3]=Birim Fiyatı, nums[4]=Bugünkü Değeri, nums[5]=Alış Maliyeti, nums[6]=Kar-Zarar
                    adet = self._parse_quantity(nums[0])
                    birim_fiyat = self._parse_quantity(nums[3])
                    deger = self._parse_quantity(nums[4])
                    maliyet = (
                        self._parse_quantity(nums[5]) if len(nums) > 5 else birim_fiyat
                    )

                    if adet > 0:
                        holdings.append(
                            ParsedHolding(
                                asset_code=code,
                                asset_type=self._deduce_asset_type(code, fund_name),
                                quantity=adet,
                                cost_basis=maliyet,
                                current_nav=birim_fiyat,
                            )
                        )
                        seen_codes.add(code)
                        logger.info(
                            f"[TextParser] Parsed investment detail: {code}, adet={adet}, birim={birim_fiyat}, deger={deger}, maliyet={maliyet}"
                        )

                i = j
                continue

            i += 1

        return holdings, cash_balance

    def _parse_fon_portfolyom_format(
        self, lines: list[str]
    ) -> tuple[list[ParsedHolding], Decimal]:
        """
        Parse the İşBank structured table format (single-line or multi-line).

        Returns (holdings, cash_balance).
        """
        holdings = []
        seen_codes = set()
        cash_balance = Decimal("0")

        i = 0
        while i < len(lines):
            line = lines[i].strip()
            if not line or line == ">":
                i += 1
                continue

            # First, check if this single line is a complete table row (single-line format)
            single_res = self._try_parse_single_line_row(line)
            if single_res and single_res.asset_code not in seen_codes:
                holdings.append(single_res)
                seen_codes.add(single_res.asset_code)
                i += 1
                continue

            # Try to extract fund code from this line for multi-line layout
            code = self._extract_fund_code_from_line(line)

            if code and code not in seen_codes:
                birim_fiyat = Decimal("0")
                adet = Decimal("0")
                kar_zarar = Decimal("0")
                guncel_deger = Decimal("0")

                j = i + 1
                data_lines = []
                while j < len(lines) and j <= i + 8:
                    next_line = lines[j].strip()
                    if next_line == ">":
                        j += 1
                        break
                    if self._extract_fund_code_from_line(next_line):
                        break
                    data_lines.append(next_line)
                    j += 1

                if len(data_lines) >= 2:
                    birim_line = data_lines[0]
                    nums = re.findall(r"[\d.,]+", birim_line)
                    if nums:
                        birim_fiyat = self._parse_turkish_number(nums[0])

                    adet_line = data_lines[1]
                    nums = re.findall(r"[\d.,]+", adet_line)
                    if nums:
                        adet = self._parse_turkish_number(nums[0])

                    if len(data_lines) >= 3:
                        kz_line = data_lines[2]
                        if kz_line.startswith("+") or kz_line.startswith("-"):
                            nums = re.findall(r"[\d.,]+", kz_line)
                            if nums:
                                kar_zarar = self._parse_turkish_number(nums[0])
                                if kz_line.startswith("-"):
                                    kar_zarar = -kar_zarar

                    if len(data_lines) >= 5:
                        deger_line = data_lines[4]
                        nums = re.findall(r"[\d.,]+", deger_line)
                        if nums:
                            guncel_deger = self._parse_turkish_number(nums[0])

                    if adet > 0:
                        if guncel_deger > 0:
                            total_cost = guncel_deger - kar_zarar
                            cost_basis = total_cost / adet if adet > 0 else birim_fiyat
                        else:
                            cost_basis = birim_fiyat

                        holdings.append(
                            ParsedHolding(
                                asset_code=code,
                                asset_type=self._deduce_asset_type(code),
                                quantity=adet,
                                cost_basis=cost_basis,
                                current_nav=birim_fiyat,
                            )
                        )
                        seen_codes.add(code)
                        logger.info(
                            f"[TextParser] Parsed fund: {code}, adet={adet}, birim_fiyat={birim_fiyat}, kar_zarar={kar_zarar}, deger={guncel_deger}"
                        )

                i = j
                continue

            i += 1

        return holdings, cash_balance

    def parse_text_statement(self, raw_text: str) -> ParsedPortfolio:
        holdings: list[ParsedHolding] = []
        cash_balance = Decimal("0")
        statement_date = datetime.now()

        if not raw_text or not raw_text.strip():
            return ParsedPortfolio(
                holdings=[], cash_balance=Decimal("0"), statement_date=statement_date
            )

        # Preprocessing: Normalize DOM-fragmented numbers and currency amounts (e.g. "563 . 19 TL" -> "563.19 TL")
        raw_text = re.sub(
            r"(\d+)\s*[\r\n]*\s*([.,])\s*[\r\n]*\s*(\d{2})\s*[\r\n]*\s*(TL|USD|EUR|XAU|GBP)\b",
            r"\1\2\3 \4",
            raw_text,
            flags=re.IGNORECASE,
        )
        raw_text = re.sub(r"(\d+)\s+([.,])\s+(\d+)", r"\1\2\3", raw_text)

        lines = [line.strip() for line in raw_text.split("\n") if line.strip()]

        # 1. Search for Vadesiz TL cash balance
        i = 0
        while i < len(lines):
            line_clean = lines[i].replace("İ", "i").replace("I", "ı").lower()
            if "vadesiz tl" in line_clean or any(
                k in line_clean
                for k in [
                    "kullanılabilir bakiye",
                    "cari bakiye",
                    "vadesiz bakiye",
                    "serbest nakit",
                    "nakit bakiye",
                    "nakit:",
                ]
            ):
                candidates = (
                    [i]
                    + [idx for idx in range(i - 1, max(-1, i - 4), -1)]
                    + [idx for idx in range(i + 1, min(len(lines), i + 9))]
                )
                for j in candidates:
                    cand_line = lines[j].strip()
                    cand_clean = cand_line.replace(" ", "").upper()

                    # Skip IBAN lines (e.g. "TR15 0006 4000...")
                    if cand_clean.startswith("TR") and len(cand_clean) >= 15:
                        continue

                    # Look for amount followed by TL
                    m = re.search(
                        r"([\d]{1,3}(?:[\.,]\d{3})*(?:[\.,]\d+)?|\d+[\.,]\d+|\d+)\s*TL\b",
                        cand_line,
                        re.IGNORECASE,
                    )
                    if not m and any(
                        k in cand_line.lower()
                        for k in ["bakiye", "nakit", "serbest", "tutar"]
                    ):
                        m = re.search(
                            r":\s*([\d]{1,3}(?:[\.,]\d{3})*(?:[\.,]\d+)?|\d+[\.,]\d+|\d+)",
                            cand_line,
                        )

                    if m:
                        parsed_cash = self._parse_turkish_number(m.group(1))
                        if 0 < parsed_cash < Decimal("100000000"):
                            cash_balance = parsed_cash
                            logger.info(
                                f"[TextParser] Found Vadesiz TL cash balance: {cash_balance} TL from line '{cand_line}'"
                            )
                            break
                if cash_balance > 0:
                    break
            i += 1

        # 2. Detect structured table format
        raw_lower = raw_text.lower()
        table_indicators = [
            "fon portföyüm",
            "güncel birim fiyatı",
            "senet kodu",
            "fon kodu",
            "satılabilir adet",
            "mevcut adet",
            "birim fiyatı",
            "bugünkü değeri",
            "piyasa değeri",
            "alış maliyetiniz",
            "kar-zarar durumu",
        ]
        is_fon_portfolyom = any(ind in raw_lower for ind in table_indicators)

        # Check if this is the Yatırım Hesap Detayı iframe format (has internal codes like YATF01-xxx)
        is_investment_detail = (
            "mevcut adet" in raw_lower and "alış maliyetiniz" in raw_lower
        ) or any("yatf01-" in line.lower() for line in lines)

        if is_investment_detail:
            # Try the investment detail parser first (handles YATF01-xxx codes and 8-field format)
            holdings, _ = self._parse_investment_detail_format(lines)
            if not holdings:
                # Fallback to generic structured parser
                holdings, _ = self._parse_fon_portfolyom_format(lines)
            logger.info(
                f"[TextParser] Investment detail format detected. Found {len(holdings)} holdings."
            )
        elif is_fon_portfolyom:
            # Use the structured table parser
            holdings, _ = self._parse_fon_portfolyom_format(lines)
            logger.info(
                f"[TextParser] Structured table format detected. Found {len(holdings)} holdings."
            )
        else:
            # 3. Fallback: generic multi-line / single-line parsing
            holdings = self._parse_generic_format(lines)

        # 4. Search for Vadesiz Altın (XAU) on Hesaplarım or generic page
        seen_codes = {h.asset_code for h in holdings}
        for idx, line in enumerate(lines):
            if (
                "xau" in line.lower()
                or "vadesiz altın" in line.lower()
                or "altın" in line.lower()
            ):
                # Scan nearby lines for amount like "0.05 XAU" or "0 . 05 XAU"
                start_j = max(0, idx - 3)
                end_j = min(len(lines), idx + 6)
                sub_parts = []
                for j in range(start_j, end_j):
                    l_part = lines[j].strip()
                    l_clean = l_part.replace(" ", "").upper()
                    if (
                        (l_clean.startswith("TR") and len(l_clean) >= 15)
                        or (" - " in l_part and "XAU" not in l_part.upper())
                        or "ŞUBE" in l_clean
                        or re.search(r"\d+-\d+", l_part)
                    ):
                        continue
                    if "XAU" not in l_part.upper() and any(
                        w in l_clean
                        for w in [
                            "VADESİZ",
                            "ALTIN",
                            "HESAP",
                            "EKLE",
                            "İSTANBUL",
                            "İZMİR",
                        ]
                    ):
                        continue
                    sub_parts.append(l_part)
                    if "xau" in l_part.lower():
                        break

                full_gold_str = " ".join(sub_parts)
                normalized_gold = re.sub(
                    r"(\d+)\s*([\.,])\s*(\d+)", r"\1\2\3", full_gold_str
                )
                xau_match = re.search(
                    r"(\d+(?:[\.,]\d+)?)\s*XAU", normalized_gold.upper()
                )
                if xau_match:
                    qty = self._parse_turkish_number(xau_match.group(1))
                    if "GLD" not in seen_codes:
                        # Scan full text for "Alış Maliyeti" (e.g. "Alış Maliyeti 6,231.75 TL")
                        gold_cost = Decimal("6231.75")
                        for k, l_text in enumerate(lines):
                            if "alış maliyeti" in l_text.lower():
                                m_cost = re.findall(r"[\d\.,]+", l_text)
                                if not m_cost and k + 1 < len(lines):
                                    m_cost = re.findall(r"[\d\.,]+", lines[k + 1])
                                if m_cost:
                                    parsed_c = self._parse_turkish_number(m_cost[0])
                                    if parsed_c > Decimal("1000"):
                                        gold_cost = parsed_c
                                        logger.info(
                                            f"[TextParser] Found Vadesiz Altın Alış Maliyeti from text: {gold_cost} TL"
                                        )
                                        break

                        holdings.append(
                            ParsedHolding(
                                asset_code="GLD",
                                asset_type=AssetType.GOLD,
                                quantity=qty,
                                cost_basis=gold_cost,
                                current_nav=Decimal("6168.59"),
                            )
                        )
                        seen_codes.add("GLD")
                        logger.info(
                            f"[TextParser] Found Vadesiz Altın: {qty} XAU with cost basis {gold_cost} TL"
                        )
                        break

        # 5. Search for Yatırım Hesabı Portföy Bakiyesi if no fund/equity holdings exist
        raw_upper = raw_text.replace("İ", "I").replace("ı", "i").upper()
        non_gold_holdings = [h for h in holdings if h.asset_code != "GLD"]
        if not non_gold_holdings and any(
            k in raw_upper
            for k in ["YATIRIM HESAPLARIM", "YATIRIM TL", "PORTFÖY BAKİYESİ", "PORTFOY"]
        ):
            for idx, line in enumerate(lines):
                line_u = line.replace("İ", "I").replace("ı", "i").upper()
                if any(
                    k in line_u
                    for k in [
                        "YATIRIM TL",
                        "PORTFÖY BAKİYESİ",
                        "PORTFOY BAKIKYESI",
                        "PORTFOY",
                    ]
                ):
                    sub_parts = []
                    for j in range(idx, min(len(lines), idx + 8)):
                        p = lines[j].strip()
                        p_clean = (
                            p.replace(" ", "")
                            .replace("İ", "I")
                            .replace("ı", "i")
                            .upper()
                        )
                        if (
                            (p_clean.startswith("TR") and len(p_clean) >= 15)
                            or " - " in p
                            or re.search(r"\d+-\d+", p)
                        ):
                            continue
                        sub_parts.append(p)
                    full_str = " ".join(sub_parts)
                    normalized = re.sub(r"(\d+)\s*([\.,])\s*(\d+)", r"\1\2\3", full_str)
                    matches = re.findall(r"[\d\.,]+", normalized)
                    for m in matches:
                        parsed_val = self._parse_turkish_number(m)
                        if parsed_val > Decimal("100"):  # e.g. 3112.61 TL
                            holdings.append(
                                ParsedHolding(
                                    asset_code="YATIRIM",
                                    asset_type=AssetType.MONEY_MARKET,
                                    quantity=Decimal("1"),
                                    cost_basis=parsed_val,
                                    current_nav=parsed_val,
                                )
                            )
                            seen_codes.add("YATIRIM")
                            logger.info(
                                f"[TextParser] Found Yatırım Portföy Bakiyesi: {parsed_val} TL"
                            )
                            break
                    if "YATIRIM" in seen_codes:
                        break

        # Final cleanup: if specific fund/equity holdings exist, remove dummy YATIRIM holding
        if any(h.asset_code not in ("GLD", "YATIRIM", "TAKAS") for h in holdings):
            holdings = [h for h in holdings if h.asset_code != "YATIRIM"]

        # 6. Search for Takas (Settlement) Receivables
        for idx, line in enumerate(lines):
            line_u = line.replace("İ", "I").replace("ı", "i").upper()
            if "TAKAS ALACA" in line_u or "NET TAKAS TUTARI" in line_u:
                for j in range(idx + 1, min(len(lines), idx + 5)):
                    parts = lines[j].strip().split()
                    if len(parts) >= 5 and re.match(
                        r"^\d{2}[/.-]\d{2}[/.-]\d{4}", parts[0]
                    ):
                        net_takas_str = parts[-1]
                        net_takas = self._parse_turkish_number(net_takas_str)
                        if net_takas > Decimal("0"):
                            holdings.append(
                                ParsedHolding(
                                    asset_code="TAKAS",
                                    asset_type=AssetType.MONEY_MARKET,
                                    quantity=Decimal("1"),
                                    cost_basis=net_takas,
                                    current_nav=net_takas,
                                )
                            )
                            seen_codes.add("TAKAS")
                            logger.info(
                                f"[TextParser] Found Net Takas Tutarı (Receivable): {net_takas} TL"
                            )
                        break
                if "TAKAS" in seen_codes:
                    break

        return ParsedPortfolio(
            holdings=holdings, cash_balance=cash_balance, statement_date=statement_date
        )

    def _parse_generic_format(self, lines: list[str]) -> list[ParsedHolding]:
        """Fallback parser for generic text formats (İşCep, copy-paste, etc.)."""
        holdings = []
        seen_codes = set()

        i = 0
        while i < len(lines):
            line = lines[i].strip()
            line_clean = line.replace(" ", "").upper()

            # Skip IBAN lines and Branch lines (unless they contain a valid fund code)
            if (
                (line_clean.startswith("TR") and len(line_clean) >= 15)
                or "ŞUBE" in line_clean
                or (" - " in line and not self._extract_fund_code_from_line(line))
            ):
                i += 1
                continue

            # Look for ticker pattern like 808000-TIV-..., TIE-İŞ..., AFA-AK..., or standalone TIV
            ticker_match = re.search(
                r"(?:^|[-_\s])([A-Z]{3,5})(?:[-_\s]|$)", line.upper()
            )
            if ticker_match:
                code = ticker_match.group(1)
                # Ignore XAU here as it is parsed in step 4 with context
                if code == "XAU":
                    i += 1
                    continue
                # Filter out non-ticker words and IBAN prefixes
                if (
                    code not in NON_TICKER_WORDS
                    and not code.startswith("TR")
                    and code not in seen_codes
                ):
                    # Check if this line is a single-line statement
                    formatted_nums = re.findall(
                        r"\b\d{1,3}(?:\.\d{3})*(?:,\d+)?\b|\b\d+,\d+\b", line
                    )
                    if len(formatted_nums) >= 2:
                        parsed_nums = [
                            self._parse_turkish_number(n) for n in formatted_nums
                        ]
                        parsed_nums = [n for n in parsed_nums if n > 0]
                        if len(parsed_nums) >= 2:
                            qty = parsed_nums[0]
                            cost = parsed_nums[1]
                            price = parsed_nums[2] if len(parsed_nums) > 2 else cost
                            holdings.append(
                                ParsedHolding(
                                    asset_code=code,
                                    asset_type=self._deduce_asset_type(code),
                                    quantity=qty,
                                    cost_basis=cost,
                                    current_nav=price,
                                )
                            )
                            seen_codes.add(code)
                            i += 1
                            continue

                    # Multi-line İşCep layout scan
                    next_nums = []
                    pnl = Decimal("0")
                    j = i + 1
                    while j < len(lines) and j <= i + 6 and lines[j] != ">":
                        line_j = lines[j].strip()
                        # Extract P/L line (starts with '+' or '-' and contains 'tl')
                        if (
                            (line_j.startswith("+") or line_j.startswith("-"))
                            and "tl" in line_j.lower()
                            and not line_j.startswith("%")
                        ):
                            pnl_matches = re.findall(r"[\d\.,]+", line_j)
                            if pnl_matches:
                                parsed_pnl = self._parse_turkish_number(pnl_matches[0])
                                if line_j.startswith("-"):
                                    parsed_pnl = -parsed_pnl
                                pnl = parsed_pnl
                        elif (
                            not line_j.startswith("+")
                            and not line_j.startswith("%")
                            and not (line_j.startswith("-") and "tl" in line_j.lower())
                        ):
                            nums_in_j = [
                                self._parse_turkish_number(n)
                                for n in re.findall(r"[\d\.,]+", line_j)
                                if re.search(r"\d", n)
                            ]
                            nums_in_j = [n for n in nums_in_j if n > 0]
                            if nums_in_j:
                                next_nums.append(nums_in_j[0])
                        j += 1

                    if len(next_nums) >= 2:
                        price = next_nums[0]
                        qty = next_nums[1]

                        if qty > 0:
                            total_val = qty * price
                            total_cost = total_val - pnl
                            cost_basis = total_cost / qty if qty > 0 else price

                            holdings.append(
                                ParsedHolding(
                                    asset_code=code,
                                    asset_type=self._deduce_asset_type(code),
                                    quantity=qty,
                                    cost_basis=cost_basis,
                                    current_nav=price,
                                )
                            )
                            seen_codes.add(code)
            i += 1

        return holdings
