"""
_tmp_add_racine.py — Injection de √racine dans 20260325_DiSBIAC_04.html

Pour chaque entrée de travail/all_entries.csv où racine != '' :
  - Localise le div.lexical_entry par son id
  - Dans le premier <strong> du header, trouve la translittération
  - Insère ' √{racine}' immédiatement après la translittération

Entrée  : docs/20260325_DiSBIAC_04.html
          travail/all_entries.csv  (colonnes : id, translit, racine)
Sortie  : docs/20260325_DiSBIAC_04.html  (sur place)
"""
import csv
import re
import sys
from pathlib import Path
from bs4 import BeautifulSoup
from bs4.element import NavigableString, Tag

ROOT    = Path(__file__).resolve().parent.parent
HTML_IO = ROOT / 'docs'   / '20260325_DiSBIAC_04.html'
CSV_IN  = ROOT / 'travail' / 'all_entries.csv'

# ── Chargement du CSV ─────────────────────────────────────────────────────────

entries = {}   # id → (translit_or_ar, racine, use_ar)
with open(CSV_IN, newline='', encoding='utf-8') as f:
    for row in csv.DictReader(f):
        if row['racine']:
            if row['translit']:
                entries[row['id']] = (row['translit'], row['racine'], False)
            elif row['mot_ar']:
                entries[row['id']] = (row['mot_ar'], row['racine'], True)

n_by_tr = sum(1 for v in entries.values() if not v[2])
n_by_ar = sum(1 for v in entries.values() if v[2])
print(f'{len(entries)} entrées avec racine ({n_by_tr} ancre translit, {n_by_ar} ancre mot_ar)')

# ── Parsing HTML ──────────────────────────────────────────────────────────────

print(f'Lecture de {HTML_IO.name} …')
html_text = HTML_IO.read_text(encoding='utf-8')
soup = BeautifulSoup(html_text, 'html.parser')
print('  Parse terminé.')

# ── Regex pour trouver translit comme mot entier ──────────────────────────────
# Caractères latins étendus utilisés dans la translittération DIN 31635

_LATIN = r'[A-Za-z\u00C0-\u024F\u1E00-\u1EFF\u02BE\u02BF\u02BC]'

def make_pat(translit: str) -> re.Pattern:
    """Pattern : translit comme mot entier (non suivi d'une lettre latine)."""
    return re.compile(re.escape(translit) + r'(?!' + _LATIN + r')')

# ── Injection ─────────────────────────────────────────────────────────────────

n_ok       = 0
n_already  = 0
n_no_node  = 0
n_no_div   = 0

divs = soup.find_all('div', class_='lexical_entry')
print(f'  {len(divs)} div.lexical_entry trouvés')

for div in divs:
    entry_id = div.get('id', '')
    if entry_id not in entries:
        continue

    translit_or_ar, racine, use_ar = entries[entry_id]
    insert_str = ' √' + racine

    # Premier <strong> du header
    header = div.find('p', class_='lexical_entry_header')
    if not header:
        n_no_div += 1
        continue
    strong = header.find('strong')
    if not strong:
        n_no_div += 1
        continue

    if use_ar:
        # Ancre : mot arabe — chercher dans les nœuds texte du strong
        AR_CONS_RE = re.compile(r'[\u0600-\u06FF][\u0600-\u06FF\u064B-\u065F]*')
        pat = re.compile(re.escape(translit_or_ar))
    else:
        pat = make_pat(translit_or_ar)
    inserted = False

    # Parcourir les nœuds texte DIRECTS du strong (pas les fn-ref/fn-tip)
    for node in list(strong.children):
        if not isinstance(node, NavigableString):
            continue
        text = str(node)
        m = pat.search(text)
        if not m:
            continue
        # Vérifier que √ n'est pas déjà présent juste après
        after = text[m.end():]
        if after.lstrip().startswith('√'):
            n_already += 1
            inserted = True
            break
        # Insérer
        new_text = text[:m.end()] + insert_str + text[m.end():]
        node.replace_with(NavigableString(new_text))
        inserted = True
        n_ok += 1
        break

    if not inserted:
        n_no_node += 1

print(f'  Injectés   : {n_ok}')
print(f'  Déjà faits : {n_already}')
print(f'  Non trouvés (translit absent du nœud texte) : {n_no_node}')
print(f'  Sans div/header/strong : {n_no_div}')

# ── Écriture ──────────────────────────────────────────────────────────────────

print(f'Écriture de {HTML_IO.name} …')
HTML_IO.write_text(str(soup), encoding='utf-8')
print('Terminé.')
