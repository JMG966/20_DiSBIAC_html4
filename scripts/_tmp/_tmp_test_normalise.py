import yaml, re
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
data = yaml.safe_load(open(_ROOT / 'les_refs/schemas_v2_adapted.yaml', encoding='utf-8'))

def extract_patterns(obj, patterns=None):
    if patterns is None:
        patterns = []
    if isinstance(obj, dict):
        if 'pattern' in obj:
            patterns.append(obj['pattern'])
        for v in obj.values():
            extract_patterns(v, patterns)
    elif isinstance(obj, list):
        for item in obj:
            extract_patterns(item, patterns)
    return patterns

patterns = extract_patterns(data)
# dédoublonner tout en préservant l'ordre
seen = set()
unique_patterns = []
for p in patterns:
    if p not in seen:
        seen.add(p)
        unique_patterns.append(p)
print(f'Total patterns: {len(patterns)}, uniques: {len(unique_patterns)}')

SHADDA = '\u0651'
FATHA  = '\u064E'
DAMMA  = '\u064F'
KASRA  = '\u0650'
SUKUN  = '\u0652'

def normalise(s):
    s = re.sub('يّة$', '', s)
    s = re.sub('يّ$', '', s)
    s = re.sub('ة$',  '', s)
    s = re.sub(f'[{FATHA}{DAMMA}{KASRA}{SUKUN}\u064B\u064C\u064D]', '', s)
    s = s.replace('\u0622', '\u0621\u0627')  # آ → ءا
    result = []
    for c in s:
        if c == SHADDA:
            if result:
                result.append(result[-1])
        else:
            result.append(c)
    s = ''.join(result)
    s = re.sub('[\u0623\u0625\u0626\u0624]', '\u0621', s)  # أإئؤ → ء
    return s

# Lettres radicales dans les schèmes
RADICAL_LETTERS = set('فعل')

def pattern_to_slots(norm_pattern):
    """Retourne la liste des slots : (lettre, is_radical)"""
    slots = []
    for c in norm_pattern:
        slots.append((c, c in RADICAL_LETTERS))
    return slots

print()
print('=== 20 premiers patterns normalisés ===')
for p in unique_patterns[:20]:
    n = normalise(p)
    slots = pattern_to_slots(n)
    radicals = [c for c, r in slots if r]
    construction = [c for c, r in slots if not r]
    print(f'  {p:20} → norm={n:15} radicales={radicals} construction={construction}')

print()
print('=== Patterns avec ا en position radicale (impossible) ===')
for p in unique_patterns:
    n = normalise(p)
    slots = pattern_to_slots(n)
    radicals = [c for c, r in slots if r]
    if 'ا' in radicals:
        print(f'  {p} → norm={n} radicales={radicals}')
