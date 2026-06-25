#!/usr/bin/env python3
import re
from pathlib import Path

YAML = Path('/Volumes/SSD_JMG/00.General/20_DiSBIAC_html4/les_refs/schemas_v2_adapted.yaml')
SHADDA = '\u0651'
VOWELS = set('\u064E\u064F\u0650\u0652\u064B\u064C\u064D')
RL = set('فعل')

def expand_shadda(s):
    r=[]
    for c in s:
        if c==SHADDA and r: r.append(r[-1])
        else: r.append(c)
    return ''.join(r)

def normalise_ar(s):
    s = re.sub('يّة$','',s); s = re.sub('يّ$','',s); s = re.sub('اة$|ة$','',s)
    s = s.replace('\u0622','\u0621\u0627')
    s = expand_shadda(s)
    s = re.sub('[\u0623\u0625\u0626\u0624]','\u0621',s)
    return ''.join(c for c in s if c not in VOWELS)

def normalise_tr(t):
    t = re.sub('aẗ$|ẗ$','',t)
    t = t.replace('\u02beā','\u02be')
    t = re.sub('[aui]','',t)
    return t

text = YAML.read_text(encoding='utf-8')
raw_pats = re.findall(r'"pattern":\s*"([^"]+)"', text)

# 1. فَعَّال dans le YAML ?
target = 'فَعَّال'
in_yaml = target in raw_pats
print(f"1. \u0641\u064e\u0639\u064e\u0651\u0627\u0644 dans le YAML : {in_yaml}")
pn = normalise_ar(target)
rc = sum(1 for c in pn if c in RL)
print(f"   Pattern brut     : {target}")
print(f"   Après expand_shadda : {expand_shadda(target.replace(chr(0x64e),'').replace(chr(0x64f),'').replace(chr(0x650),'').replace(chr(0x652),''))}")
print(f"   Normalisé        : {pn}  (len={len(pn)})")
print(f"   Occurrences ف/ع/ل dans normalisé : {rc}  → utilisable si ==3")
print()

# 2. حزّاز
ar = '\u062d\u0632\u0651\u0627\u0632'
tr = '\u1e25azz\u0101z'
ar_n = normalise_ar(ar)
tr_n = normalise_tr(tr)
print(f"2. Mot : {ar}  /  {tr}")
print(f"   ar normalisé : {ar_n}  (len={len(ar_n)})")
print(f"   tr normalisé : {tr_n}  (len={len(tr_n)}) → 04_04 sélectionne si len==3")
print()

# 3. Essai de match
pn_faal = normalise_ar(target)
print(f"3. Essai de match  [{ar_n}]  vs pattern  [{pn_faal}] :")
if len(ar_n) != len(pn_faal):
    print(f"   REJETÉ : longueurs différentes ({len(ar_n)} vs {len(pn_faal)})")
else:
    constr_idx = [i for i,c in enumerate(pn_faal) if c not in RL]
    ok = all(ar_n[i]==pn_faal[i] for i in constr_idx)
    if ok:
        rad_idx = [i for i in range(len(pn_faal)) if i not in set(constr_idx)]
        radicals = [ar_n[i] for i in rad_idx]
        print(f"   Consonnes constructives aux indices {constr_idx}")
        print(f"   Radicales extraites : {radicals}  (len={len(radicals)})")
        if len(radicals) == 3:
            print(f"   is_valid_radical_set : OK")
        else:
            print(f"   REJETÉ : is_valid_radical_set exige len==3, obtenu {len(radicals)}")
    else:
        print(f"   REJETÉ : lettres constructives ne correspondent pas")
