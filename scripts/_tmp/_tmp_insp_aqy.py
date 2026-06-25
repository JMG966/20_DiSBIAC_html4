import csv
from bs4 import BeautifulSoup

print('=== Dans diag_diff_residu.csv ===')
with open('travail/diag_diff_residu.csv', newline='', encoding='utf-8') as f:
    for row in csv.DictReader(f):
        ar = row.get('ar_word', '')
        if 'عقي' in ar or 'عقى' in ar:
            print(f"  ar={ar!r}  tr={row['tr_word']!r}  | {row['lexical_entry'][:70]}")

print()
print('=== Dans 04i.html ===')
with open('docs/20260325_DiSBIAC_04i.html', encoding='utf-8') as f:
    soup = BeautifulSoup(f, 'html.parser')
for p in soup.find_all('p', class_='lexical_entry_header'):
    strong = p.find('strong')
    if strong:
        txt = strong.get_text(' ', strip=True)
        if 'عقي' in txt or 'عقى' in txt:
            print(f"  data-cas={p.get('data-cas')!r}  strong={txt[:70]!r}")
