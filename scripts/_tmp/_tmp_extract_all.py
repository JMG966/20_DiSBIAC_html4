"""
_tmp_extract_all.py — Extraction complète de toutes les entrées lexicales DiSBIAC
avec correspondance YAML (trilitères + quadrilitères).

Entrée  : docs/20260325_DiSBIAC_04.html
Exclusions : travail/04_01_racine_explicite.csv
             travail/04_02_emprunts.csv

Sortie  : travail/all_entries.csv

Colonnes :
  id               — id du div.lexical_entry (ex. f1-q1-s1-x1)
  mot_ar           — premier mot arabe extrait du <strong> du header
  mot_ar_norm      — normalise_ar(mot_ar, translit, tanween)
  pattern_yaml_norm — 1er pattern YAML normalisé correspondant (vide si aucun)
  racine           — racine extraite depuis mot_ar_norm via le gabarit du pattern YAML
  translit         — translittération extraite du <strong>
  translit_norm    — normalise_tr(translit)
  lexical_entry    — texte complet de l'entrée (fn-tip supprimés)
"""
import csv
import re
import sys
from pathlib import Path
from bs4 import BeautifulSoup
from bs4.element import NavigableString

ROOT    = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'
sys.path.insert(0, str(SCRIPTS))

from _01_norm import normalise_ar, normalise_tr, ar_to_tr

HTML_IN  = ROOT / 'docs'   / '20260325_DiSBIAC_04.html'
CSV_01   = ROOT / 'travail' / '04_01_racine_explicite.csv'
CSV_02   = ROOT / 'travail' / '04_02_emprunts.csv'
CSV_OUT  = ROOT / 'travail' / 'all_entries.csv'
YAML_PATH     = ROOT / 'les_refs' / 'schemas_v2_adapted.yaml'
YAML_PATS_CSV = ROOT / 'travail'  / 'yaml_patterns.csv'

SQRT_CHAR = '√'
AR_RE     = re.compile(r'[\u0600-\u06FF][\u0600-\u06FF\u064B-\u065F]*')
LATIN_RE  = re.compile(
    r'[A-Za-z\u00C0-\u024F\u1E00-\u1EFF\u02BE\u02BF\u02BC]'
    r'[A-Za-z\u00C0-\u024F\u1E00-\u1EFF\u02BE\u02BF\u02BC0-9]*'
)

# ── Chargement des IDs à exclure ──────────────────────────────────────────────

def load_ids(path: Path) -> set:
    with open(path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        return {row['entry_id'] for row in reader}

excluded_ids = load_ids(CSV_01) | load_ids(CSV_02)
print(f'IDs exclus : {len(excluded_ids)}  (04_01 + 04_02)')

# ── Chargement des patterns YAML (trilitères + quadrilitères) ────────────────

import yaml
from _01a_trilit import load_yaml

RADICAL_TRI   = frozenset('فعل')
RADICAL_QUAD  = frozenset('فعلط')
RADICAL_QUINT = frozenset('فعلطك')

RADICAL_ORDER_TRI   = ['ف', 'ع', 'ل']
RADICAL_ORDER_QUAD  = ['ف', 'ع', 'ل', 'ط']
RADICAL_ORDER_QUINT = ['ف', 'ع', 'ل', 'ط', 'ك']

# Charger TOUS les patterns depuis yaml_patterns.csv
# Déduplication sur normalise_ar(pattern) : la vraie clé structurelle
# (deux patterns peuvent avoir le même pattern_norm mais des gabarits différents,
#  ex. فَعْلَطَ→فعلط et فُعْلُوطَ→فعلوط, tous deux avec pattern_norm=فعلط)
all_patterns = []
seen_struct = set()
with open(YAML_PATS_CSV, newline='', encoding='utf-8') as f:
    for row in csv.DictReader(f):
        struct = normalise_ar(row['pattern'])
        if struct not in seen_struct:
            seen_struct.add(struct)
            all_patterns.append((row['pattern'], row['pattern_norm']))

# Séparer pour affichage — tous sont testés dans find_pattern()
tri_patterns   = [(p, pn) for p, pn in all_patterns if RADICAL_TRI.issubset(set(pn))  and 'ط' not in pn and 'ك' not in pn]
quad_patterns  = [(p, pn) for p, pn in all_patterns if RADICAL_QUAD.issubset(set(pn)) and 'ك' not in pn]
quint_patterns = [(p, pn) for p, pn in all_patterns if RADICAL_QUINT.issubset(set(pn))]
other_patterns = [(p, pn) for p, pn in all_patterns
                  if not RADICAL_TRI.issubset(set(pn)) and not RADICAL_QUAD.issubset(set(pn)) and not RADICAL_QUINT.issubset(set(pn))]

print(f'Patterns chargés depuis yaml_patterns.csv : {len(all_patterns)} total')
print(f'  dont {len(tri_patterns)} trilitères, {len(quad_patterns)} quadrilitères, {len(quint_patterns)} quinquilitères, {len(other_patterns)} autres')


# ── Correspondance lettre-à-lettre ────────────────────────────────────────────

def corresp(word_n: str, pattern: str, pattern_norm: str) -> bool:
    """
    Retourne True si word_n correspond au gabarit structurel du pattern.
    - pattern_struct = normalise_ar(pattern) : même normalisation que mot_ar_norm
    - radicals : ensemble des placeholders (ف ع ل [ط [ك]])
    - Contrainte de consistance : un même placeholder doit toujours mapper
      à la même consonne du mot (ex. ع→ح partout dans le pattern).
    - Les caractères fixes du gabarit doivent correspondre exactement.
    """
    pattern_struct = normalise_ar(pattern)
    if len(word_n) != len(pattern_struct):
        return False
    if 'ك' in pattern_norm:
        radicals = RADICAL_QUINT
    elif 'ط' in pattern_norm:
        radicals = RADICAL_QUAD
    else:
        radicals = RADICAL_TRI
    mapping = {}   # placeholder → consonne du mot
    for wc, pc in zip(word_n, pattern_struct):
        if pc in radicals:
            if pc in mapping:
                if mapping[pc] != wc:
                    return False   # même placeholder, consonne différente
            else:
                mapping[pc] = wc
        else:
            if wc != pc:
                return False
    return True


def extract_root(word_n: str, pattern: str, pattern_norm: str) -> str:
    """Extrait la racine depuis word_n en suivant le gabarit structurel du pattern."""
    pattern_struct = normalise_ar(pattern)
    if 'ك' in pattern_norm:
        radicals = RADICAL_QUINT
        order    = RADICAL_ORDER_QUINT
    elif 'ط' in pattern_norm:
        radicals = RADICAL_QUAD
        order    = RADICAL_ORDER_QUAD
    else:
        radicals = RADICAL_TRI
        order    = RADICAL_ORDER_TRI
    mapping = {}
    for wc, pc in zip(word_n, pattern_struct):
        if pc in radicals and pc not in mapping:
            mapping[pc] = wc
    root_ar = ''.join(mapping.get(ph, '') for ph in order)
    return ar_to_tr(root_ar)


def find_pattern(word_n: str) -> tuple:
    """Retourne (pattern_norm, racine) du premier pattern correspondant, ou ('', '')."""
    for pattern, pattern_norm in all_patterns:
        if corresp(word_n, pattern, pattern_norm):
            root = extract_root(word_n, pattern, pattern_norm)
            return pattern_norm, root
    return '', ''


# ── Extraction du texte propre ────────────────────────────────────────────────

def strip_tooltips(div) -> str:
    """Texte du div sans les fn-tip."""
    from copy import copy as _copy
    d = BeautifulSoup(str(div), 'html.parser')
    for tip in d.find_all(class_='fn-tip'):
        tip.decompose()
    return re.sub(r'\s+', ' ', d.get_text(' ', strip=True)).strip()


def parse_strong(strong, entry_id: str):
    """
    Extrait depuis le premier <strong> du header :
      mot_ar, sqrt, translit, tanween
    """
    if not strong:
        return '', '', '', ''

    # Détecter tanween via <sup>an</sup> ou <sup>in</sup>
    tanween = ''
    sup = strong.find('sup')
    if sup and sup.get_text(strip=True) in ('an', 'in', 'un'):
        # Texte avant le <sup>
        text_before = ''
        for node in strong.children:
            if node == sup:
                break
            if isinstance(node, NavigableString):
                text_before += str(node)
        text_before = re.sub(r'\s+', ' ', text_before).strip()
        # Tanween valide seulement si le dernier mot avant <sup> est arabe
        ar_m = re.search(r'([\u0600-\u06FF][\u0600-\u06FF\u064B-\u065F]*)\s+'
                         r'([A-Za-z\u00C0-\u024F\u1E00-\u1EFF\u02BE\u02BF][^\s]*)\s*$',
                         text_before)
        if ar_m:
            tanween = sup.get_text(strip=True)

    # Texte brut du <strong> (sans fn-tip, sans sup)
    d = BeautifulSoup(str(strong), 'html.parser')
    for tip in d.find_all(class_='fn-tip'):
        tip.decompose()
    for s in d.find_all('sup'):
        s.decompose()
    raw = re.sub(r'\s+', ' ', d.get_text(' ', strip=True)).strip()

    # Chercher le premier mot arabe
    ar_m = AR_RE.search(raw)
    if not ar_m:
        return '', '', '', ''
    mot_ar = ar_m.group(0)
    pos_after_ar = ar_m.end()

    # Texte après le premier mot arabe
    rest = raw[pos_after_ar:]

    # Détecter √ : peut être précédé de n'importe quel séparateur
    # (espace, virgule, point-virgule, tiret demi-cadratin, espace insécable…)
    # On cherche √ dans les ~6 premiers caractères après le mot arabe
    SQRT_RE = re.compile(r'^[^A-Za-z\u0600-\u06FF√]{0,6}(√)')
    sqrt = ''
    sqrt_m = SQRT_RE.match(rest)
    if sqrt_m:
        sqrt = SQRT_CHAR
        rest = rest[sqrt_m.end():]
    else:
        rest = rest.lstrip()

    # Translittération : premier mot latin après le mot arabe (et éventuellement √)
    lat_m = LATIN_RE.match(rest.lstrip())
    translit = lat_m.group(0) if lat_m else ''

    return mot_ar, sqrt, translit, tanween


# ── Parsing HTML ──────────────────────────────────────────────────────────────

print(f'Lecture du HTML : {HTML_IN.name} …')
soup = BeautifulSoup(HTML_IN.read_text(encoding='utf-8'), 'html.parser')
paragraphs = soup.find_all('p', class_='lexical_entry_header')
print(f'  {len(paragraphs)} entrées trouvées dans le HTML')

rows_out = []
n_excluded = 0
n_no_ar    = 0

for p in paragraphs:
    div = p.find_parent('div', class_='lexical_entry')
    if not div:
        continue
    entry_id = str(div.get('id', ''))

    # Exclusion 04_01 et 04_02
    if entry_id in excluded_ids:
        n_excluded += 1
        continue

    strong   = p.find('strong')
    mot_ar, sqrt, translit, tanween = parse_strong(strong, entry_id)

    if not mot_ar:
        n_no_ar += 1

    mot_ar_norm    = normalise_ar(mot_ar, translit, tanween) if mot_ar else ''
    translit_norm  = normalise_tr(translit) if translit else ''
    pattern_norm, racine = find_pattern(mot_ar_norm) if mot_ar_norm else ('', '')
    lexical_entry  = strip_tooltips(div)

    rows_out.append({
        'id'               : entry_id,
        'mot_ar'           : mot_ar,
        'mot_ar_norm'      : mot_ar_norm,
        'pattern_yaml_norm': pattern_norm,
        'racine'           : racine,
        'translit'         : translit,
        'translit_norm'    : translit_norm,
        'lexical_entry'    : lexical_entry,
    })

print(f'  {n_excluded} exclus (04_01 + 04_02)')
print(f'  {n_no_ar} sans mot arabe')
print(f'  {len(rows_out)} entrées retenues')

# ── Écriture CSV ──────────────────────────────────────────────────────────────

FIELDNAMES = ['id', 'mot_ar', 'mot_ar_norm', 'pattern_yaml_norm',
              'racine', 'translit', 'translit_norm', 'lexical_entry']

with open(CSV_OUT, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=FIELDNAMES)
    w.writeheader()
    w.writerows(rows_out)

n_with_pattern = sum(1 for r in rows_out if r['pattern_yaml_norm'])
n_with_racine  = sum(1 for r in rows_out if r['racine'])
print(f'  → {CSV_OUT.name} écrit ({len(rows_out)} lignes)')
print(f'    dont {n_with_pattern} avec pattern YAML, {n_with_racine} avec racine')

# ── Export sans_pattern.csv ───────────────────────────────────────────────────
SANS_CSV = ROOT / 'travail' / 'sans_pattern.csv'
sans_rows = [r for r in rows_out if not r['pattern_yaml_norm']]
with open(SANS_CSV, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['id','mot_ar','mot_ar_norm','sqrt',
                                      'translit','translit_norm','lexical_entry'],
                       extrasaction='ignore')
    w.writeheader()
    w.writerows(sans_rows)

from collections import Counter
lens = Counter(len(r['mot_ar_norm']) for r in sans_rows)
print(f'  → {SANS_CSV.name} écrit ({len(sans_rows)} lignes sans pattern)')
for l, n in sorted(lens.items()):
    print(f'      len={l:2d}  ×{n}')
