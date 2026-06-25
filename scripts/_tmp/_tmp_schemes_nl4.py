import unicodedata, csv, sys, re
from collections import Counter
sys.path.insert(0, 'scripts')
from _tmp_diag_entries import get_skeleton

SHADDA = '\u0651'
MANUAL = {'ممحلة', 'ممسك', 'ممنأة'}
no_long4_csv = 'travail/diag_diff_no_long_sk4.csv'

schemes = Counter()
rows_by_scheme = {}
with open(no_long4_csv, newline='', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    for row in reader:
        ar = row.get('ar_word', '')
        if ar in MANUAL:
            continue
        sk = get_skeleton(ar)
        if len(sk) != 4:
            continue
        c1, c2, c3, c4 = sk
        if c1 == c2 or c2 == c3 or c3 == c4:
            continue
        ar_nfc = unicodedata.normalize('NFC', ar)
        if SHADDA in ar_nfc:
            continue
        tr = row.get('tr_word', '')
        sch = re.sub(r'[aeiou\u0101\u012b\u016b\u1e97]', 'v', tr)
        sch = re.sub(r'[^v]', 'C', sch)
        schemes[sch] += 1
        rows_by_scheme.setdefault(sch, [])
        if len(rows_by_scheme[sch]) < 4:
            rows_by_scheme[sch].append((ar, tr, row.get('lexical_entry', '')[:55]))

import csv as csv_mod
from pathlib import Path

# Séparer ABAB (C1=C3 ET C2=C4) des vrais ABCD dans no_long_sk4
no_long4_csv = 'travail/diag_diff_no_long_sk4.csv'
out_abab = 'travail/diag_diff_no_long_sk4_ABAB.csv'
out_abcd = 'travail/diag_diff_no_long_sk4_ABCD.csv'

abab_rows, abcd_rows = [], []
with open(no_long4_csv, newline='', encoding='utf-8') as f:
    reader = csv_mod.DictReader(f)
    fieldnames = reader.fieldnames
    for row in reader:
        ar = row.get('ar_word', '')
        if ar in MANUAL:
            continue
        sk = get_skeleton(ar)
        if len(sk) != 4:
            continue
        c1, c2, c3, c4 = sk
        if c1 == c2 or c2 == c3 or c3 == c4:
            continue
        ar_nfc = unicodedata.normalize('NFC', ar)
        if SHADDA in ar_nfc:
            continue
        if c1 == c3 and c2 == c4:
            abab_rows.append(row)
        else:
            abcd_rows.append(row)

for path, rows in [(out_abab, abab_rows), (out_abcd, abcd_rows)]:
    with open(path, 'w', newline='', encoding='utf-8') as f:
        writer = csv_mod.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

print(f'ABAB (رباعي مضاعف C1=C3,C2=C4) → {out_abab}  ({len(abab_rows)} entrées)')
print(f'ABCD (vrai quadrilitère)          → {out_abcd}  ({len(abcd_rows)} entrées)')
print()
print('Top 25 schèmes vocaliques (C=consonne, v=voyelle) :')
for sch, n in schemes.most_common(25):
    print(f'  {n:5d}  {sch}')
    for ar, tr, dfn in rows_by_scheme[sch]:
        print(f'           {ar}  {tr}  | {dfn}')
