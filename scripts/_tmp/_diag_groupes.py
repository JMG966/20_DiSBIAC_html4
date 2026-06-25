"""
_diag_groupes.py — Classifie les résiduels en groupes diagnostics
Lit  : travail/non_traites_residuel.csv
Écrit: travail/diag_E_iyyat.csv  (suffixe -iyyaẗ, sans voy. longue)
       travail/diag_F_a_initial.csv  (ā en position initiale, ar==tr)
       travail/diag_G_a_yy.csv  (ā dans ar + suffixe yy dans tr)
       travail/diag_H_a_mismatch.csv  (ā dans ar et tr, ar != tr)
       travail/diag_I_i_mismatch.csv  (ī dans tr, non capturé CAS B)
       travail/diag_J_u_mismatch.csv  (ū dans tr, non capturé CAS C)
       travail/diag_K_long.csv  (≥ 5 consonnes après suppression voy.)
       travail/diag_Z_reste.csv  (tout le reste)
"""
import csv, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TR_LONG = re.compile(r'[\u0101\u012b\u016b]')  # ā ī ū

FIELDS = ['premier_strong', 'p_text', 'ar_skel', 'tr_skel']

groupes = {
    'E_iyyat':      [],
    'F_a_initial':  [],
    'G_a_yy':       [],
    'H_a_mismatch': [],
    'I_i_mismatch': [],
    'J_u_mismatch': [],
    'K_long':       [],
    'Z_reste':      [],
}

with open(ROOT / 'travail' / 'non_traites_residuel.csv', encoding='utf-8') as f:
    for row in csv.DictReader(f):
        ar = row['ar_skel']
        tr = row['tr_skel']
        cons_ar = TR_LONG.sub('', ar)

        # E : pas de voy. longue dans ar, tr finit en yy (suffixe -iyyaẗ)
        if not TR_LONG.search(ar) and tr.endswith('yy'):
            groupes['E_iyyat'].append(row)

        # F : ar commence par ā, ar == tr (ex. āl, āh, āz, ār...)
        elif ar.startswith('\u0101') and ar == tr:
            groupes['F_a_initial'].append(row)

        # G : ā dans ar ET tr finit en yy
        elif '\u0101' in ar and tr.endswith('yy'):
            groupes['G_a_yy'].append(row)

        # H : ā dans ar et tr, ar != tr
        elif '\u0101' in ar and '\u0101' in tr and ar != tr:
            groupes['H_a_mismatch'].append(row)

        # I : ī dans tr, non capturé par CAS B
        elif '\u012b' in tr:
            groupes['I_i_mismatch'].append(row)

        # J : ū dans tr, non capturé par CAS C
        elif '\u016b' in tr:
            groupes['J_u_mismatch'].append(row)

        # K : ≥ 5 consonnes
        elif len(cons_ar) >= 5:
            groupes['K_long'].append(row)

        else:
            groupes['Z_reste'].append(row)

total = 0
for nom, lignes in groupes.items():
    if not lignes:
        continue
    out = ROOT / 'travail' / f'diag_{nom}.csv'
    with open(out, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction='ignore')
        w.writeheader()
        for r in lignes:
            w.writerow(r)
    print(f"  {nom:<20} : {len(lignes):>4}  -> {out.name}")
    total += len(lignes)
print(f"  {'TOTAL':<20} : {total:>4}")

if __name__ == '__main__':
    pass
