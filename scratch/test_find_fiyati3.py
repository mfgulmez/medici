from bs4 import BeautifulSoup
import re

with open('scratch/test_ipo_detail.html', 'r', encoding='utf-8') as f:
    soup = BeautifulSoup(f, 'html.parser')

with open('scratch/fiyati_output3.txt', 'w', encoding='utf-8') as out:
    for elem in soup.find_all(string=re.compile("Fiyatı")):
        parent = elem.parent
        grandparent = parent.parent
        if grandparent and grandparent.name == 'td':
            tr = grandparent.parent
            if tr and tr.name == 'tr':
                out.write("Found TR:\n")
                out.write(tr.prettify())
                out.write("\n")
