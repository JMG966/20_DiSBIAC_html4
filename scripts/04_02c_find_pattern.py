"""
04_02c_find_pattern.py — Correspondance pattern YAML

Méthode d'exclusion :
  - Entrées dont mot_ar_norm correspond à un pattern YAML → 04_02c_resolus.csv
    (colonne pattern_yaml_norm renseignée)
  - Toutes les autres → 04_02c_residuel.csv
    (entrées sans pattern : à traiter manuellement)

Entrée  : travail/residuels/04_02b_residuel.csv
          travail/yaml_patterns_tri.csv
Sorties : travail/resolus/04_02c_resolus.csv
          travail/residuels/04_02c_residuel.csv
"""
import csv
import sys
from pathlib import Path

ROOT    = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'
sys.path.insert(0, str(SCRIPTS))

from _01_norm import normalise_ar

CSV_IN        = ROOT / 'travail' / 'residuels' / '04_02b_residuel.csv'
CSV_RESOLUS   = ROOT / 'travail' / 'resolus'   / '04_02c_resolus.csv'
CSV_RESIDUEL  = ROOT / 'travail' / 'residuels' / '04_02c_residuel.csv'
YAML_PATS_CSV = ROOT / 'travail' / 'yaml_patterns_tri.csv'

RADICAL_TRI   = frozenset('فعل')
RADICAL_QUAD  = frozenset('فعلط')
RADICAL_QUINT = frozenset('فعلطك')

FIELDNAMES = [
    'id', 'mot_ar', 'mot_ar_norm',
    'quad_struct', 'racine_ar', 'alif_pos',
    'pattern_yaml_norm', 'translit', 'translit_norm', 'lexical_entry',
    'racine_decidee', 'type_forme', 'notes',
]

all_patterns: list = []


def corresp(word_n: str, pattern: str, pattern_norm: str) -> bool:
    pattern_struct = normalise_ar(pattern)
    if len(word_n) != len(pattern_struct):
        return False
    if RADICAL_QUINT.issubset(set(pattern_norm)):
        radicals = RADICAL_QUINT
    elif RADICAL_QUAD.issubset(set(pattern_norm)):
        radicals = RADICAL_QUAD
    elif RADICAL_TRI.issubset(set(pattern_norm)):
        radicals = RADICAL_TRI
    else:
        return False
    mapping = {}
    for wc, pc in zip(word_n, pattern_struct):
        if pc in radicals:
            if wc == 'ا':
                return False          # alif interdit en position radicale
            if mapping.setdefault(pc, wc) != wc:
                return False
        elif wc != pc:
            return False
    return True


def find_pattern(word_n: str) -> str:
    """Retourne pattern_yaml_norm du premier pattern correspondant, ou ''."""
    for pattern, pattern_norm in all_patterns:
        if corresp(word_n, pattern, pattern_norm):
            return pattern_norm
    return ''


def run() -> None:
    global all_patterns
    all_patterns = []
    seen: set = set()
    n_invalid = 0
    with open(YAML_PATS_CSV, newline='', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            pn = row['pattern_norm']
            pn_set = set(pn)
            if not (RADICAL_TRI.issubset(pn_set) or
                    RADICAL_QUAD.issubset(pn_set) or
                    RADICAL_QUINT.issubset(pn_set)):
                n_invalid += 1
                continue
            struct = normalise_ar(row['pattern'])
            if struct not in seen:
                seen.add(struct)
                all_patterns.append((row['pattern'], pn))
    print(f'04_02c — {len(all_patterns)} patterns valides ({n_invalid} rejetés)')

    with open(CSV_IN, newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    print(f'04_02c — Entrées chargées : {len(rows)}')

    resolus  = []
    residuel = []
    for row in rows:
        norm = row['mot_ar_norm']
        pattern_yaml_norm = find_pattern(norm) if norm else ''
        out = {
            'id': row['id'], 'mot_ar': row['mot_ar'], 'mot_ar_norm': norm,
            'quad_struct': row.get('quad_struct', ''), 'racine_ar': row.get('racine_ar', ''),
            'alif_pos': row.get('alif_pos', ''),
            'pattern_yaml_norm': pattern_yaml_norm,
            'translit': row['translit'], 'translit_norm': row['translit_norm'],
            'lexical_entry': row['lexical_entry'],
            'racine_decidee': '', 'type_forme': '', 'notes': '',
        }
        if pattern_yaml_norm:
            resolus.append(out)
        else:
            residuel.append(out)

    for path, rows_out in [(CSV_RESOLUS, resolus), (CSV_RESIDUEL, residuel)]:
        with open(path, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=FIELDNAMES, quoting=csv.QUOTE_ALL)
            w.writeheader()
            w.writerows(rows_out)

    print(f'  → {CSV_RESOLUS.name}  ({len(resolus)} entrées résolues par pattern YAML)')
    print(f'  → {CSV_RESIDUEL.name} ({len(residuel)} entrées à traiter manuellement)')


if __name__ == '__main__':
    run()
