#!/usr/bin/env python3
"""
diag_ambig.py — Diagnostic de l'ambiguïté tri/quad dans yaml_patterns.csv
et all_entries.csv.

Produit :
  - résumé console des gabarits ambigus
  - travail/diag_ambig_entries.csv : entrées affectées avec détail
"""
import csv, re, sys
from pathlib import Path
from collections import defaultdict, Counter

ROOT      = Path(__file__).resolve().parent.parent.parent
YAML_CSV  = ROOT / 'travail' / 'yaml_patterns.csv'
ALL_CSV   = ROOT / 'travail' / 'all_entries.csv'
OUT_CSV   = ROOT / 'travail' / 'diag_ambig_entries.csv'
SCRIPTS   = ROOT / 'scripts'
sys.path.insert(0, str(SCRIPTS))

from _01_norm import normalise_ar

# ── Radicaux du système ───────────────────────────────────────────────────────
RADICAL_TRI   = frozenset('فعل')
RADICAL_QUAD  = frozenset('فعلط')
RADICAL_QUINT = frozenset('فعلطك')

def strip_harakat(s):
    return re.sub(r'[\u064B-\u065F\u0670]', '', s)

# ── Chargement des patterns ───────────────────────────────────────────────────
all_patterns = []
seen = set()
with open(YAML_CSV, newline='', encoding='utf-8') as f:
    for row in csv.DictReader(f):
        struct = normalise_ar(row['pattern'])
        if struct not in seen:
            seen.add(struct)
            all_patterns.append((row['pattern'], row['pattern_norm']))

# ── Classification des gabarits ───────────────────────────────────────────────
# Un gabarit trilitère est "ambigu" si :
#   - il contient ي ou و en position fixe (pas dans RADICAL_TRI)
#   - ET la longueur normalisée est 4 (= même longueur que فعلط de base)
#   → un mot de 4 lettres avec ي/و en position fixe du gabarit
#     pourrait être interprété comme quadrilitère avec R3=ي/R3=و

def classify(pat, norm):
    if 'ك' in norm: return 'quint'
    if 'ط' in norm: return 'quad'
    if 'ف' not in norm: return 'autre'
    struct = normalise_ar(pat)
    # lettres dans le gabarit normalisé qui sont ni radicales ni "neutres"
    fixes_yi_waw = [c for c in struct if c in 'يو' and c not in RADICAL_TRI]
    if fixes_yi_waw:
        return f'tri_AMBIGU({"+".join(sorted(set(fixes_yi_waw)))})'
    return 'tri_pur'

classes = {}
for pat, norm in all_patterns:
    cl = classify(pat, norm)
    classes[(pat, norm)] = cl

print("=== CLASSIFICATION DES GABARITS (uniques normalisés) ===")
counts = Counter(classes.values())
for cl, n in sorted(counts.items()):
    print(f"  {cl:<30} : {n:>4}")

print()
print("=== GABARITS TRI AMBIGUS (ي/و en position fixe) ===")
for (pat, norm), cl in sorted(classes.items(), key=lambda x: x[1]):
    if 'AMBIGU' in cl:
        struct = normalise_ar(pat)
        print(f"  {pat:<28} norm={norm:<20} struct={struct}")

# ── Analyse de all_entries.csv ────────────────────────────────────────────────
if not ALL_CSV.exists():
    print(f"\n⚠  {ALL_CSV.name} introuvable — relancez 04_01_extract_entries.py")
    sys.exit(0)

with open(ALL_CSV, newline='', encoding='utf-8') as f:
    entries = list(csv.DictReader(f))

print(f"\n=== ENTRÉES DANS all_entries.csv : {len(entries)} ===")

# Pour chaque entrée, identifier si le pattern_yaml_norm correspond à un gabarit ambigu
# et si le mot pourrait aussi matcher un gabarit quad

def pattern_class(norm):
    for (pat, n), cl in classes.items():
        if n == norm:
            return cl
    return 'inconnu'

ambigu_entries = []
len_counter    = Counter()
ambigu_by_norm = defaultdict(list)

for e in entries:
    pnorm = e.get('pattern_yaml_norm', '')
    if not pnorm:
        continue
    cl = pattern_class(pnorm)
    if 'AMBIGU' in cl:
        ambigu_entries.append(e)
        ambigu_by_norm[pnorm].append(e)

print(f"\n  Entrées ayant un gabarit TRI ambigu : {len(ambigu_entries)}")
print(f"  (= entrées où ي/و est fixe dans le gabarit, mais pourrait être R3 quad)")
print()

print("  Répartition par pattern_yaml_norm :")
for norm, elist in sorted(ambigu_by_norm.items(), key=lambda x: -len(x[1])):
    # Trouver le(s) gabarit(s) correspondant
    pats = [pat for (pat, n) in all_patterns if n == norm]
    print(f"    {norm:<20} : {len(elist):>4} entrées   (ex: {pats[0] if pats else '?'})")

# ── Exemples concrets ─────────────────────────────────────────────────────────
print()
print("=== 10 EXEMPLES D'ENTRÉES AMBIGUËS ===")
for e in ambigu_entries[:10]:
    print(f"  {e['id']:<20} mot_ar={e['mot_ar']:<12} "
          f"norm={e['mot_ar_norm']:<10} "
          f"pattern={e['pattern_yaml_norm']:<18} "
          f"racine_algo={e['racine']:<8} "
          f"translit={e['translit']}")

# ── Export CSV ────────────────────────────────────────────────────────────────
FIELDS = ['id', 'mot_ar', 'mot_ar_norm', 'pattern_yaml_norm',
          'racine', 'translit', 'translit_norm', 'lexical_entry']
with open(OUT_CSV, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=FIELDS)
    w.writeheader()
    for e in ambigu_entries:
        w.writerow({k: e.get(k,'') for k in FIELDS})

print(f"\n→ {OUT_CSV.name} : {len(ambigu_entries)} entrées exportées")
