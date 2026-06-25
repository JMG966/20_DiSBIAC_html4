#!/usr/bin/env python3
"""
diag_structure_consonnes.py — Classifie les entrées de 100_corpus_a_traiter.csv
selon la structure consonantique de la translittération.

Appliqué uniquement aux entrées avec exactement 4 consonnes dans la translit.

Sortie : travail/diag_structure_consonnes.csv
"""
import csv
import re
from pathlib import Path
from collections import Counter

ROOT   = Path(__file__).resolve().parent.parent.parent
CORPUS = ROOT / 'travail' / '100_corpus_a_traiter.csv'
OUT    = ROOT / 'travail' / 'diag_structure_consonnes.csv'

# Retire les voyelles brèves (a, i, u) et la tāʾ marbūṭa (ẗ) — jamais radicale
# Dégémine ensuite (šadda : deux consonnes identiques consécutives → une seule)
def strip_vowels(tr: str) -> str:
    s = re.sub(r'[aiuẗ]', '', tr)
    s = re.sub(r'(.)\1+', r'\1', s)
    return s

def classify(cons: str) -> str:
    """Classifie une séquence de 4 consonnes selon les 6 structures."""
    if len(cons) != 4:
        return ''
    w = list(cons)
    c1, c2, c3, c4 = w
    if c1 == c2:                              return 'C1C1C2C3'  # géminé en tête
    if c1 == c3 and c2 == c4:                return 'C1C2C1C2'  # bigramme redoublé
    if c1 == c3 and c2 != c4:                return 'C1C2C1C3'  # C1 répété, C3 nouveau
    if c3 == c4 and c1 != c3:                return 'C1C2C3C3'  # géminé final
    if c2 == c4 and c1 != c3:                return 'C1C2C3C2'  # C2 répété en finale
    if c1 == c4 and c1 != c2 and c1 != c3:   return 'C1C2C3C1'  # C1 répété en finale
    if len(set(w)) == 4:                      return 'C1C2C3C4'  # 4 consonnes distinctes
    return 'AUTRE'

FIELDNAMES_OUT = [
    'id', 'mot_ar', 'mot_ar_norm', 'translit', 'translit_norm',
    'consonnes', 'structure', 'racine_proposee', 'lexical_entry',
]

with open(CORPUS, newline='', encoding='utf-8') as f:
    entries = list(csv.DictReader(f))

rows_out = []
stats    = Counter()
n_not4   = 0

for e in entries:
    tr   = e.get('translit', '').strip()
    cons = strip_vowels(tr) if tr else ''
    cl   = classify(cons) if cons else ''

    if not cons or len(cons) != 4:
        n_not4 += 1
        continue

    stats[cl] += 1
    rows_out.append({
        'id':              e['id'],
        'mot_ar':          e['mot_ar'],
        'mot_ar_norm':     e['mot_ar_norm'],
        'translit':        tr,
        'translit_norm':   e.get('translit_norm', ''),
        'consonnes':       cons,
        'structure':       cl,
        'racine_proposee': cons,   # dans tous les cas de len==4, la racine = les 4 consonnes
        'lexical_entry':   e.get('lexical_entry', ''),
    })

with open(OUT, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=FIELDNAMES_OUT)
    w.writeheader()
    # Tri par structure puis par id
    rows_out.sort(key=lambda r: (r['structure'], r['id']))
    w.writerows(rows_out)

print(f"Entrées totales dans le corpus : {len(entries)}")
print(f"  dont len(consonnes) ≠ 4      : {n_not4}  (ignorées ici)")
print(f"  dont len(consonnes) = 4      : {len(rows_out)}")
print()
print("Structure      Nbre")
for cl in ['C1C2C1C2', 'C1C2C1C3', 'C1C2C3C3', 'C1C1C2C3', 'C1C2C3C2', 'C1C2C3C1', 'C1C2C3C4', 'AUTRE']:
    if stats[cl]:
        print(f"  {cl:<14} {stats[cl]:>5}")
print()
print(f"→ {OUT.name} écrit ({len(rows_out)} lignes)")
