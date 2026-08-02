import pytest
from unittest.mock import patch, MagicMock
from src.market.adapters.ipo_adapter import IPOAdapter

def test_get_active_ipos_success():
    adapter = IPOAdapter()
    
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.text = '''
    <html><body>
    <article class="index-list">
        <div class="il-halka-arz-sirket">Test Sirket</div>
        <div class="il-bist-kod">TEST</div>
        <time>1 Ocak 2026</time>
        <div class="il-badge">Yeni! Talep toplan</div>
    </article>
    </body></html>
    '''
    
    with patch.object(adapter.client, 'get', return_value=mock_response):
        ipos = adapter.get_active_ipos()
        assert len(ipos) == 1
        assert ipos[0]['asset_code'] == 'TEST'
        assert ipos[0]['company'] == 'Test Sirket'

def test_get_active_ipos_failure():
    adapter = IPOAdapter()
    
    mock_response = MagicMock()
    mock_response.status_code = 500
    mock_response.raise_for_status.side_effect = Exception("HTTP Error")
    
    with patch.object(adapter.client, 'get', return_value=mock_response):
        ipos = adapter.get_active_ipos()
        assert ipos == []

def test_get_active_ipos_all_statuses_and_empty():
    adapter = IPOAdapter()
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.text = '''
    <html><body>
    <article class="index-list">
        <div class="il-halka-arz-sirket">Active Co</div>
        <div class="il-bist-kod">ACT</div>
        <div class="il-badge">Yeni! Talep toplanıyor</div>
    </article>
    <article class="index-list">
        <div class="il-halka-arz-sirket">Upcoming Co</div>
        <div class="il-bist-kod">UPC</div>
        <div class="il-badge">Yeni! Taslak</div>
    </article>
    <article class="index-list">
        <div class="il-halka-arz-sirket">Draft Co</div>
        <div class="il-bist-kod">DRF</div>
        <div class="il-badge">Başvuru Yapıldı</div>
    </article>
    <article class="index-list">
        <div class="il-halka-arz-sirket">Cancel Co</div>
        <div class="il-bist-kod">CNC</div>
        <div class="il-badge">İptal Edildi</div>
    </article>
    <article class="index-list">
        <div class="il-halka-arz-sirket">Empty Code Co</div>
        <div class="il-bist-kod"></div>
    </article>
    </body></html>
    '''
    with patch.object(adapter.client, 'get', return_value=mock_response):
        ipos = adapter.get_active_ipos()
        assert len(ipos) == 4
        statuses = {ipo['asset_code']: ipo['status'] for ipo in ipos}
        assert statuses['ACT'] == "ACTIVE"
        assert statuses['UPC'] == "UPCOMING"
        assert statuses['DRF'] == "DRAFT"
        assert statuses['CNC'] == "CANCELLED"

def test_get_active_ipos_no_bs4():
    adapter = IPOAdapter()
    with patch("src.market.adapters.ipo_adapter.BeautifulSoup", None):
        assert adapter.get_active_ipos() == []
        assert adapter.get_ipo_price("TEST") == 0.0

def test_get_ipo_price_success():
    adapter = IPOAdapter()
    
    main_html = '''
    <html><body>
    <article class="index-list">
        <div class="il-bist-kod">TEST</div>
        <a href="https://halkarz.com/test-ipo-detay">Detay Linki</a>
    </article>
    </body></html>
    '''
    
    detail_html = '''
    <html><body>
    <table>
        <tr>
            <td>Halka Arz Fiyatı</td>
            <td>15,50 TL / 16,00 TL</td>
        </tr>
    </table>
    </body></html>
    '''
    
    def side_effect(url):
        if url == adapter.base_url:
            mock_res = MagicMock()
            mock_res.text = main_html
            return mock_res
        elif "test-ipo-detay" in url:
            mock_res = MagicMock()
            mock_res.text = detail_html
            return mock_res
        raise ValueError("Unknown URL")

    with patch.object(adapter.client, 'get', side_effect=side_effect) as mock_get:
        price = adapter.get_ipo_price("TEST")
        assert price == 15.50
        assert mock_get.call_count == 2

def test_get_ipo_price_not_found_or_no_table():
    adapter = IPOAdapter()
    
    main_html = '''
    <html><body>
    <article class="index-list">
        <div class="il-bist-kod">OTHER</div>
        <a href="https://halkarz.com/other-ipo">Detay</a>
    </article>
    </body></html>
    '''
    with patch.object(adapter.client, 'get', return_value=MagicMock(text=main_html)):
        assert adapter.get_ipo_price("MISSING") == 0.0

    # Detail page without price row
    main_html_with_test = '''
    <html><body>
    <article class="index-list">
        <div class="il-bist-kod">NOTABLE</div>
        <a href="https://halkarz.com/notable">Detay</a>
    </article>
    </body></html>
    '''
    detail_html_empty = '<html><body><table><tr><td>Başka Alan</td><td>Değer</td></tr></table></body></html>'
    
    def side_effect_no_table(url):
        if url == adapter.base_url:
            return MagicMock(text=main_html_with_test)
        return MagicMock(text=detail_html_empty)
        
    with patch.object(adapter.client, 'get', side_effect=side_effect_no_table):
        assert adapter.get_ipo_price("NOTABLE") == 0.0

def test_get_ipo_price_exception():
    adapter = IPOAdapter()
    with patch.object(adapter.client, 'get', side_effect=Exception("Timeout")):
        assert adapter.get_ipo_price("ANY") == 0.0

def test_fetch_page_caching():
    adapter = IPOAdapter()
    mock_res = MagicMock()
    mock_res.text = "<html>test</html>"
    
    with patch.object(adapter.client, 'get', return_value=mock_res) as mock_get:
        page1 = adapter._fetch_page("http://example.com")
        page2 = adapter._fetch_page("http://example.com")
        assert page1 == page2 == "<html>test</html>"
        assert mock_get.call_count == 1  # Second call served from cache!
