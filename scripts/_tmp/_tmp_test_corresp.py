import yaml, re, csv
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent

# --- Chargement YAML ---
data = yaml.safe_load(open(_ROOT / 'les_refs/schemas_v2_adapted.yaml', encoding='utf-8'))

def extract_patterns(obj, out=None):
    if out is None: out = []
    if isinstance(obj, dict):
        if 'pattern' in obj:
            out.append(obj['pattern'])
        for v in obj.values():
            extract_patterns(v, out)
    elif isinstance(obj, list):
        for item in obj:
            extract_patterns(item, out)
    return out

raw_patterns = extract_patterns(data)
# dédoublonner
seen = set(); patterns = []
for p in raw_patterns:
    if p not in seen:
        seen.add(p); patterns.append(p)

# --- Normalisation ---
SHADDA = '\u0651'
VOWELS = set('\u064E\u064F\u0650\u0652\u064B\u064C\u064D')
RADICAL = set('فعل')

def normalise(s):
    s = re.sub('يّة$', '', s)
    s = re.sub('يّ$',  '', s)
    s = re.sub('ة$',   '', s)
    s = ''.join(c for c in s if c not in VOWELS)
    s = s.replace('\u0622', '\u0621\u0627')   # آ → ءا
    result = []
    for c in s:
        if c == SHADDA:
            if result: result.append(result[-1])
        else:
            result.append(c)
    s = ''.join(result)
    s = re.sub('[\u0623\u0625\u0626\u0624]', '\u0621', s)  # أإئؤ → ء
    return s

# --- Normaliser tous les patterns une seule fois ---
norm_patterns = [(p, normalise(p)) for p in patterns]

# --- Correspondance ---
def match(word_norm, pat_norm):
    """
    Retourne la liste des radicales si correspondance réussie, None sinon.
    word_norm et pat_norm sont déjà normalisés.
    Les positions 'ف','ع','ل' dans pat_norm → radicales extraites du mot.
    Les autres positions → doivent être identiques.
    """
    if len(word_norm) != len(pat_norm):
        return None
    radicals = []
    for wc, pc in zip(word_norm, pat_norm):
        if pc in RADICAL:
            radicals.append(wc)
        else:
            if wc != pc:
                return None
    return radicals

# --- Test sur quelques mots du residuel ---
rows = list(csv.DictReader(open(_ROOT / 'travail/residuel.csv', encoding='utf-8')))

print('=== Distribution des longueurs de patterns normalisés ===')
from collections import Counter
len_counter = Counter(len(n) for _, n in norm_patterns)
for l, c in sorted(len_counter.items()):
    print(f'  longueur {l}: {c} patterns')

print()
print('=== Patterns de longueur 3 (trilitère pur) ===')
for raw, n in norm_patterns:
    if len(n) == 3:
        print(f'  {raw} → {n}')

print()
print('=== Test normalisation mot arabe ===')
mots = ['أب', 'كَتَبَ', 'استكتب', 'مَكْتَب', 'مُسْتَخْرَج', 'أخنّى']
for m in mots:
    print(f'  {m:15} → {normalise(m)}')

print()
print('=== Test sur mots de longueur 3-6 sans ء initial ===')
tested = 0
for row in rows:
    ar = row['ar_word']
    ar_n = normalise(ar)
    if ar_n.startswith('ء') or len(ar_n) < 3 or len(ar_n) > 6:
        continue
    results = []
    for pat_raw, pat_n in norm_patterns:
        rads = match(ar_n, pat_n)
        if rads is not None:
            results.append((pat_raw, rads))
    racines = [''.join(r) for _, r in results]
    racines_uniques = list(dict.fromkeys(racines))
    if results:
        print(f'  {ar:15} norm={ar_n:10} → racines={racines_uniques[:4]}  (via {[p for p,_ in results[:2]]})')
        tested += 1
        if tested >= 20:
            break
