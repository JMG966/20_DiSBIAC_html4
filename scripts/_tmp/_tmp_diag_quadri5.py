"""
Diagnostic v5 — couverture des 18 structures _01b_quadri par le YAML.

Principe correct :
  Les marqueurs radicaux (ف ع ل ط) sont de PURS PLACEHOLDERS POSITIONNELS.
  Aucune contrainte de distinctivité : فعلط couvre aussi bien C1C2C3C4 que
  C1C2C1C2 (si ف=ل et ع=ط dans le mot réel).

  La couverture d'une structure dépend UNIQUEMENT de la SIGNATURE D'AUGMENTS
  du template : positions et valeurs des caractères fixes (ا و ي ن) entre/autour
  des slots radicaux, APRÈS suppression des préfixes et suffixes grammaticaux.

Démarche :
  1. Pour chaque pattern YAML, extraire sa signature de core :
       - nombre de slots radicaux
       - augments internes (position relative, valeur)
       - augments de suffixe (ان…)
  2. Pour chaque structure des 18, définir la signature requise.
  3. Croiser → couvert / non couvert.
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

# Marqueurs radicaux quadrilitères
RADICAL = {'ف', 'ع', 'ل', 'ط'}
# Préfixes de construction (C1_REJETEES + ت)
PREFIX_AUGMENTS = {'م', 'ت', 'ي', 'ا'}
# Suffixes grammaticaux à supprimer
SUFFIX_RE = re.compile(r'(ان|ون|ين|ات|ة)$')

def core_signature(pat: str):
    """
    Retourne (n_slots, intern_augments, has_an_suffix) pour un pattern YAML.

    - n_slots       : nombre de slots radicaux dans le core
    - intern_augments : liste de (pos_après_Nth_slot, char) pour ا و ي ن internes
    - has_an_suffix : True si le pattern se termine par ان (après les radicaux)

    La signature ignore les préfixes de construction (م ت ي ا) et les suffixes
    grammaticaux (ة ات ون ين ان).
    """
    norm = normalise_ar(pat)

    # 1. Supprimer le suffixe grammatical (mais noter ان spécial)
    has_an = norm.endswith('ان') and any(c in RADICAL for c in norm[:-2])
    clean  = SUFFIX_RE.sub('', norm)

    # 2. Tokeniser : ('R') pour radical, ('A', c) pour augment
    tokens = []
    for c in clean:
        if c in RADICAL:
            tokens.append(('R',))
        else:
            tokens.append(('A', c))

    # 3. Trouver les positions du 1er et dernier radical
    r_pos = [i for i, t in enumerate(tokens) if t[0] == 'R']
    if not r_pos:
        return None

    first_r, last_r = r_pos[0], r_pos[-1]

    # 4. Préfixe : tout ce qui est avant le 1er radical
    prefix = [t[1] for t in tokens[:first_r] if t[0] == 'A']

    # 5. Core : entre 1er et dernier radical (inclus)
    core = tokens[first_r:last_r+1]
    n_slots = sum(1 for t in core if t[0] == 'R')

    # 6. Augments internes : dans le core, indexés par "après quel slot?"
    intern_augs = []
    slot_idx = 0
    for t in core:
        if t[0] == 'R':
            slot_idx += 1
        else:
            intern_augs.append((slot_idx, t[1]))   # après le slot_idx-ème radical

    return (tuple(prefix), n_slots, tuple(intern_augs), has_an)


# ── Définir les signatures requises pour les 18 structures ───────────────────
# Format : (n_slots, intern_augs_requis, has_an)
# intern_augs_requis : frozenset des (pos, char) → on teste ⊆ ou ==

# Correspondance structure → signature minimale du template
# (le template peut avoir n'importe quel prefix ; l'important est le CORE)
STRUCT_SIGS = {
    # len_4 (4 slots, aucun augment interne)
    'C1C2C3C4'   : (4, frozenset(), False),
    'C1C2C1C2'   : (4, frozenset(), False),
    'C1C2C1C3'   : (4, frozenset(), False),
    'C1C2C3C3'   : (4, frozenset(), False),
    'C1C1C2C3'   : (4, frozenset(), False),
    'C1C2C3C2'   : (4, frozenset(), False),
    # len_5 — ا ou و ou ي APRÈS le 3ème slot (position 3)
    'C1C2C3اC4'  : (4, frozenset([(3,'ا')]), False),
    'C1C2C1اC2'  : (4, frozenset([(3,'ا')]), False),
    'C1C2C3وC4'  : (4, frozenset([(3,'و')]), False),
    'C1C2C3وC3'  : (4, frozenset([(3,'و')]), False),
    'C1C2C1وC3'  : (4, frozenset([(3,'و')]), False),
    'C1C2C3يC4'  : (4, frozenset([(3,'ي')]), False),
    # len_5 — ا ou ي APRÈS le 2ème slot (position 2)
    'C1C2اC1C2'  : (4, frozenset([(2,'ا')]), False),
    'C1C2يC1C2'  : (4, frozenset([(2,'ي')]), False),
    # len_5 — 5 slots radicaux, C3 géminée interne (pas d'augment fixe)
    'C1C2C3C3C4' : (5, frozenset(), False),
    # len_6
    'C1C2C1C2ان' : (4, frozenset(), True),           # 4 slots + suffixe ان
    'C1C2اC3يC4' : (4, frozenset([(2,'ا'),(4,'ي')]), False),
    'C1C2اC3يC3' : (4, frozenset([(2,'ا'),(4,'ي')]), False),
}

# ── Collecter tous les patterns YAML ────────────────────────────────────────
def collect_patterns(obj, out=None):
    if out is None: out = []
    if isinstance(obj, dict):
        if 'pattern' in obj: out.append(obj['pattern'])
        for k, v in obj.items():
            if k != 'pattern': collect_patterns(v, out)
    elif isinstance(obj, list):
        for item in obj: collect_patterns(item, out)
    return out

sec_quad = schemas.get('formes_verbales_quadriliteres', {})
f13      = schemas.get('formes_verbales_triliteres', {}).get('F13', {})
all_pats = list(dict.fromkeys(collect_patterns(sec_quad) + collect_patterns(f13)))

# Analyser
analyzed = {}   # pat → (prefix, n_slots, intern_augs_frozenset, has_an)
for p in all_pats:
    sig = core_signature(p)
    if sig:
        prefix, n_slots, intern_augs, has_an = sig
        analyzed[p] = (prefix, n_slots, frozenset(intern_augs), has_an)

# Grouper les patterns par signature de CORE (sans prefix)
core_to_pats = defaultdict(list)
for p, (prefix, n_slots, intern_augs, has_an) in analyzed.items():
    core_to_pats[(n_slots, intern_augs, has_an)].append((p, prefix))

# ── Vérifier la couverture ───────────────────────────────────────────────────
STRUCTURES_18 = list(STRUCT_SIGS.keys())

print("=" * 82)
print("COUVERTURE DES 18 STRUCTURES _01b_quadri — analyse par signature d'augments")
print("=" * 82)
print(f"\n  {'Structure':<22} {'Sig requise':<28} {'Couvert?':<10} Exemples de patterns")
print("  " + "-" * 80)

covered_ok  = []
covered_pref = []
missing     = []

for struct in STRUCTURES_18:
    req_n, req_aug, req_an = STRUCT_SIGS[struct]
    req_key = (req_n, req_aug, req_an)

    # Patterns avec exactement cette signature de core
    matching = core_to_pats.get(req_key, [])

    # Séparer bare (pas de préfixe rejeté) vs préfixés
    bare = [(p, pfx) for p, pfx in matching if not pfx or pfx[0] not in PREFIX_AUGMENTS]
    pref = [(p, pfx) for p, pfx in matching if pfx and pfx[0] in PREFIX_AUGMENTS]

    aug_desc = f"n={req_n} aug={sorted(req_aug)} an={req_an}"

    if bare:
        ex = ' · '.join(p for p,_ in bare[:4])
        print(f"  {'✅ '+struct:<23} {aug_desc:<28} {'oui (bare)':<10} {ex}")
        covered_ok.append(struct)
    elif pref:
        ex = ' · '.join(p for p,_ in pref[:3])
        print(f"  {'⚠ '+struct:<23} {aug_desc:<28} {'préfixé':<10} {ex}")
        covered_pref.append(struct)
    else:
        print(f"  {'❌ '+struct:<23} {aug_desc:<28} {'ABSENT'}")
        missing.append(struct)

# ── Signatures présentes dans le YAML mais hors 18 ──────────────────────────
known_sigs = {(req_n, req_aug, req_an) for req_n, req_aug, req_an in STRUCT_SIGS.values()}
print()
print("=" * 82)
print("SIGNATURES YAML HORS STRUCTURES _01b_quadri")
print("=" * 82)
for key, pats in sorted(core_to_pats.items(), key=lambda x: x[0][0]):
    if key not in known_sigs:
        n, aug, an = key
        bare = [p for p, pfx in pats if not pfx or pfx[0] not in PREFIX_AUGMENTS]
        pref = [p for p, pfx in pats if pfx and pfx[0] in PREFIX_AUGMENTS]
        ex   = ' · '.join((bare or pref)[:3])
        print(f"  n={n} aug={sorted(aug)} an={an}  (bare:{len(bare)}/préf:{len(pref)})  ex: {ex}")

print()
print("=" * 82)
print(f"RÉSUMÉ")
print("=" * 82)
print(f"  ✅ Couvert (bare)    : {len(covered_ok):>2}  {covered_ok}")
print(f"  ⚠  Couvert (préfixé): {len(covered_pref):>2}  {covered_pref}")
print(f"  ❌ Absent            : {len(missing):>2}  {missing}")
