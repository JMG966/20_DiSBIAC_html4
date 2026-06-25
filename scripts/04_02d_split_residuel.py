"""
04_02d_split_residuel.py — Résiduel → flag.csv

Prend les entrées sans pattern YAML (04_02c_residuel.csv) et produit un
unique fichier flag.csv pour le travail manuel via saisie_manuelle.html.

  Filtre d'exclusion : les entrées dont l'id est déjà présent dans
  travail/manuels/corrections.csv avec racine_decidee non vide sont
  considérées comme TRAITÉES et exclues de flag.csv.

Entrée  : travail/residuels/04_02c_residuel.csv
          travail/manuels/corrections.csv  (exclusion)
Sortie  : travail/manuels/flag.csv
"""
import csv
from pathlib import Path

ROOT      = Path(__file__).resolve().parent.parent
RESIDUELS = ROOT / 'travail' / 'residuels'
MANUELS   = ROOT / 'travail' / 'manuels'

CSV_IN       = RESIDUELS / '04_02c_residuel.csv'
CSV_CORR     = MANUELS   / 'corrections.csv'
CSV_FLAG_OUT = MANUELS   / 'flag.csv'

# Schéma unifié (identique à corrections.csv)
FN_UNIFIED = [
    'id', 'mot_ar', 'mot_ar_norm',
    'quad_struct', 'racine_ar', 'alif_pos',
    'pattern_yaml_norm', 'translit', 'translit_norm', 'lexical_entry',
    'racine_decidee', 'type_forme', 'notes',
]


# ── Helpers ───────────────────────────────────────────────────────────────────

def alif_pos(norm: str) -> str:
    """Retourne la liste (str) des positions 1-based de ا dans norm."""
    positions = [i + 1 for i, c in enumerate(norm) if c == 'ا']
    return str(positions) if positions else ''


def to_flag_row(row: dict) -> dict:
    """Projette une ligne d'entrée vers le schéma unifié de flag.csv."""
    return {
        'id':                row['id'],
        'mot_ar':            row['mot_ar'],
        'mot_ar_norm':       row['mot_ar_norm'],
        'quad_struct':       '',
        'racine_ar':         '',
        'alif_pos':          alif_pos(row.get('mot_ar_norm', '')),
        'pattern_yaml_norm': '',
        'translit':          row.get('translit', ''),
        'translit_norm':     row.get('translit_norm', ''),
        'lexical_entry':     row.get('lexical_entry', ''),
        'racine_decidee':    '',
        'type_forme':        '',
        'notes':             '',
    }


def load_ids_valides() -> set:
    """
    Retourne l'ensemble des id déjà traités : présents dans corrections.csv
    avec racine_decidee ou type_forme non vide.
    Ces entrées ne seront pas réécrites dans flag.csv.
    """
    valides: set = set()
    if CSV_CORR.exists():
        with open(CSV_CORR, newline='', encoding='utf-8') as f:
            for row in csv.DictReader(f):
                if row.get('racine_decidee', '').strip() or row.get('type_forme', '').strip():
                    valides.add(row['id'])
    return valides


# ── run ────────────────────────────────────────────────────────────────────────

def run() -> None:
    MANUELS.mkdir(parents=True, exist_ok=True)

    with open(CSV_IN, newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    print(f'04_02d — Entrées chargées : {len(rows)}')

    # ── Exclusion des entrées déjà validées dans corrections.csv ─────────────
    ids_valides = load_ids_valides()
    avant = len(rows)
    rows = [r for r in rows if r['id'] not in ids_valides]
    print(f'04_02d — Déjà validés (exclus) : {avant - len(rows):5d}')
    print(f'04_02d — Restant à traiter     : {len(rows):5d}')

    # ── Production de flag.csv ────────────────────────────────────────────────
    flag_rows = [to_flag_row(r) for r in rows]
    with open(CSV_FLAG_OUT, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=FN_UNIFIED, quoting=csv.QUOTE_ALL)
        w.writeheader()
        w.writerows(flag_rows)

    print(f'\n  → {CSV_FLAG_OUT.name} écrit ({len(flag_rows)} entrées)')


if __name__ == '__main__':
    run()
