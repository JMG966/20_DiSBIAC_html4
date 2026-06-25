"""
_02_utils.py — Helpers HTML/DOM partagés par les scripts du pipeline.

Module interne (préfixe _), pas un script exécutable.
Fournit :
  - AR, AR_SEQ : regex de détection / découpage de texte arabe
  - get_text()         : texte brut d'un nœud DOM (NavigableString ou Tag)
  - clean()            : normalise les espaces multiples
  - prepend_text_to_strong() : insère du texte au début d'un <strong>
  - merge_strongs()    : fusionne le contenu de s2 dans s1

  Normalisation arabe — réexportée depuis _01_norm :
  - SHADDA, VOWELS, TANWEEN_*, ALEF, ALEF_MAQSURA, TA_MARBUTA, WAW
  - RADICAL_LETTERS    : {ف, ع, ل}
  - normalise_ar(s, translitt='', tanween='') : 8 règles sur le mot arabe
  - normalise_tr(t)    : 5 règles sur la translittération latine
  - FIELDS_CANON, canon_row()

  Correspondance trilitère — réexportée depuis _01a_trilit :
  - load_yaml, corresp_yaml, valid_radicales, decision_finale

  Correspondance quadrilitère — réexportée depuis _01b_quadri :
  - is_cons, SEMI_VOYELLES, C1_REJETEES
  - len_4, len_5, len_6, identifier_structure
"""
from __future__ import annotations

import re

# Réexport complet de _01_norm pour compatibilité ascendante
from _01_norm import (
    SHADDA, VOWELS, TANWEEN_FATH, TANWEEN_DAMM, TANWEEN_KASR,
    ALEF, ALEF_MAQSURA, TA_MARBUTA, WAW, RADICAL_LETTERS,
    normalise_ar, normalise_tr,
    FIELDS_CANON, canon_row,
)

# Réexport _01a_trilit (correspondance trilitère)
from _01a_trilit import (
    load_yaml, corresp_yaml, valid_radicales, decision_finale,
)

# Réexport _01b_quadri (correspondance quadrilitère)
from _01b_quadri import (
    SEMI_VOYELLES, C1_REJETEES,
    is_cons, len_4, len_5, len_6, identifier_structure,
)


# ── Regex arabe ───────────────────────────────────────────────────────────────

# Détecte la présence d'au moins un caractère arabe (bloc Unicode U+0600–U+06FF)
AR = re.compile(r'[\u0600-\u06FF]')

# Capture les séquences contiguës de caractères arabes.
# Utilisé avec re.split() : les indices impairs sont les groupes arabes.
AR_SEQ = re.compile(r'([\u0600-\u06FF]+)')


# ── Texte ─────────────────────────────────────────────────────────────────────

def get_text(node) -> str:
    """Retourne le texte brut d'un nœud DOM (NavigableString, Tag, ou autre)."""
    from bs4 import Tag
    from bs4.element import NavigableString
    if isinstance(node, NavigableString):
        return str(node)
    if isinstance(node, Tag):
        return node.get_text('')
    return ''


def clean(s: str) -> str:
    """Réduit toute suite d'espaces à un seul espace, supprime les extrémités."""
    return re.sub(r'\s+', ' ', s).strip()


# ── Manipulation DOM ──────────────────────────────────────────────────────────

def prepend_text_to_strong(strong, text: str) -> None:
    """
    Insère `text` au tout début du contenu d'un <strong>,
    avec un espace de séparation si nécessaire.
    Ne fait rien si `text` est vide après strip.
    """
    from bs4 import Tag
    from bs4.element import NavigableString
    text = text.strip()
    if not text:
        return
    children = list(strong.children)
    if not children:
        strong.append(NavigableString(text))
        return
    first = children[0]
    if isinstance(first, NavigableString):
        existing = str(first)
        sep = '' if existing.startswith(' ') else ' '
        first.replace_with(NavigableString(text + sep + existing))
    else:
        strong.insert(0, NavigableString(text + ' '))


def merge_strongs(s1, separator: str, s2) -> None:
    """
    Déplace tout le contenu de s2 à la fin de s1 (avec séparateur),
    puis détruit s2.

    Le séparateur (texte inter-strong : virgule, point-virgule, etc.)
    est nettoyé et inséré avant le contenu déplacé.
    """
    from bs4.element import NavigableString
    sep = separator.strip()
    if sep:
        s1.append(NavigableString(sep + ' '))
    else:
        # S'assurer qu'il y a un espace de jonction
        current_text = s1.get_text('')
        if current_text and not current_text.endswith(' '):
            s1.append(NavigableString(' '))
    for child in list(s2.children):
        s1.append(child.extract())
    s2.decompose()


