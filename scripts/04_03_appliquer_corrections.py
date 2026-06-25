#!/usr/bin/env python3
"""
04_03_appliquer_corrections.py — Intègre corrections.csv dans 04_02_resolus.csv

Lit travail/manuels/corrections.csv et :
  1. Met à jour les entrées déjà présentes dans 04_02_resolus.csv
     (racine, type_forme, notes écrasés par la valeur manuelle)
  2. Ajoute les entrées présentes dans corrections.csv mais absentes de
     04_02_resolus.csv (entrées résiduelles traitées manuellement)

Entrées : travail/resolus/04_02_resolus.csv
          travail/manuels/corrections.csv
Sortie  : travail/resolus/04_02_resolus.csv  (mis à jour sur place)

Usage :
  python 04_03_appliquer_corrections.py
"""
import csv
import sys
from pathlib import Path

TRAVAIL  = Path(__file__).resolve().parent.parent / 'travail'
MANUELS  = TRAVAIL / 'manuels'
RESOLUS  = TRAVAIL / 'resolus'
CSV_CORR = MANUELS / 'corrections.csv'
CSV_RES  = RESOLUS / '04_02_resolus.csv'


def load_corrections() -> dict:
    """Lit corrections.csv et retourne {id: {racine, type_forme, notes, _row}}."""
    corrections: dict = {}
    if not CSV_CORR.exists():
        print(f'⚠  {CSV_CORR.name} introuvable — aucune correction à appliquer')
        return corrections
    with open(CSV_CORR, newline='', encoding='utf-8') as fh:
        for row in csv.DictReader(fh):
            eid    = row.get('id', '').strip()
            racine = row.get('racine_decidee', '').strip()
            type_f = row.get('type_forme', '').strip()
            notes  = row.get('notes', '').strip()
            if not eid:
                continue
            if racine or type_f:
                corrections[eid] = {
                    'racine':     racine,
                    'type_forme': type_f,
                    'notes':      notes,
                    '_row':       row,
                }
    print(f'  corrections.csv : {len(corrections)} entrées utiles chargées')
    return corrections


def run_once() -> None:
    print('── 04_03 : appliquer corrections ──────────────────────────────')

    corrections = load_corrections()
    if not corrections:
        return

    if not CSV_RES.exists():
        print(f'✗ {CSV_RES.name} introuvable — relancer 04_02e_extract_root.py d\'abord')
        return

    with open(CSV_RES, newline='', encoding='utf-8') as fh:
        reader     = csv.DictReader(fh)
        fieldnames = list(reader.fieldnames or [])
        rows       = list(reader)

    for col in ('type_forme', 'notes'):
        if col not in fieldnames:
            fieldnames.append(col)

    # ── 1. Mise à jour des entrées déjà dans resolus ──────────────────────────
    ids_resolus: set = set()
    n_updated = 0
    for row in rows:
        eid = row.get('id', '').strip()
        ids_resolus.add(eid)
        if eid in corrections:
            c = corrections[eid]
            row['racine_decidee'] = c['racine']
            row['type_forme']     = c['type_forme']
            row['notes']          = c['notes']
            n_updated += 1
    print(f'  Mis à jour dans resolus : {n_updated}')

    # ── 2. Ajout des entrées résiduelles absentes de resolus ──────────────────
    nouvelles = []
    for eid, c in corrections.items():
        if eid in ids_resolus:
            continue
        src = c['_row']
        new_row = {col: '' for col in fieldnames}
        for col in fieldnames:
            if col == 'racine_decidee':
                new_row['racine_decidee'] = c['racine']
            elif col in src:
                new_row[col] = src[col]
        new_row['type_forme'] = c['type_forme']
        new_row['notes']      = c['notes']
        nouvelles.append(new_row)
    if nouvelles:
        rows.extend(nouvelles)
        print(f'  Nouvelles entrées ajoutées : {len(nouvelles)}')
    else:
        print(f'  Aucune nouvelle entrée résiduelle')

    # ── Écriture ──────────────────────────────────────────────────────────────
    with open(CSV_RES, 'w', newline='', encoding='utf-8') as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames,
                                extrasaction='ignore', quoting=csv.QUOTE_ALL)
        writer.writeheader()
        writer.writerows(rows)
    print(f'  → {CSV_RES.name} écrit ({len(rows)} entrées total)')
    print('── Terminé ────────────────────────────────────────────────────')


if __name__ == '__main__':
    run_once()
