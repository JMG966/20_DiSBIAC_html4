"""
04_02a_norm.py — Normalisation des entrées du résiduel

Lit travail/04_01c_residuel.csv et ajoute pour chaque entrée :
  mot_ar_norm   — normalise_ar(mot_ar, translit, tanween)
  translit_norm — normalise_tr(translit)

Entrée  : travail/residuels/04_01c_residuel.csv
Sortie  : travail/residuels/04_02a.csv
"""
import csv
import sys
from pathlib import Path

ROOT    = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'
sys.path.insert(0, str(SCRIPTS))

from _01_norm import normalise_ar, normalise_tr

CSV_IN  = ROOT / 'travail' / 'residuels' / '04_01c_residuel.csv'
CSV_OUT = ROOT / 'travail' / 'residuels' / '04_02a.csv'

FIELDNAMES_OUT = [
    'id', 'mot_ar', 'mot_ar_norm',
    'quad_struct', 'racine_ar', 'alif_pos',
    'pattern_yaml_norm', 'translit', 'translit_norm', 'lexical_entry',
    'racine_decidee', 'type_forme', 'notes',
]


def run() -> None:
    with open(CSV_IN, newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    print(f'04_02a — Résiduel chargé : {len(rows)} entrées')

    rows_out = []
    for row in rows:
        mot_ar   = row['mot_ar']
        translit = row['translit']
        tanween  = row.get('tanween', '')
        rows_out.append({
            'id'               : row['id'],
            'mot_ar'           : mot_ar,
            'mot_ar_norm'      : normalise_ar(mot_ar, translit, tanween) if mot_ar else '',
            'quad_struct'      : '',
            'racine_ar'        : '',
            'alif_pos'         : '',
            'pattern_yaml_norm': '',
            'translit'         : translit,
            'translit_norm'    : normalise_tr(translit) if translit else '',
            'lexical_entry'    : row['lexical_entry'],
            'racine_decidee'   : '',
            'type_forme'       : '',
            'notes'            : '',
        })

    with open(CSV_OUT, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=FIELDNAMES_OUT, quoting=csv.QUOTE_ALL)
        w.writeheader()
        w.writerows(rows_out)

    print(f'  → {CSV_OUT.name} écrit ({len(rows_out)} lignes)')


if __name__ == '__main__':
    run()
