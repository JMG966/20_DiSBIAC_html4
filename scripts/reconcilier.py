#!/usr/bin/env python3
"""
reconcilier.py — Réconcilie corrections.csv avec un nouveau _04.html

À exécuter APRÈS 00_pipeline.py (nouveau ODT) et AVANT 00_pipeline_A.py.

corrections.csv utilise l'id comme clé. Si l'ODT change, les ids peuvent
dériver. Ce script met à jour corrections.csv pour que les décisions manuelles
restent valides après un nouveau ODT.

Pour chaque entrée du nouveau HTML, compare avec corrections.csv :

  CAS 1 — Exact    : id identique → rien à faire
  CAS 2 — x décalé : id absent mais mot_ar_norm trouvé dans le même conteneur
                     parent → id mis à jour automatiquement dans corrections.csv
  CAS 3 — Ambigu   : mot_ar_norm trouvé dans un conteneur différent (déplacement)
                     → signalé dans travail/reconciliation_a_confirmer.csv
  CAS 4 — Nouveau  : absent de corrections.csv → sera traité par Pipeline A
  CAS 5 — Orphelin : dans corrections.csv mais absent du nouveau HTML
                     → marqué orphelin=true dans corrections.csv

Usage : python scripts/reconcilier.py [--html chemin/_04.html]
"""
import csv
import json
import re
import sys
from pathlib import Path

from bs4 import BeautifulSoup

ROOT        = Path(__file__).resolve().parent.parent
DOCS        = ROOT / 'docs'
TRAVAIL     = ROOT / 'travail'

def _latest_04() -> Path:
    """Retourne le _04.html le plus récent dans docs/."""
    candidates = sorted(DOCS.glob('*_04.html'), key=lambda p: p.stat().st_mtime, reverse=True)
    if candidates:
        return candidates[0]
    return DOCS / '20260427_DiSBIAC_04.html'   # fallback

HTML_IN     = _latest_04()
CORRECTIONS = TRAVAIL / 'manuels' / 'corrections.csv'
A_CONFIRMER = TRAVAIL / 'reconciliation_a_confirmer.csv'

FIELDNAMES = [
    'id', 'mot_ar', 'mot_ar_norm', 'quad_struct', 'racine_ar', 'alif_pos',
    'pattern_yaml_norm', 'translit', 'translit_norm', 'lexical_entry',
    'racine_decidee', 'type_forme', 'notes', 'orphelin',
]


def parent_id(entry_id: str) -> str:
    """'f1-q6-k1-n1-x3' → 'f1-q6-k1-n1'"""
    parts = entry_id.rsplit('-x', 1)
    return parts[0] if len(parts) == 2 else entry_id


def load_corrections() -> dict:
    if not CORRECTIONS.exists():
        print(f'✗  {CORRECTIONS} introuvable')
        sys.exit(1)
    with open(CORRECTIONS, newline='', encoding='utf-8') as f:
        return {r['id']: r for r in csv.DictReader(f)}


def save_corrections(corrections: dict) -> None:
    with open(CORRECTIONS, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES,
                                extrasaction='ignore', quoting=csv.QUOTE_ALL)
        writer.writeheader()
        writer.writerows(corrections.values())


def extract_html_entries(html_path: Path) -> list[dict]:
    """Extrait id + mot_ar_norm de chaque div.lexical_entry du HTML."""
    print(f'  Lecture de {html_path.name} …')
    soup = BeautifulSoup(html_path.read_text(encoding='utf-8'), 'html.parser')
    entries = []
    for div in soup.find_all('div', class_='lexical_entry'):
        eid = div.get('id', '').strip()
        if not eid:
            continue
        mot_ar_norm = ''
        header = div.find('p', class_='lexical_entry_header')
        if header:
            strong = header.find('strong')
            if strong:
                ar_match = re.search(r'[\u0600-\u06FF\u0750-\u077F]+', strong.get_text())
                if ar_match:
                    mot_ar_norm = ar_match.group(0)
        entries.append({'id': eid, 'mot_ar_norm': mot_ar_norm})
    print(f'  {len(entries)} entrées trouvées dans le HTML')
    return entries


def run(html_path: Path | None = None) -> None:
    html_path = html_path or HTML_IN
    if not html_path.exists():
        print(f'✗ HTML introuvable : {html_path}')
        sys.exit(1)

    corrections = load_corrections()
    print(f'  corrections.csv : {len(corrections)} entrées')

    html_entries = extract_html_entries(html_path)
    html_ids     = {e['id'] for e in html_entries}

    # Index par (parent_id, mot_ar_norm) → CAS 2
    # Index par mot_ar_norm seul          → CAS 3
    idx_parent_mot: dict[tuple, str] = {}
    idx_mot:        dict[str, list]  = {}
    for cid, row in corrections.items():
        mot = row.get('mot_ar_norm', '')
        idx_parent_mot[(parent_id(cid), mot)] = cid
        idx_mot.setdefault(mot, []).append(cid)

    stats = {'exact': 0, 'x_decale': 0, 'ambigu': 0, 'nouveau': 0, 'orphelin': 0}
    a_confirmer = []

    for entry in html_entries:
        eid = entry['id']
        mot = entry['mot_ar_norm']

        # CAS 1 — id inchangé
        if eid in corrections:
            corrections[eid].pop('orphelin', None)
            stats['exact'] += 1
            continue

        # CAS 2 — même conteneur parent, même mot_ar_norm → x décalé
        key = (parent_id(eid), mot)
        if key in idx_parent_mot:
            ancien_id = idx_parent_mot.pop(key)
            if ancien_id not in corrections:
                # déjà réclamé par une entrée précédente → traiter comme nouveau
                stats['nouveau'] += 1
                continue
            row = corrections.pop(ancien_id)
            # mettre à jour idx_mot pour éviter les doublons
            if mot in idx_mot and ancien_id in idx_mot[mot]:
                idx_mot[mot].remove(ancien_id)
            row['id'] = eid
            corrections[eid] = row
            stats['x_decale'] += 1
            print(f'  x décalé : {ancien_id} → {eid}  ({mot})')
            continue

        # CAS 3 — mot_ar_norm dans un autre conteneur → ambigu
        if mot and mot in idx_mot:
            autres = [c for c in idx_mot[mot] if parent_id(c) != parent_id(eid)]
            if autres:
                a_confirmer.append({
                    'id_nouveau':  eid,
                    'mot_ar_norm': mot,
                    'candidats':   json.dumps(autres, ensure_ascii=False),
                    'action':      'à confirmer',
                })
                stats['ambigu'] += 1
                continue

        # CAS 4 — vraiment nouveau → Pipeline A s'en chargera
        stats['nouveau'] += 1

    # CAS 5 — orphelins : dans corrections.csv mais disparus du HTML
    for cid, row in corrections.items():
        if cid not in html_ids and not row.get('orphelin'):
            row['orphelin'] = 'true'
            stats['orphelin'] += 1

    save_corrections(corrections)

    if a_confirmer:
        with open(A_CONFIRMER, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(
                f, fieldnames=['id_nouveau', 'mot_ar_norm', 'candidats', 'action'],
                quoting=csv.QUOTE_ALL)
            writer.writeheader()
            writer.writerows(a_confirmer)
        print(f'  → {A_CONFIRMER.name} : {len(a_confirmer)} cas à confirmer')

    print()
    print('  ── Résultat ──────────────────────────────────────────────')
    print(f'  Exact (id inchangé)      : {stats["exact"]}')
    print(f'  x décalé (auto)          : {stats["x_decale"]}')
    print(f'  Ambigu (à confirmer)     : {stats["ambigu"]}')
    print(f'  Nouveaux (→ Pipeline A)  : {stats["nouveau"]}')
    print(f'  Orphelins (disparus)     : {stats["orphelin"]}')
    print(f'  corrections.csv final    : {len(corrections)} entrées')
    print('  ──────────────────────────────────────────────────────────')


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser(
        description='Réconcilie corrections.csv avec un nouveau _04.html')
    p.add_argument('--html', type=Path, default=None,
                   help='Chemin du _04.html produit par 00_pipeline.py')
    args = p.parse_args()
    print('═' * 60)
    print('  reconcilier.py')
    print('═' * 60)
    run(args.html)
