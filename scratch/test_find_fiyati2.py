from bs4 import BeautifulSoup
import re

with open('scratch/test_ipo_detail.html', 'r', encoding='utf-8') as f:
    soup = BeautifulSoup(f, 'html.parser')

with open('scratch/fiyati_output2.txt', 'w', encoding='utf-8') as out:
    for elem in soup.find_all(string=re.compile("Fiyatı")):
        parent = elem.parent
        out.write(f"Parent: {parent.name}\n")
        
        # Let's see the parent's parent
        grandparent = parent.parent
        if grandparent:
            out.write(f"Grandparent: {grandparent.name}\n")
            out.write(f"Grandparent text: {grandparent.text}\n")
            out.write("Grandparent HTML:\n")
            out.write(grandparent.prettify())
            out.write("\n")
