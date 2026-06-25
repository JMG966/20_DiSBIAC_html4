"""Debug : quels schèmes matchent مريط ?"""
import re
import yaml
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
YAML_FILE = _ROOT / 'les_refs' / 'schemas_v2_adapted.yaml'

RADICAL_LETTERS = set('فعل')
SHADDA = '\u0651'
VOWELS = set('\u064E\u064F\u0650\u0652\u064B\u064C\u064D')

def normalise(s):
    s = re.sub('يّة$', '', s)
    s = re.sub('يّ$', '', s)
    s = re.sub('ة$', '', s)
    s = s.replace('\u0622', '\u0621\u0627')
    result = []
    for c in s:
        if c == SHADDA:
            if result: result.append(result[-1])
        else:
            result.append(c)
    s = ''.join(result)
    s = re.sub('[\u0623\u0625\u0626\u0624]', '\u0621', s)
    s = ''.join(c for c in s if c not in VOWELS)
    return s

def extract_patterns(obj, out=None):
    if out is None: out = []
    if isinstance(obj, dict):
        if 'pattern' in obj: out.append(obj['pattern'])
        for v in obj.values(): extract_patterns(v, out)
    elif isinstance(obj, list):
        for item in obj: extract_patterns(item, out)
    return out

data = yaml.safe_load(YAML_FILE.read_text(encoding='utf-8'))
raw_list = extract_patterns(data)
patterns = []
seen = set()
for p in raw_list:
    pn = normalise(p)
    if not RADICAL_LETTERS.issubset(set(pn)): continue
    if pn not in seen:
        seen.add(pn)
        patterns.append((p, pn))

word = 'مريط'
print(f'Mot: {word!r}  ({[hex(ord(c)) for c in word]})')
print()

for pat_raw, pat_n in patterns:
    if len(word) != len(pat_n): continue
    constr = [i for i,c in enumerate(pat_n) if c not in RADICAL_LETTERS]
    ok = all(word[i] == pat_n[i] for i in constr)
    if not ok: continue
    rads = [word[i] for i in range(len(pat_n)) if i not in set(constr)]
    racine = ''.join(rads)
    r1, r2, r3 = rads
    valid = True
    if r1 == 'ا': valid = False
    if r1 == 'ي': valid = False
    if r2 == 'ا': valid = False
    if r3 in ('ا', 'ى'): valid = False
    print(f'  {pat_raw!r:25s}  nrm={pat_n!r:25s}  rads={rads}  racine={racine}  valid={valid}')
