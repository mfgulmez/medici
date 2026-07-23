import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from bs4 import BeautifulSoup
import re

with open('scratch/test_ipo_detail.html', 'r', encoding='utf-8') as f:
    soup = BeautifulSoup(f, 'html.parser')

with open('scratch/fiyati_output.txt', 'w', encoding='utf-8') as out:
    for elem in soup.find_all(string=re.compile("Fiyatı")):
        out.write(f"Found 'Fiyatı': {repr(elem)}\n")
        parent = elem.parent
        out.write(f"  Parent: {parent.name} {parent.get('class')}\n")
        if parent.name == 'th':
            td = parent.find_next_sibling('td')
            if td:
                out.write(f"  Sibling TD: {td.text}\n")
            else:
                out.write("  No sibling td\n")
        elif parent.name in ['strong', 'b']:
            out.write(f"  Next sibling: {list(parent.next_siblings)}\n")
