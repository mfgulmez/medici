import httpx
from bs4 import BeautifulSoup

client = httpx.Client(timeout=10.0, follow_redirects=True, headers={
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
})
response = client.get("https://halkarz.com/")
soup = BeautifulSoup(response.text, 'html.parser')
cards = soup.find_all('article', class_='index-list')
with open('scratch/ipo.html', 'w', encoding='utf-8') as f:
    for card in cards[:3]:
        f.write(card.prettify())
        f.write("\n" + "-" * 50 + "\n")
