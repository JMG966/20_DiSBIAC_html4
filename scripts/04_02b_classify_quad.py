"""
04_02b_classify_quad.py — Filtre morphologique quadrilitère

Applique classify_quad() sur mot_ar_norm de chaque entrée.

Méthode d'exclusion :
  - Entrées dont la structure quad est identifiée → 04_02b_resolus.csv
    (colonnes quad_struct et racine_ar renseignées)
  - Toutes les autres → 04_02b_residuel.csv
    (alimentent l'étape suivante 04_02c)

Entrée  : travail/residuels/04_02a.csv
Sorties : travail/resolus/04_02b_resolus.csv
          travail/residuels/04_02b_residuel.csv
"""
import csv
import sys
from pathlib import Path

ROOT    = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'
sys.path.insert(0, str(SCRIPTS))

CSV_IN       = ROOT / 'travail' / 'residuels' / '04_02a.csv'
CSV_RESOLUS  = ROOT / 'travail' / 'resolus'   / '04_02b_resolus.csv'
CSV_RESIDUEL = ROOT / 'travail' / 'residuels' / '04_02b_residuel.csv'

_MEDIANE = {'ا', 'و', 'ي'}

# ---------------------------------------------------------------------------
# Méthode de correspondance
# Un pattern est une chaîne comme 'C1C2اC3يC4' :
#   • Cn  = slot radical (la lettre du mot à cette position doit être ≠ ا/و/ي
#           et cohérente avec les autres occurrences du même Cn)
#   • lettre fixe = le mot doit avoir exactement cette lettre à cette position
# La racine_ar retournée = les lettres aux positions Cn dans l'ordre du mot.
# ---------------------------------------------------------------------------

_QUAD_PATTERNS: list[str] = [
    # n = 4  (toutes les positions sont radicales)
    'C1C2C1C2',
    'C1C2C1C3',
    'C1C2C3C3',
    'C1C1C2C3',
    'C1C2C3C2',
    'C1C2C3C1',
    'C1C2C3C4',
    # n = 5  médiane en position 4 (index 3)
    'C1C2C2C3C4',   # gémination de C2
    'C1C2C3C3C4',   # gémination de C3
    'C1C2C3C4C4',   # gémination de C4
    'C1C2C1اC2', 'C1C2C1اC3', 'C1C2C3اC3', 'C1C2C3اC4',
    'C1C2C1وC2', 'C1C2C1وC3', 'C1C2C3وC3', 'C1C2C3وC4',
    'C1C2C1يC2', 'C1C2C1يC3', 'C1C2C3يC3', 'C1C2C3يC4',
    # n = 5  médiane en position 3 (index 2)
    'C1C2اC1C2', 'C1C2وC1C2', 'C1C2يC1C2',
    'C1C2اC1C3', 'C1C2وC1C3', 'C1C2يC1C3',
    'C1C2اC3C3', 'C1C2وC3C3', 'C1C2يC3C3',
    'C1C2اC3C2', 'C1C2وC3C2', 'C1C2يC3C2',
    'C1C2اC3C1', 'C1C2وC3C1', 'C1C2يC3C1',
    'C1C2اC3C4', 'C1C2وC3C4', 'C1C2يC3C4',
    # n = 6
    'C1C2C1C2ان',
    'C1C2اC3يC3',
    'C1C2اC3يC4',
]


def _tokenize(pattern: str) -> list[str]:
    """'C1C2اC3يC4' → ['C1', 'C2', 'ا', 'C3', 'ي', 'C4']"""
    tokens: list[str] = []
    i = 0
    while i < len(pattern):
        if pattern[i] == 'C' and i + 1 < len(pattern) and pattern[i + 1].isdigit():
            j = i + 1
            while j < len(pattern) and pattern[j].isdigit():
                j += 1
            tokens.append(pattern[i:j])
            i = j
        else:
            tokens.append(pattern[i])
            i += 1
    return tokens


def _match(word: str, tokens: list[str]) -> str | None:
    """
    Tente de faire correspondre word aux tokens.
    Retourne la racine_ar (lettres aux slots Cn dans l'ordre du mot) si succès,
    None sinon.
    Règle : les slots radicaux Cn ne peuvent pas contenir ا/و/ي.
    """
    if len(word) != len(tokens):
        return None
    slots: dict[str, str] = {}
    racine_chars: list[str] = []
    for ch, tok in zip(word, tokens):
        if tok.startswith('C'):
            if ch in _MEDIANE:
                return None          # radical ≠ ا/و/ي
            if tok in slots:
                if slots[tok] != ch:
                    return None      # incohérence : même slot, lettre différente
            else:
                slots[tok] = ch
            racine_chars.append(ch)
        else:
            if ch != tok:
                return None          # lettre fixe attendue, non trouvée
    return ''.join(racine_chars)


# Pré-tokenisation au chargement du module
_PATTERNS_TOKENIZED: list[tuple[str, list[str]]] = [
    (p, _tokenize(p)) for p in _QUAD_PATTERNS
]


def classify_quad(w: str) -> tuple[str, str]:
    """
    Retourne (structure, racine_ar) si w correspond à l'un des patterns
    quadrilitères, sinon ('', '').
    w = mot_ar_norm (consonnes normalisées uniquement).
    """
    # Gémination en C2=C3 (positions 1-2) = trilitère avec R2 géminé
    # ex. ʾttr → w[1]=='t'==w[2] → √ʾtr, ne doit pas être capturé par C1C2C3C4
    _c2_eq_c3 = len(w) == 4 and w[1] == w[2]

    for pat_str, tokens in _PATTERNS_TOKENIZED:
        if pat_str == 'C1C2C3C4' and _c2_eq_c3:
            continue
        racine = _match(w, tokens)
        if racine is not None:
            return pat_str, racine
    return '', ''


def run() -> None:
    with open(CSV_IN, newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    print(f'04_02b — Entrées chargées : {len(rows)}')

    FIELDNAMES = [
        'id', 'mot_ar', 'mot_ar_norm',
        'quad_struct', 'racine_ar', 'alif_pos',
        'pattern_yaml_norm', 'translit', 'translit_norm', 'lexical_entry',
        'racine_decidee', 'type_forme', 'notes',
    ]

    resolus  = []
    residuel = []
    for row in rows:
        norm = row['mot_ar_norm']
        quad_struct, racine_ar = classify_quad(norm) if norm else ('', '')
        out = {
            'id': row['id'], 'mot_ar': row['mot_ar'], 'mot_ar_norm': norm,
            'quad_struct': quad_struct, 'racine_ar': racine_ar, 'alif_pos': '',
            'pattern_yaml_norm': '', 'translit': row['translit'],
            'translit_norm': row['translit_norm'], 'lexical_entry': row['lexical_entry'],
            'racine_decidee': '', 'type_forme': '', 'notes': '',
        }
        if quad_struct:
            resolus.append(out)
        else:
            residuel.append(out)

    for path, rows_out in [(CSV_RESOLUS, resolus), (CSV_RESIDUEL, residuel)]:
        with open(path, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=FIELDNAMES, quoting=csv.QUOTE_ALL)
            w.writeheader()
            w.writerows(rows_out)

    print(f'  → {CSV_RESOLUS.name}  ({len(resolus)} entrées résolues par quad)')
    print(f'  → {CSV_RESIDUEL.name} ({len(residuel)} entrées à traiter en 04_02d)')


if __name__ == '__main__':
    run()
