"""
_01_norm.py — Normalisation arabe et translittération.

Module interne (préfixe _), pas un script exécutable.
Importé par _02_utils, 04_04, 04_05a, 04_05b et tout script
qui a besoin de réduire un mot arabe ou une translittération
à sa forme consonantique nue.

Constantes :
  SHADDA, VOWELS, TANWEEN_FATH/DAMM/KASR
  ALEF, ALEF_MAQSURA, TA_MARBUTA, WAW
  RADICAL_LETTERS  — {ف, ع, ل}

Fonctions :
  normalise_ar(s, translitt='', tanween='') — 8 règles sur le mot arabe
  normalise_tr(t)                           — 5 règles sur la translittération
"""
from __future__ import annotations

import re

# ── Constantes diacritiques Unicode ──────────────────────────────────────────

SHADDA        = '\u0651'   # ّ
VOWELS        = frozenset('\u064E\u064F\u0650\u0652\u064B\u064C\u064D')
TANWEEN_FATH  = '\u064B'   # ً
TANWEEN_DAMM  = '\u064C'   # ٌ
TANWEEN_KASR  = '\u064D'   # ٍ
ALEF          = '\u0627'   # ا
ALEF_MAQSURA  = '\u0649'   # ى
TA_MARBUTA    = '\u0629'   # ة
WAW           = '\u0648'   # و
RADICAL_LETTERS = frozenset('فعل')

# ── Table arabe → translittération (consonnes normalisées) ───────────────────
_AR_CONS: dict[str, str] = {
    'ء': 'ʾ', 'ب': 'b', 'ت': 't', 'ث': 'ṯ', 'ج': 'ǧ',
    'ح': 'ḥ', 'خ': 'ḫ', 'د': 'd', 'ذ': 'ḏ', 'ر': 'r',
    'ز': 'z', 'س': 's', 'ش': 'š', 'ص': 'ṣ', 'ض': 'ḍ',
    'ط': 'ṭ', 'ظ': 'ẓ', 'ع': 'ʿ', 'غ': 'ġ', 'ف': 'f',
    'ق': 'q', 'ك': 'k', 'ل': 'l', 'م': 'm', 'ن': 'n',
    'ه': 'h', 'و': 'w', 'ي': 'y', 'ى': 'y',
}


def ar_to_tr(s: str) -> str:
    """Convertit une chaîne de consonnes arabes normalisées en translittération.

    Utilise la table _AR_CONS (convention DIN 31635).
    Les caractères non reconnus sont conservés tels quels.
    """
    return ''.join(_AR_CONS.get(c, c) for c in s)


# ── Normalisation arabe ───────────────────────────────────────────────────────

def normalise_ar(s: str, translitt: str = '', tanween: str = '') -> str:
    """Normalise un mot arabe ou un pattern de schème (8 règles).

    Pour les patterns YAML, appeler sans translitt ni tanween.
    Pour les mots du CSV, passer translitt et tanween.

    Règles :
      1. Supprimer ات final
      2. Supprimer ة final
      3. Supprimer يّ final
      4. Normaliser آ → ءا
      5. Dédoubler les shadda : بّ → بب
      6. Normaliser hamza : أإئؤ → ء
      7. Traiter le tanween (selon translitt + tanween)
      8. Supprimer voyelles courtes (fatha, damma, kasra, sukun)
    """
    # 1 — Supprimer ات final : pluriel féminin régulier (كَلِمَات → كَلِم)
    s = re.sub('ات$', '', s)
    # 2 — Supprimer ة final : ta marbuta, marque du féminin (مَدْرَسَة → مَدْرَس)
    s = re.sub('ة$', '', s)
    # 3 — Supprimer يّ final : nisba masculine (مِصْرِيّ → مِصْر)
    # Tolérer les voyelles courtes entre ي et shadda (يَّ يِّ يُّ)
    s = re.sub('ي[\u064e\u064f\u0650]?\u0651$', '', s)
    # 4 — Normaliser آ → ءا : alif madda = hamza + alif long (آ = U+0622 → ء + ا)
    s = s.replace('آ', 'ءا')
    # 5 — dédoubler la consonne portant le shadda
    # ⚠️  L'ordre shadda/voyelle varie selon la source : ordre NFC canonique
    # (fatha CCC=30 < shadda CCC=33) → voyelle avant shadda ; mais du texte
    # non normalisé peut avoir shadda avant la voyelle. Dans les deux cas,
    # result[-1] peut être soit la voyelle soit la consonne. On cherche donc
    # en arrière le premier caractère hors VOWELS.
    result = []
    for c in s:
        if c == SHADDA:
            if result:
                last_cons = next(
                    (prev for prev in reversed(result) if prev not in VOWELS),
                    None
                )
                if last_cons is not None:
                    result.append(last_cons)
        else:
            result.append(c)
    s = ''.join(result)
    # 6 — Normaliser les variantes de hamza : أ (U+0623) إ (U+0625) ئ (U+0626) ؤ (U+0624) → ء (U+0621)
    s = re.sub('[\u0623\u0625\u0626\u0624]', '\u0621', s)
    # 7 — Traiter le tanween : supprimer la désinence casuelle sans écraser la racine.
    #   Le tanween est détecté par le champ `tanween` ('an'/'in') issu du <sup>.
    #   La logique s'appuie aussi sur n = longueur de la translittération après
    #   suppression des voyelles courtes a/u/i (les voyelles longues ā/ū/ī et
    #   toutes les consonnes restent). n mesure donc la "masse consonantique
    #   élargie" du mot : consonnes + voyelles longues.
    #   Seuil n ≥ 3 : heuristique pour distinguer l'alif casuel (tanween-an
    #   non radical) de l'alif radical.
    #   ⚠️  LIMITE CONNUE : cette heuristique échoue pour les racines trilitères
    #   à 3e radicale faible (ا ou ى), ex. هُدًى (root ه-د-ي, tr_clean="hdn",
    #   n=3) → le ى est supprimé comme alif casuel alors qu'il est radical.
    #   Un traitement correct nécessiterait de connaître la racine a priori
    #   (problème circulaire). Ces cas doivent être traités manuellement.
    #
    #   Cas traités pour tanween in ('an', 'in') :
    #     a) ةً final (ta marbuta + tanween-fath) → supprimer les 2 chars
    #        ex. نِعْمَةً → نِعْمَ  (racine ن-ع-م)
    #     b) ًا ou اً final (tanween-fath + alif, ordre variable) :
    #        si n ≥ 3 → supprimer les 2 chars (alif + tanween-fath présumés casuels)
    #        si n < 3 → supprimer seulement le tanween-fath (alif présumé radical)
    #        ⚠️  Même pour n < 3, l'alif peut être non radical (ex. يَدًا, root ي-د-ي,
    #        n=2 si translitt="yad" → code conserve l'alif à tort). Cas limite.
    #     c) Même logique avec ى (alif maqsura) à la place de ا
    #        ex. هُدًى (n=2) → هُد
    #     d) tanween-in (kasra tanween) → supprimer seulement la kasra tanween (U+064D)
    #        ex. كِتَابٍ → كِتَاب
    #     e) cas général (tanween-damm ou fath résiduel) → supprimer tous les tanween
    if tanween in ('an', 'in'):
        tr_clean = re.sub('[aui]', '', translitt)
        n = len(tr_clean)
        if s.endswith(TA_MARBUTA + TANWEEN_FATH):              # cas a
            s = s[:-2]
        elif s.endswith(TANWEEN_FATH + ALEF) or s.endswith(ALEF + TANWEEN_FATH):   # cas b
            s = s[:-2] if n >= 3 else s.replace(TANWEEN_FATH, '')
        elif s.endswith(TANWEEN_FATH + ALEF_MAQSURA) or s.endswith(ALEF_MAQSURA + TANWEEN_FATH):  # cas c
            s = s[:-2] if n >= 3 else s.replace(TANWEEN_FATH, '')
        elif tanween == 'in':                                   # cas d
            s = s.replace(TANWEEN_KASR, '')
        else:                                                   # cas e
            s = s.replace(TANWEEN_FATH, '').replace(TANWEEN_DAMM, '').replace(TANWEEN_KASR, '')
    # 8 — Supprimer les voyelles courtes restantes : fatha (U+064E), damma (U+064F),
    #      kasra (U+0650), sukun (U+0652). Le tanween a été entièrement traité
    #      par la règle 7 (il est diacritique de la dernière consonne uniquement).
    s = ''.join(c for c in s if c not in VOWELS)
    return s


def normalise_tr(t: str) -> str:
    """Normalise une translittération latine pour mesure consonantique.

    Convention d'entrée : آ est toujours translittéré ʾā (hamza + alif long).
    Cette séquence est conservée telle quelle — seule la correspondance avec
    le schème peut déterminer si le ā est radical ou lettre de construction.

    Règles appliquées :
    1. Supprimer āt final (≡ ات$) — pluriel féminin régulier
    2. Supprimer aẗ final (≡ ة$) — ta marbuta
    3. Supprimer iyy final (≡ يّ$) — suffixe de relation masculin
    4. Supprimer voyelles courtes a, u, i — les voyelles longues ā/ū/ī sont
       conservées car elles participent à la structure et leur statut
       (radical ou de construction) dépend du schème.
    """
    t = re.sub(r'āt$', '', t)
    t = re.sub(r'aẗ$', '', t)
    t = re.sub(r'iyy$', '', t)
    t = re.sub(r'[aui]', '', t)
    return t


# ── Structure canonique des CSV ───────────────────────────────────────────────

FIELDS_CANON = [
    'entry_id', 'ar_word', 'translitt', 'translitt_norm',
    'racine', 'scheme', 'structure', 'tanween',
    'texte_entree', 'strong',
]


def canon_row(**kwargs) -> dict:
    """Retourne un dict avec tous les champs canoniques, vides par défaut."""
    row = {f: '' for f in FIELDS_CANON}
    row.update({k: v for k, v in kwargs.items() if k in FIELDS_CANON})
    return row
