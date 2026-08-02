import pytest
from decimal import Decimal
from src.sync.text_parser import TextStatementParser

def test_parse_tum_hesaplarim_fragmented():
    parser = TextStatementParser()
    text = """
    VADESİZ HESAPLARIM
    Hesap Adı / Tipi Şube / IBAN Bakiye
    1270 - TUZLA/İSTANBUL 563 . 19 TL
    TR15 0006 4000 0011 2700 7800 51
    Vadesiz TL
    1270 - TUZLA/İSTANBUL 0.05 XAU
    TR03 0006 4000 0021 2700 5157 43
    Vadesiz Altın
    """
    portfolio = parser.parse_text_statement(text)
    assert portfolio.cash_balance == Decimal('563.19')
    assert len(portfolio.holdings) == 1
    assert portfolio.holdings[0].asset_code == "GLD"
    assert portfolio.holdings[0].quantity == Decimal('0.05')

def test_parse_yatirim_hesabi_single_line():
    parser = TextStatementParser()
    text = """
    Hisse Senetleri
    Senet Kodu Güncel (T+2) Adet Satılabilir Adet Son Fiyat Piyasa Değeri *Alış Maliyetiniz **Potansiyel Kar/Zarar
    METEN 17.000 17.000 20.000000 340.00 20.000000 0.00
    TTE 148.000 148.000 48.000000 7,104.00 48.000000 0.00
    Yatırım Fonları
    Fon Kodu Fon Adı Mevcut Adet Blokeli Adet Takas Adet Birim Fiyatı Bugünkü Değeri ***Alış Maliyetiniz **Kar-Zarar Durumu
    TEFAS-835151 AK PORTFÖY AMERİKA YABANCI HİSSE SENEDİ FONU 576.000 576.000 0.000 1.205967 694.63 1.215951 -5.76
    809000-809000 İŞ PORTFÖY BIST 30 ENDEKSİ HİSSE SENEDİ (TL) FONU 1,418.000 1,418.000 0.000 0.731331 1,037.03 0.741869 -14.94
    YAPI KREDİ PORTFÖY YABANCI TEKNOLOJİ SEKTÖRÜ HİSSE SENEDİ FONU 100.000 100.000 0.000 5.123456 512.35 5.000000 +12.35
    """
    portfolio = parser.parse_text_statement(text)
    assert len(portfolio.holdings) == 5
    
    h_meten = next(h for h in portfolio.holdings if h.asset_code == "METEN")
    assert h_meten.quantity == Decimal('17')
    assert h_meten.current_nav == Decimal('20.000000')
    assert h_meten.cost_basis == Decimal('20.000000')
    
    h_tte = next(h for h in portfolio.holdings if h.asset_code == "TTE")
    assert h_tte.quantity == Decimal('148')
    assert h_tte.current_nav == Decimal('48.000000')

    h_afa = next(h for h in portfolio.holdings if h.asset_code == "AFA")
    assert h_afa.quantity == Decimal('576')
    assert h_afa.current_nav == Decimal('1.205967')
    assert h_afa.cost_basis == Decimal('1.215951')

    h_tie = next(h for h in portfolio.holdings if h.asset_code == "TIE")
    assert h_tie.quantity == Decimal('1418')
    assert h_tie.current_nav == Decimal('0.731331')
    assert h_tie.cost_basis == Decimal('0.741869')

    h_yay = next(h for h in portfolio.holdings if h.asset_code == "YAY")
    assert h_yay.quantity == Decimal('100')
    assert h_yay.current_nav == Decimal('5.123456')
