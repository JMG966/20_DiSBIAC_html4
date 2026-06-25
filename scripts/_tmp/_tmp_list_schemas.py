#!/usr/bin/env python3
"""
Liste les schèmes YAML réellement utilisables par 04_05_corresp.py.

3 niveaux :
  1. load_patterns : {ف,ع,ل} ⊆ set(pn)
  2. Utilisables    : ف×1, ع×1, ل×1 → exactement 3 radicales pour is_valid_radical_set
  3. Réellement matchés : présents dans 05_corresp.csv
"""
import re, csv
from pathlib import Path
from collections import Counter

YAML_FILE = Path('/Volumes/SSD_JMG/00.General/20_DiSBIAC_html4/les_refs/schemas_v2_adapted.yaml')
SHADDA = '\u0651'
VOWELS = set('\u064E\u064F\u0650\u0652\u064B\u064C\u064D')
RADICAL_LETTERS = set('فعل')

def expand_shadda(s):
    result = []
    for c in s:
        if c == SHADDA and result:
            result.append(result[-1])
        else:
            result.append(c)
    return ''.join(result)

def normalise(s):
    s = re.sub('يّة$', '', s)
    s = re.sub('يّ$',  '', s)
    s = re.sub('ة$',   '', s)
    s = s.replace('\u0622', '\u0621\u0627')
    s = expand_shadda(s)
    s = re.sub('[\u0623\u0625\u0626\u0624]', '\u0621', s)
    s = ''.join(c for c in s if c not in VOWELS)
    return s

YAML_FILE = Path('/Volumes/SSD_JMG/00.General/20_DiSBIAC_html4/les_refs/schemas_v2_adapted.yaml')
CORRESP   = Path('/Volumes/SSD_JMG/00.General/20_DiSBIAC_html4/travail/05_schemas.csv')
SHADDA  = '\u0651'
VOWELS  = set('\u064E\u064F\u0650\u0652\u064B\u064C\u064D')
RADICAL_LETTERS = set('فعل')

def expand_shadda(s):
    r = []
    for c in s:
        if c == SHADDA and r:
            r.append(r[-1])
        else:
            r.append(c)
    return ''.join(r)

def normalise(s):
    s = re.sub('يّة$', '', s)
    s = re.sub('يّ$',  '', s)
    s = re.sub('اة$|ة$', '', s)
    s = s.replace('\u0622', '\u0621\u0627')
    s = expand_shadda(s)
    s = re.sub('[\u0623\u0625\u0626\u0624]', '\u0621', s)
    return ''.join(c for c in s if c not in VOWELS)

# ── Extraction des patterns bruts ──────────────────────────────────────────────
text = YAML_FILE.read_text(encoding='utf-8')
raw_patterns = re.findall(r'"pattern":\s*"([^"]+)"', text)

# Dédoublonner (garder le premier raw rencontré pour chaque forme normalisée)
seen_norm = {}
for raw in raw_patterns:
    n = normalise(raw)
    if n not in seen_norm:
        seen_norm[n] = raw

# ── Filtre 1 : load_patterns ({ف,ع,ل} ⊆ set(pn)) ─────────────────────────────
loaded = {n: r for n, r in seen_norm.items() if RADICAL_LETTERS.issubset(set(n))}

# ── Filtre 2 : utilisables (ف×1, ع×1, ل×1 → exactement 3 radicales) ──────────
def rad_count(pn): return sum(1 for c in pn if c in RADICAL_LETTERS)
usable = {n: r for n, r in loaded.items() if rad_count(n) == 3}

# ── Filtre 3 : réellement matchés dans 05_corresp.csv ────────────────────────
if CORRESP.exists():
    rows = list(csv.DictReader(CORRESP.open(encoding='utf-8')))
    ctr_scheme = Counter(normalise(r['scheme']) for r in rows if 'scheme' in r)
    schemes_matched = set(ctr_scheme.keys())
else:
    rows = []
    ctr_scheme = Counter()
    schemes_matched = set()

# ── Affichage ──────────────────────────────────────────────────────────────────
print(f"Total patterns bruts dans le YAML      : {len(raw_patterns)}")
print(f"Formes normalisées uniques             : {len(seen_norm)}")
print(f"Niveau 1 — chargés par load_patterns   : {len(loaded)}")
print(f"Niveau 2 — utilisables (ف×1 ع×1 ل×1) : {len(usable)}")
if rows:
    print(f"Niveau 3 — réellement matchés          : {len(schemes_matched)}")
print()

GROUP_LABELS = {
    3: 'len=3  (0 constructive)',
    4: 'len=4  (1 constructive)',
    5: 'len=5  (2 constructives)',
    6: 'len=6  (3 constructives)',
    7: 'len=7  (4 constructives)',
    8: 'len=8  (5 constructives)',
}

print("=== SCHÈMES UTILISABLES par 04_05 ===")
print("  (ceux qui peuvent produire 3 radicales valides)")
print()

cur_len = None
ctr_len = Counter()
for n, r in sorted(usable.items(), key=lambda x: (len(x[0]), x[0])):
    ln = len(n)
    ctr_len[ln] += 1
    constr_chars = [c for c in n if c not in RADICAL_LETTERS]
    constr_str = ''.join(dict.fromkeys(constr_chars)) if constr_chars else '—'
    n_occ = ctr_scheme.get(n, 0)
    flag = f'  ← {n_occ} entrées' if n_occ else ''
    if ln != cur_len:
        cur_len = ln
        print(GROUP_LABELS.get(ln, f'len={ln}'))
        print(f"  {'Pattern brut':<24}  {'Normalisé':<20}  Constr  Match{flag}")
        print(f"  {'-'*24}  {'-'*20}  {'-'*6}  -----")
    print(f"  {r:<24}  {n:<20}  [{constr_str:<4}]  {n_occ if n_occ else '':>5}{flag}")

print()
print("=== DÉCOMPTE PAR LONGUEUR ===")
for k in sorted(ctr_len):
    print(f"  len={k} : {ctr_len[k]:>3} schèmes")
print(f"  TOTAL  : {len(usable)}")

# Schèmes dans load_patterns mais PAS utilisables (car ≠ 3 radicales)
not_usable = {n: r for n, r in loaded.items() if n not in usable}
if not_usable:
    print()
    print(f"=== CHARGÉS MAIS NON UTILISABLES ({len(not_usable)} — contiennent ف ou ع ou ل en double) ===")
    for n, r in sorted(not_usable.items(), key=lambda x: (len(x[0]), x[0])):
        rc = rad_count(n)
        print(f"  {r:<24}  →  {n:<20}  {rc} radicales")
