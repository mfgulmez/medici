import httpx
from bs4 import BeautifulSoup

client = httpx.Client(timeout=10.0, follow_redirects=True, headers={
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
})
response = client.get("https://halkarz.com/metgun-enerji-yatirimlari-a-s/")
with open('scratch/test_ipo_detail.html', 'w', encoding='utf-8') as f:
    f.write(response.text)
