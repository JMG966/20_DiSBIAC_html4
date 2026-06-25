"""
match_emprunts.py
Compare les entrées rouges du Kazimirski (scan_complet.csv)
avec la liste des emprunts DiSBIAC (04_01b_emprunts.csv).

Clé de jointure : mot_reconstruit (rouge) ↔ mot_ar (emprunt)

Sorties dans travail/ :
  emprunts_matches.csv       — rouges présents dans les emprunts
  emprunts_hors_kaz.csv      — emprunts absents du Kazimirski rouge
  emprunts_diag.txt          — statistiques
"""

import csv
from pathlib import Path

ROOT       = Path('/Volumes/SSD_JMG/00.General/20_DiSBIAC_html4')
SCAN_CSV   = ROOT / 'les_refs/scan_complet.csv'
EMPR_CSV   = ROOT / 'travail/04_01b_emprunts.csv'
OUT_MATCH  = ROOT / 'travail/emprunts_matches.csv'
OUT_HORS   = ROOT / 'travail/emprunts_hors_kaz.csv'
OUT_DIAG   = ROOT / 'travail/emprunts_diag.txt'

# ── 1. Charger les rouges du Kazimirski ──────────────────────────────────────
rouges: dict[str, dict] = {}   # mot_reconstruit → ligne
with open(SCAN_CSV, newline='', encoding='utf-8') as f:
    for row in csv.DictReader(f):
        if row['couleur_type'] == 'rouge' and row['type'] == 'bookmark':
            mr = row['mot_reconstruit'].strip()
            if mr:
                rouges[mr] = row

print(f'Rouges Kazimirski (bookmark, mot_reconstruit non vide) : {len(rouges)}')

# ── 2. Charger les emprunts DiSBIAC ─────────────────────────────────────────
emprunts: list[dict] = []
with open(EMPR_CSV, newline='', encoding='utf-8') as f:
    emprunts = list(csv.DictReader(f))

print(f'Emprunts DiSBIAC : {len(emprunts)}')

# ── 3. Croiser ───────────────────────────────────────────────────────────────
matches     = []   # emprunt trouvé dans les rouges
hors_kaz    = []   # emprunt absent des rouges

for empr in emprunts:
    mot = empr['mot_ar'].strip()
    if mot in rouges:
        rouge = rouges[mot]
        matches.append({
            'entry_id':     empr['entry_id'],
            'mot_ar':       mot,
            'translit':     empr['translit'],
            'page_kaz':     rouge['page'],
            'col_ind':      rouge['col_ind'],
            'chemin':       rouge['chemin'],
            'lexical_entry':empr['lexical_entry'],
        })
    else:
        hors_kaz.append(empr)

# ── 4. Écrire les sorties ────────────────────────────────────────────────────
MATCH_COLS = ['entry_id','mot_ar','translit','page_kaz','col_ind','chemin','lexical_entry']
with open(OUT_MATCH, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=MATCH_COLS)
    w.writeheader()
    w.writerows(matches)

with open(OUT_HORS, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['entry_id','mot_ar','translit','lexical_entry'])
    w.writeheader()
    w.writerows(hors_kaz)

diag = (
    f"=== Comparaison rouges Kazimirski ↔ emprunts DiSBIAC ===\n"
    f"Rouges Kazimirski (bookmark, mot_reconstruit) : {len(rouges)}\n"
    f"Emprunts DiSBIAC                              : {len(emprunts)}\n"
    f"\n"
    f"Matchés (emprunt trouvé dans rouge Kaz)       : {len(matches)}\n"
    f"Emprunts hors Kazimirski rouge                : {len(hors_kaz)}\n"
    f"Taux de couverture                            : {len(matches)/len(emprunts)*100:.1f}%\n"
    f"\n"
    f"Rouges Kaz non trouvés dans emprunts DiSBIAC : {len(rouges)-len(matches)}\n"
)
OUT_DIAG.write_text(diag, encoding='utf-8')
print(diag)
print(f"→ {OUT_MATCH}")
print(f"→ {OUT_HORS}")
