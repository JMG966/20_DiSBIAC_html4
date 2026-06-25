#!/usr/bin/env python3
"""
consolidate.py — Consolide toutes les corrections dans travail/racines.csv

Sources lues :
  - travail/resolus/04_02_resolus.csv      (racines calculées automatiquement)
  - travail/manuels/corrections_*.csv      (corrections manuelles)

Sortie :
  - travail/racines.csv                    (base unique, jamais écrasée, enrichie)

Clé : id complet (ex. f1-q6-k1-n1-x3)
Règles :
  - Entrée absente de racines.csv → ajoutée (confiance=auto ou manuel)
  - Entrée déjà présente, même racine_decidee → aucune action
  - Entrée déjà présente, racine différente → mise à jour + ancienne valeur
    archivée dans le champ 'historique' (JSON list)

Colonnes de racines.csv :
  id, mot_ar_norm, translit_norm, racine_decidee, type_forme, notes,
  confiance, version_ajout, historique
"""
import csv
import glob
import json
from datetime import datetime
from pathlib import Path

ROOT     = Path(__file__).resolve().parent.parent
TRAVAIL  = ROOT / 'travail'
MANUELS  = TRAVAIL / 'manuels'
RESOLUS  = TRAVAIL / 'resolus' / '04_02_resolus.csv'
RACINES  = TRAVAIL / 'racines.csv'

FIELDNAMES = ['id', 'mot_ar_norm', 'translit_norm', 'racine_decidee',
              'type_forme', 'notes', 'confiance', 'version_ajout', 'historique']


def load_racines() -> dict:
    """Charge racines.csv existant → {id: row_dict}."""
    if not RACINES.exists():
        return {}
    with open(RACINES, newline='', encoding='utf-8') as f:
        return {r['id']: r for r in csv.DictReader(f)}


def save_racines(racines: dict) -> None:
    with open(RACINES, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES,
                                extrasaction='ignore', quoting=csv.QUOTE_ALL)
        writer.writeheader()
        writer.writerows(racines.values())


def upsert(racines: dict, entry_id: str, mot_ar_norm: str, translit_norm: str,
           racine: str, type_forme: str, notes: str, confiance: str,
           stats: dict) -> None:
    """Insère ou met à jour une entrée dans racines."""
    ts = datetime.now().strftime('%Y-%m-%dT%H:%M:%S')
    if entry_id not in racines:
        racines[entry_id] = {
            'id':            entry_id,
            'mot_ar_norm':   mot_ar_norm,
            'translit_norm': translit_norm,
            'racine_decidee': racine,
            'type_forme':    type_forme,
            'notes':         notes,
            'confiance':     confiance,
            'version_ajout': ts,
            'historique':    '[]',
        }
        stats['ajouts'] += 1
    else:
        existing = racines[entry_id]
        if existing['racine_decidee'] == racine and existing['type_forme'] == type_forme:
            stats['inchanges'] += 1
            return
        # Archiver l'ancienne valeur
        hist = json.loads(existing.get('historique') or '[]')
        hist.append({
            'racine_decidee': existing['racine_decidee'],
            'type_forme':     existing['type_forme'],
            'date':           existing.get('version_ajout', ''),
        })
        existing['historique']    = json.dumps(hist, ensure_ascii=False)
        existing['racine_decidee'] = racine
        existing['type_forme']    = type_forme
        if notes:
            existing['notes']     = notes
        existing['confiance']     = confiance
        existing['version_ajout'] = ts
        stats['mises_a_jour'] += 1


def run() -> None:
    racines = load_racines()
    stats = {'ajouts': 0, 'mises_a_jour': 0, 'inchanges': 0, 'ignores': 0}
    print(f'  racines.csv existant : {len(racines)} entrées')

    # ── 1. 04_02_resolus.csv (racines auto) ──────────────────────────────────
    if RESOLUS.exists():
        with open(RESOLUS, newline='', encoding='utf-8') as f:
            rows = list(csv.DictReader(f))
        n = 0
        for row in rows:
            eid    = row.get('id', '').strip()
            racine = row.get('racine', '').strip()
            type_f = row.get('type_forme', '').strip()
            if not eid or (not racine and type_f != 'emprunt'):
                stats['ignores'] += 1
                continue
            upsert(racines, eid,
                   mot_ar_norm   = row.get('mot_ar_norm', '').strip(),
                   translit_norm = row.get('translit_norm', '').strip(),
                   racine        = racine,
                   type_forme    = type_f,
                   notes         = row.get('notes', '').strip(),
                   confiance     = 'auto',
                   stats         = stats)
            n += 1
        print(f'  [04_02_resolus.csv]  {n} entrées traitées')
    else:
        print(f'  ⚠  {RESOLUS} introuvable')

    # ── 2. corrections_*.csv (corrections manuelles) ─────────────────────────
    fichiers = sorted(MANUELS.glob('corrections_*.csv'))
    for f in fichiers:
        with open(f, newline='', encoding='utf-8') as fh:
            rows = list(csv.DictReader(fh))
        n = 0
        for row in rows:
            eid    = row.get('id', '').strip()
            racine = row.get('racine_decidee', '').strip()
            type_f = row.get('type_forme', '').strip()
            if not eid or (not racine and type_f != 'emprunt'):
                stats['ignores'] += 1
                continue
            upsert(racines, eid,
                   mot_ar_norm   = row.get('mot_ar_norm', '').strip(),
                   translit_norm = row.get('translit_norm', '').strip(),
                   racine        = racine,
                   type_forme    = type_f,
                   notes         = row.get('notes', '').strip(),
                   confiance     = 'manuel',
                   stats         = stats)
            n += 1
        if n:
            print(f'  [{f.name}]  {n} entrées traitées')

    save_racines(racines)
    print(f'\n  ── Résultat ──')
    print(f'  Total racines.csv    : {len(racines)}')
    print(f'  Ajouts               : {stats["ajouts"]}')
    print(f'  Mises à jour         : {stats["mises_a_jour"]}')
    print(f'  Inchangées           : {stats["inchanges"]}')
    print(f'  Ignorées (sans data) : {stats["ignores"]}')
    print(f'  → {RACINES}')


if __name__ == '__main__':
    print('── consolidate.py ──────────────────────────────────────────')
    run()
    print('── Terminé ─────────────────────────────────────────────────')
