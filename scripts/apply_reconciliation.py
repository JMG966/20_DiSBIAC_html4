#!/usr/bin/env python3
"""
apply_reconciliation.py
Applique les décisions de reconciliation_decisions.csv à corrections.csv.

Décisions possibles :
  transfer  — transférer la correction du candidat_choisi vers id_nouveau
  ignore    — rien à faire (le cas ambigu reste "nouveau" pour Pipeline A)
  keep      — garder l'orphelin avec orphelin=true
  delete    — supprimer l'orphelin de corrections.csv

Utilisation : python scripts/apply_reconciliation.py [--decisions chemin.csv]
"""
from __future__ import annotations
import csv
import sys
from pathlib import Path

ROOT        = Path(__file__).resolve().parent.parent
TRAVAIL     = ROOT / 'travail'
CORRECTIONS = TRAVAIL / 'manuels' / 'corrections.csv'
DECISIONS   = TRAVAIL / 'reconciliation_decisions.csv'

FIELDNAMES_13 = [
    'id', 'mot_ar', 'mot_ar_norm', 'quad_struct', 'racine_ar', 'alif_pos',
    'pattern_yaml_norm', 'translit', 'translit_norm', 'lexical_entry',
    'racine_decidee', 'type_forme', 'notes',
]
FIELDNAMES_14 = FIELDNAMES_13 + ['orphelin']


def load_corrections() -> dict[str, dict]:
    result = {}
    with open(CORRECTIONS, encoding='utf-8', newline='') as f:
        for row in csv.DictReader(f):
            result[row['id']] = row
    return result


def save_corrections(corrections: dict[str, dict]) -> None:
    # Détecter si la colonne orphelin est présente
    has_orphelin = any('orphelin' in r for r in corrections.values())
    fieldnames   = FIELDNAMES_14 if has_orphelin else FIELDNAMES_13
    with open(CORRECTIONS, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, quoting=csv.QUOTE_ALL, extrasaction='ignore')
        w.writeheader()
        for row in corrections.values():
            w.writerow(row)


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--decisions', default=str(DECISIONS),
                        help='Chemin du CSV de décisions exporté depuis reconciliation_review.html')
    args = parser.parse_args()

    dec_path = Path(args.decisions)
    if not dec_path.exists():
        # Chercher dans Downloads macOS
        dl = Path.home() / 'Downloads' / 'reconciliation_decisions.csv'
        if dl.exists():
            dec_path = dl
            print(f'  (trouvé dans ~/Downloads/)')
        else:
            print(f'✗ Fichier de décisions introuvable : {dec_path}')
            print(f'  Exportez-le depuis docs/reconciliation_review.html,')
            print(f'  puis relancez : python scripts/apply_reconciliation.py')
            sys.exit(1)

    print(f'Lecture de {dec_path.name} …')
    decisions = {}
    with open(dec_path, encoding='utf-8', newline='') as f:
        for row in csv.DictReader(f):
            decisions[row['id']] = row

    corrections = load_corrections()
    stats = {'transfer': 0, 'ignore': 0, 'keep': 0, 'delete': 0, 'erreur': 0}

    for id_nouveau, dec in decisions.items():
        dtype = dec['type']
        candidat = dec.get('candidat_choisi', '').strip()

        if dtype == 'transfer':
            if not candidat:
                print(f'  ⚠ transfer sans candidat_choisi pour {id_nouveau} → ignoré')
                stats['erreur'] += 1
                continue
            if candidat not in corrections:
                print(f'  ⚠ candidat {candidat} introuvable dans corrections.csv → ignoré')
                stats['erreur'] += 1
                continue
            row = corrections.pop(candidat)
            row['id'] = id_nouveau
            row.pop('orphelin', None)

            if id_nouveau in corrections:
                # FUSION : id_nouveau existe déjà → fusionner les notes
                existing = corrections[id_nouveau]
                print(f'  🔀 fusion : {candidat} + {id_nouveau} → {id_nouveau}  ({row.get("mot_ar","")})')
                # Fusionner lexical_entry et notes (concaténer si différents)
                for field in ('lexical_entry', 'notes'):
                    a = (existing.get(field) or '').strip()
                    b = (row.get(field) or '').strip()
                    if b and b not in a:
                        existing[field] = (a + ' | ' + b).strip(' |')
                # Conserver racine_decidee / type_forme si absent dans existing
                for field in ('racine_decidee', 'type_forme', 'racine_ar', 'quad_struct'):
                    if not existing.get(field) and row.get(field):
                        existing[field] = row[field]
            else:
                corrections[id_nouveau] = row
            print(f'  ✅ transfer : {candidat} → {id_nouveau}  ({row.get("mot_ar","")})')
            stats['transfer'] += 1

        elif dtype == 'ignore':
            stats['ignore'] += 1

        elif dtype == 'keep':
            # S'assurer que orphelin=true reste
            if id_nouveau in corrections:
                corrections[id_nouveau]['orphelin'] = 'true'
            stats['keep'] += 1

        elif dtype == 'delete':
            if id_nouveau in corrections:
                mot = corrections[id_nouveau].get('mot_ar', '')
                del corrections[id_nouveau]
                print(f'  🗑 supprimé : {id_nouveau}  ({mot})')
            stats['delete'] += 1

    save_corrections(corrections)

    print()
    print('═' * 50)
    print(f'  Transferts   : {stats["transfer"]}')
    print(f'  Ignorés      : {stats["ignore"]}')
    print(f'  Gardés       : {stats["keep"]}')
    print(f'  Supprimés    : {stats["delete"]}')
    if stats['erreur']:
        print(f'  Erreurs      : {stats["erreur"]}')
    print(f'  corrections.csv final : {len(corrections)} entrées')
    print('═' * 50)
    print(f'✔ corrections.csv mis à jour.')
    print()
    print('Étape suivante : python scripts/00_pipeline_A.py')


if __name__ == '__main__':
    main()
