import csv
from pathlib import Path
from bs4 import BeautifulSoup

# Charger tous les ar_word classés par le diagnostic (tous CSV diff)
diag_csv_files = {
    'emprunt':    'travail/diag_diff_emprunt.csv',
    'sqrt':       'travail/diag_diff_sqrt_present.csv',
    'manuel':     'travail/diag_diff_manuel.csv',
    'yaml':       'travail/diag_diff_yaml.csv',
    'r1w':        'travail/diag_diff_r1w.csv',
    'no_long':    'travail/diag_diff_no_long_sk3.csv',
    'sqrt_body':  'travail/diag_diff_sqrt_body.csv',
    'fawil':      'travail/diag_diff_fawil.csv',
    'no_long4':   'travail/diag_diff_no_long_sk4.csv',
    'residu':     'travail/diag_diff_residu.csv',
}

diag_by_ar = {}  # ar_word -> cas (premier match)
for cas, path in diag_csv_files.items():
    p = Path(path)
    if not p.exists():
        print(f'ABSENT: {path}')
        continue
    with open(p, newline='', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            ar = row.get('ar_word', '')
            if ar and ar not in diag_by_ar:
                diag_by_ar[ar] = cas

print(f'Diagnostic: {len(diag_by_ar)} ar_word distincts classés')

# Charger les entrées du pipeline 04i.html
with open('docs/20260325_DiSBIAC_04i.html', encoding='utf-8') as f:
    soup = BeautifulSoup(f, 'html.parser')

pipeline_rows = []
for p in soup.find_all('p', class_='lexical_entry_header'):
    cas = p.get('data-cas')
    strong = p.find('strong')
    if strong:
        tokens = strong.get_text(' ', strip=True).split()
        ar = tokens[0] if tokens else ''
    else:
        ar = ''
    pipeline_rows.append((ar, cas))

total = len(pipeline_rows)
done  = sum(1 for _, cas in pipeline_rows if cas is not None)
todo  = total - done
print(f'Pipeline 04i.html: total={total}, traitées={done}, non traitées={todo}')

# Entrées traitées pipeline mais classées residu dans diagnostic
conflict = []
for ar, pip_cas in pipeline_rows:
    if pip_cas is None:
        continue
    diag_cas = diag_by_ar.get(ar, 'INCONNU')
    if diag_cas == 'residu' or diag_cas == 'INCONNU':
        conflict.append((ar, pip_cas, diag_cas))

print(f'\nEntrées pipeline traitées mais residu/inconnu dans diagnostic: {len(conflict)}')
for ar, pip, diag in conflict[:30]:
    print(f'  {ar}  pipeline={pip}  diag={diag}')
