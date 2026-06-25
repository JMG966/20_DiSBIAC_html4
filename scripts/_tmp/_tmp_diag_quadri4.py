"""
Diagnostic v3 : couverture des 18 structures _01b_quadri par les patterns YAML
Approche : analyse structurale des templates YAML (marqueurs radicaux + augments)
sans passer par la simulation avec des consonnes réelles.
"""
import sys, yaml, re
from pathlib import Path
from collections import defaultdict

ROOT    = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'
sys.path.insert(0, str(SCRIPTS))

from _01_norm import normalise_ar

YAML_PATH = ROOT / 'les_refs' / 'schemas_v2_adapted.yaml'
data      = yaml.safe_load(YAML_PATH.read_text(encoding='utf-8'))
schemas   = data.get('schemas', {})

# Marqueurs radicaux quadrilitères : ف=C1, ع=C2, ل=C3, ط=C4
R_IDX = {'ف': 0, 'ع': 1, 'ل': 2, 'ط': 3}
# Augments préfixaux qui appartiennent à _01b_quadri.C1_REJETEES
C1_REJ = {'م', 'ت', 'ي', 'ا'}
# Suffixes grammaticaux (ne participent pas à la structure)
SUFFIXES_RE = re.compile('(ون|ين|ات|ة)$')

def analyse_template(norm: str):
    """
    Analyse structurale d'un pattern YAML normalisé.
    Retourne :
      prefix        : augments initiaux avant le 1er marqueur radical
      radical_seq   : séquence des indices radicaux [0,1,2,3] = [C1,C2,C3,C4]
      internals     : augments internes entre radicaux (en ordre de position)
      suffix        : augments finaux (grammaticaux)
    """
    # Supprimer suffixes grammaticaux sur la forme normalisée
    clean = SUFFIXES_RE.sub('', norm)

    tokens = []   # ('R', idx) ou ('A', char)
    for c in clean:
        if c in R_IDX:
            tokens.append(('R', R_IDX[c]))
        else:
            tokens.append(('A', c))

    r_positions = [i for i, t in enumerate(tokens) if t[0] == 'R']
    if not r_positions:
        return None, [], [], []

    first_r, last_r = r_positions[0], r_positions[-1]

    prefix    = [t[1] for t in tokens[:first_r]   if t[0] == 'A']
    suffix    = [t[1] for t in tokens[last_r+1:]   if t[0] == 'A']
    core      = tokens[first_r:last_r+1]
    rad_seq   = [t[1] for t in core if t[0] == 'R']
    internals = [t[1] for t in core if t[0] == 'A']

    return prefix, rad_seq, internals, suffix


def map_to_structure(prefix, rad_seq, internals, core_tokens):
    """
    Mappe (prefix, rad_seq, internals, core_tokens) → nom de structure _01b_quadri.
    core_tokens : liste de ('R', idx) | ('A', char) entre le 1er et dernier radical.
    Retourne (structure_name, rejeté_par_C1_REJETEES)
    """
    has_rej_prefix = bool(prefix) and prefix[0] in C1_REJ

    if rad_seq == [0, 1, 2, 3]:          # C1 C2 C3 C4 (all distinct)
        if not internals:
            struct = 'C1C2C3C4'
        elif internals == ['ا']:
            # Compter combien de radicaux apparaissent AVANT le ا dans core_tokens
            radicals_before_alef = 0
            for tok in core_tokens:
                if tok == ('A', 'ا'):
                    break
                if tok[0] == 'R':
                    radicals_before_alef += 1
            if radicals_before_alef == 3:
                struct = 'C1C2C3اC4'      # ا après C3 (ex: فعلاط dans افعلاط)
            elif radicals_before_alef == 2:
                struct = 'C1C2اC3C4'      # ا après C2 (ex: فعالط) — hors 18
            elif radicals_before_alef == 1:
                struct = 'C1اC2C3C4'      # ا après C1 — hors 18
            else:
                struct = f'C1C2C3C4+ا-pos:{radicals_before_alef}'
        elif internals == ['ن']:
            struct = 'C1C2نC3C4'          # F3_quad (infixe ن) — hors 18
        elif internals == ['ن', 'ا']:
            struct = 'C1C2نC3اC4'         # F4_quad masdar — hors 18
        elif internals == ['و']:
            struct = 'C1C2C3وC4'
        elif internals == ['ي']:
            struct = 'C1C2C3يC4'
        else:
            struct = f'C1C2C3C4+intern:{internals}'
    elif rad_seq == [0, 1, 2, 3, 3]:     # ط géminée : F4_quad (افعلطط)
        struct = 'C1C2C3C4(C4géminé)'    # hors 18 structures _01b_quadri
    elif rad_seq == [0, 1, 2]:            # seulement C1C2C3 → trilitère
        struct = 'trilitère'
    else:
        struct = f'rad_seq:{rad_seq}'

    return struct, has_rej_prefix


# ── Collecter tous les patterns ──────────────────────────────────────────────
def extract_patterns(obj, out=None):
    if out is None: out = []
    if isinstance(obj, dict):
        if 'pattern' in obj: out.append(obj['pattern'])
        for k, v in obj.items():
            if k != 'pattern': extract_patterns(v, out)
    elif isinstance(obj, list):
        for item in obj: extract_patterns(item, out)
    return out

sec_quad = schemas.get('formes_verbales_quadriliteres', {})
f13      = schemas.get('formes_verbales_triliteres', {}).get('F13', {})
all_pats = list(dict.fromkeys(extract_patterns(sec_quad) + extract_patterns(f13)))

# ── Analyser chaque pattern ──────────────────────────────────────────────────
struct_to_pats = defaultdict(list)   # struct → [(pattern, rejeté)]
for p in all_pats:
    norm = normalise_ar(p)
    prefix, rad_seq, internals, suffix = analyse_template(norm)
    if prefix is None:
        continue
    # Reconstruire core_tokens pour map_to_structure
    tokens_full = []
    clean = re.sub(r'(ون|ين|ات|ة)$', '', norm)
    for c in clean:
        if c in R_IDX:
            tokens_full.append(('R', R_IDX[c]))
        else:
            tokens_full.append(('A', c))
    r_pos = [i for i, t in enumerate(tokens_full) if t[0] == 'R']
    core_tokens = tokens_full[r_pos[0]:r_pos[-1]+1] if r_pos else []
    struct, rejected = map_to_structure(prefix, rad_seq, internals, core_tokens)
    struct_to_pats[struct].append((p, norm, rejected))

# ── Les 18 structures _01b_quadri ────────────────────────────────────────────
STRUCTURES_18 = [
    # len_4
    'C1C2C3C4', 'C1C2C1C2', 'C1C2C1C3', 'C1C2C3C3',
    'C1C1C2C3', 'C1C2C3C2',
    # len_5
    'C1C2C1اC2', 'C1C2C3اC4', 'C1C2C1وC3', 'C1C2C3وC3',
    'C1C2C3وC4', 'C1C2C3يC4', 'C1C2اC1C2', 'C1C2يC1C2',
    'C1C2C3C3C4',
    # len_6
    'C1C2C1C2ان', 'C1C2اC3يC4', 'C1C2اC3يC3',
]

print("=" * 80)
print("COUVERTURE DES 18 STRUCTURES _01b_quadri PAR LE YAML (quadri + F13)")
print("=" * 80)
print()
print(f"  {'Structure':<22}  {'Couvert?':<10}  Patterns YAML correspondants")
print("  " + "-" * 76)

covered = []
missing = []
for s in STRUCTURES_18:
    entries = struct_to_pats.get(s, [])
    if entries:
        # Séparer: certains patterns ont prefixe rejeté par _01b_quadri
        ok      = [(p, n) for p, n, rej in entries if not rej]
        rej     = [(p, n) for p, n, rej in entries if rej]
        if ok:
            ex = ' · '.join(p for p, _ in ok[:4])
            status = '✅ oui'
            covered.append(s)
        else:
            # Tous les patterns ont un préfixe rejeté
            ex = ' · '.join(f'{p}(⚠rejeté)' for p, _ in rej[:3])
            status = '⚠ préfixé'
            missing.append(s)
        print(f"  {s:<22}  {status:<10}  {ex}")
    else:
        print(f"  {s:<22}  ❌ aucun")
        missing.append(s)

print()
print("=" * 80)
print("STRUCTURES HORS 18 présentes dans le YAML")
print("=" * 80)
for s, entries in sorted(struct_to_pats.items()):
    if s not in STRUCTURES_18:
        ex = ' · '.join(p for p, _, _ in entries[:3])
        rej_count = sum(1 for _, _, r in entries if r)
        ok_count  = len(entries) - rej_count
        print(f"  {s:<28}  ×{len(entries):>2}  (sans-préfixe:{ok_count} / préfixé:{rej_count})  ex: {ex}")

print()
print("=" * 80)
print(f"RÉSUMÉ : {len(covered)} couverte(s) sans préfixe  |  {len(missing)} manquante(s)")
print("=" * 80)
print(f"  Couverts  : {covered}")
print(f"  Manquants : {missing}")
