"""
04_02e_extract_root.py — Extraction finale des racines

Méthode d'exclusion :
  Source 1 : 04_02b_resolus.csv  (quad détectés par classify_quad)
             → racine = ar_to_tr(racine_ar)
  Source 2 : 04_02c_resolus.csv  (pattern YAML trouvé)
             → racine = extract_root(norm, pattern, pattern_norm)

  Le résiduel de 04_02c est traité par 04_02d_split_residuel ;
  les tronçons alimentent saisie_manuelle.html → 04_03_appliquer_corrections.py.

Entrées : travail/resolus/04_02b_resolus.csv
          travail/resolus/04_02c_resolus.csv
          travail/yaml_patterns_tri.csv
Sortie  : travail/resolus/04_02_resolus.csv
"""
import csv
import sys
from pathlib import Path

ROOT    = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'
sys.path.insert(0, str(SCRIPTS))

from _01_norm import normalise_ar, ar_to_tr

CSV_B_RESOLUS = ROOT / 'travail' / 'resolus' / '04_02b_resolus.csv'
CSV_C_RESOLUS = ROOT / 'travail' / 'resolus' / '04_02c_resolus.csv'
CSV_EMPRUNTS  = ROOT / 'travail' / 'resolus' / '04_01b_emprunts.csv'
YAML_PATS_CSV = ROOT / 'travail' / 'yaml_patterns_tri.csv'
CSV_OUT       = ROOT / 'travail' / 'resolus' / '04_02_resolus.csv'

RADICAL_TRI   = frozenset('فعل')
RADICAL_QUAD  = frozenset('فعلط')
RADICAL_QUINT = frozenset('فعلطك')

RADICAL_ORDER_TRI   = ['ف', 'ع', 'ل']
RADICAL_ORDER_QUAD  = ['ف', 'ع', 'ل', 'ط']
RADICAL_ORDER_QUINT = ['ف', 'ع', 'ل', 'ط', 'ك']

FIELDNAMES_OUT = [
    'id', 'mot_ar', 'mot_ar_norm',
    'quad_struct', 'racine_ar', 'alif_pos',
    'pattern_yaml_norm', 'translit', 'translit_norm', 'lexical_entry',
    'racine_decidee', 'type_forme', 'notes',
]


def extract_root(word_n: str, pattern: str, pattern_norm: str) -> str:
    """Extrait la racine depuis word_n en suivant le gabarit du pattern."""
    pattern_struct = normalise_ar(pattern)
    if RADICAL_QUINT.issubset(set(pattern_norm)):
        radicals = RADICAL_QUINT
        order    = RADICAL_ORDER_QUINT
    elif RADICAL_QUAD.issubset(set(pattern_norm)):
        radicals = RADICAL_QUAD
        order    = RADICAL_ORDER_QUAD
    elif RADICAL_TRI.issubset(set(pattern_norm)):
        radicals = RADICAL_TRI
        order    = RADICAL_ORDER_TRI
    else:
        return ''
    mapping: dict = {}
    for wc, pc in zip(word_n, pattern_struct):
        if pc in radicals and pc not in mapping:
            mapping[pc] = wc
    root_ar = ''.join(mapping.get(ph, '') for ph in order)
    return ar_to_tr(root_ar)


def run() -> None:
    # Patterns : pattern_norm → pattern arabe (pour extract_root)
    patterns_map: dict = {}
    with open(YAML_PATS_CSV, newline='', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            patterns_map.setdefault(row['pattern_norm'], row['pattern'])
    print(f'04_02d — {len(patterns_map)} patterns chargés')

    rows_out: list[dict] = []

    # ── Source 1 : 04_02b_resolus (quad_struct + racine_ar) ──────────────────
    with open(CSV_B_RESOLUS, newline='', encoding='utf-8') as f:
        b_rows = list(csv.DictReader(f))
    print(f'04_02d — 04_02b_resolus : {len(b_rows)} entrées')

    for row in b_rows:
        racine = ar_to_tr(row['racine_ar'])
        rows_out.append({
            'id'               : row['id'],
            'mot_ar'           : row['mot_ar'],
            'mot_ar_norm'      : row['mot_ar_norm'],
            'quad_struct'      : row.get('quad_struct', ''),
            'racine_ar'        : row.get('racine_ar', ''),
            'alif_pos'         : row.get('alif_pos', ''),
            'pattern_yaml_norm': '',
            'translit'         : row['translit'],
            'translit_norm'    : row['translit_norm'],
            'lexical_entry'    : row['lexical_entry'],
            'racine_decidee'   : racine,
            'type_forme'       : '',
            'notes'            : '',
        })

    # ── Source 2 : 04_02c_resolus (pattern_yaml_norm) ────────────────────────
    with open(CSV_C_RESOLUS, newline='', encoding='utf-8') as f:
        d_rows = list(csv.DictReader(f))
    print(f'04_02d — 04_02c_resolus : {len(d_rows)} entrées')

    for row in d_rows:
        pattern_norm = row['pattern_yaml_norm']
        norm         = row['mot_ar_norm']
        pattern      = patterns_map.get(pattern_norm, '')
        racine       = extract_root(norm, pattern, pattern_norm) if pattern else ''
        rows_out.append({
            'id'               : row['id'],
            'mot_ar'           : row['mot_ar'],
            'mot_ar_norm'      : norm,
            'quad_struct'      : row.get('quad_struct', ''),
            'racine_ar'        : row.get('racine_ar', ''),
            'alif_pos'         : row.get('alif_pos', ''),
            'pattern_yaml_norm': pattern_norm,
            'translit'         : row['translit'],
            'translit_norm'    : row['translit_norm'],
            'lexical_entry'    : row['lexical_entry'],
            'racine_decidee'   : racine,
            'type_forme'       : '',
            'notes'            : '',
        })

    # ── Source 3 : 04_01b_emprunts (emprunts simples sans pattern) ──────────────
    if CSV_EMPRUNTS.exists():
        with open(CSV_EMPRUNTS, newline='', encoding='utf-8') as f:
            e_rows = list(csv.DictReader(f))
        print(f'04_02d — 04_01b_emprunts : {len(e_rows)} entrées')
        for row in e_rows:
            rows_out.append({
                'id'               : row['id'],
                'mot_ar'           : row['mot_ar'],
                'mot_ar_norm'      : row.get('mot_ar_norm', ''),
                'quad_struct'      : '',
                'racine_ar'        : '',
                'alif_pos'         : '',
                'pattern_yaml_norm': '',
                'translit'         : row['translit'],
                'translit_norm'    : row.get('translit_norm', ''),
                'lexical_entry'    : row['lexical_entry'],
                'racine_decidee'   : '',
                'type_forme'       : 'emprunt',
                'notes'            : '',
            })
    else:
        print(f'04_02d — 04_01b_emprunts : fichier introuvable')

    # ── Sortie ────────────────────────────────────────────────────────────────
    with open(CSV_OUT, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=FIELDNAMES_OUT)
        w.writeheader()
        w.writerows(rows_out)

    n_rac = sum(1 for r in rows_out if r['racine_decidee'])
    n_pat = sum(1 for r in rows_out if r['pattern_yaml_norm'])
    n_emp = sum(1 for r in rows_out if r['type_forme'] == 'emprunt')
    e_count = len(e_rows) if CSV_EMPRUNTS.exists() else 0
    print(f'  → {CSV_OUT.name} : {len(rows_out)} lignes '
          f'({len(b_rows)} quad + {len(d_rows)} pattern + {e_count} emprunts), '
          f'{n_rac} avec racine, {n_pat} avec pattern_yaml_norm, {n_emp} emprunts')


if __name__ == '__main__':
    run()
