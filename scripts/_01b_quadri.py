"""
_01b_quadri.py — Identification des structures quadrilitères (et +).

Module interne (préfixe _), pas un script exécutable.
Importé par 04_05b.py (et tout futur script de correspondance quadrilatère).

Dépend de : rien (logique purement consonantique, pas d'import _01_norm).

Constantes publiques :
  SEMI_VOYELLES   — frozenset des semi-voyelles non radicales en C2-C4
  C1_REJETEES     — frozenset des lettres rejetées en position C1

Fonctions publiques :
  is_cons(c)                → bool
  len_4(w)                  → (structure, racine) | (None, None)
  len_5(w)                  → (structure, racine) | (None, None)
  len_6(w)                  → (structure, racine) | (None, None)
  identifier_structure(w)   → (structure, racine) | (None, None)

Structures reconnues :
  Longueur 4 : C1C2C1C2, C1C2C1C3, C1C2C3C3, C1C1C2C3, C1C2C3C2, C1C2C3C4
  Longueur 5 : C1C2C1اC2, C1C2C3اC4, C1C2C1وC3, C1C2C3وC3, C1C2C3وC4,
               C1C2C3يC4, C1C2اC1C2, C1C2يC1C2, C1C2C3C3C4
  Longueur 6 : C1C2C1C2ان, C1C2اC3يC4, C1C2اC3يC3

Contraintes radicales :
  C1, C2, C3, C4 ∉ {ا, ي}  (semi-voyelles non radicales dans ce contexte)
  و autorisé en radical (C1 des verbes assimilés)
  C1 ∉ {ا, ي, م, ت}        (lettres de construction initiales ; ن autorisé)
"""
from __future__ import annotations

# Semi-voyelles utilisées comme marqueurs d'extension (jamais radicales en C2-C4)
# NB : و peut être radical (verbes assimilés : وجد، وقف…) → retiré de SEMI_VOYELLES
SEMI_VOYELLES = frozenset('اي')

# Lettres rejetées en C1 : ا et ي (filtrés par is_cons) + lettres de construction initiales
# و autorisé en C1 (radical des verbes assimilés)
C1_REJETEES = frozenset('ايمت')


def is_cons(c: str) -> bool:
    """Vrai si c peut être une consonne radicale (∉ semi-voyelles)."""
    return c not in SEMI_VOYELLES


# ─── Longueur 4 ───────────────────────────────────────────────────────────────

def len_4(w: str) -> tuple[str, str] | tuple[None, None]:
    """Identifie la structure d'un mot normalisé de longueur 4.

    Structures testées dans l'ordre :
      C1C2C1C2  w[0]==w[2] et w[1]==w[3]          (bigramme redoublé)
      C1C2C1C3  w[0]==w[2] et w[1]≠w[3]           (C1 répété, C3 nouveau)
      C1C2C3C3  w[2]==w[3] et w[0]≠w[2]           (C3 géminée finale)
      C1C1C2C3  w[0]==w[1]                         (C1 géminé en tête)
      C1C2C3C2  w[1]==w[3] et w[0]≠w[2]           (C2 répété en finale)
      C1C2C3C4  4 consonnes toutes distinctes

    Retourne (structure, racine) ou (None, None).
    La racine = les 4 caractères du mot (toutes les positions sont radicales).
    """
    if len(w) != 4:
        return None, None
    c1, c2, c3, c4 = w
    if not all(is_cons(c) for c in w):
        return None, None
    if c1 in C1_REJETEES:
        return None, None
    if c1 == c3 and c2 == c4:
        return 'C1C2C1C2', w
    if c1 == c3 and c2 != c4:
        return 'C1C2C1C3', w
    if c3 == c4 and c1 != c3:
        return 'C1C2C3C3', w
    if c1 == c2:
        return 'C1C1C2C3', w
    if c2 == c4 and c1 != c3:
        return 'C1C2C3C2', w
    if len({c1, c2, c3, c4}) == 4:
        return 'C1C2C3C4', w
    return None, None


# ─── Longueur 5 ───────────────────────────────────────────────────────────────

def len_5(w: str) -> tuple[str, str] | tuple[None, None]:
    """Identifie la structure d'un mot normalisé de longueur 5.

    Structures testées (extension en positions 2 ou 3 : ا, و, ي) :
      Extension en position 3 (w[3]) :
        ا → C1C2C1اC2, C1C2C3اC4
        و → C1C2C1وC3, C1C2C3وC3, C1C2C3وC4
        ي → C1C2C3يC4
      Extension en position 2 (w[2]) :
        ا → C1C2اC1C2
        ي → C1C2يC1C2
      5 consonnes brutes, C3 géminée :
        C1C2C3C3C4 (racine = C1C2C3C4, C3 dédoublée absorbée)

    Retourne (structure, racine) ou (None, None).
    """
    if len(w) != 5:
        return None, None

    ext3 = w[3]

    # Extension en position 3 : ا
    if ext3 == 'ا':
        # C1C2C1اC2 : redoublement du bigramme avec alif interne
        if w[0] == w[2] and w[4] == w[1]:
            c1, c2 = w[0], w[1]
            if is_cons(c1) and is_cons(c2) and c1 not in C1_REJETEES:
                return 'C1C2C1اC2', c1 + c2 + c1 + c2
        # C1C2C3اC4 : 4 consonnes distinctes
        if all(is_cons(w[i]) for i in [0, 1, 2, 4]):
            c1, c2, c3, c4 = w[0], w[1], w[2], w[4]
            if c1 not in C1_REJETEES and len({c1, c2, c3, c4}) == 4:
                return 'C1C2C3اC4', c1 + c2 + c3 + c4

    # Extension en position 3 : و
    elif ext3 == 'و':
        # C1C2C1وC3 : C1 répété en pos. 2, C3 ≠ C2
        if w[0] == w[2] and is_cons(w[4]):
            c1, c2, c3 = w[0], w[1], w[4]
            if is_cons(c1) and is_cons(c2) and c1 not in C1_REJETEES and c2 != c3:
                return 'C1C2C1وC3', c1 + c2 + c1 + c3
        # C1C2C3وC3 : C3 répété après waw, C1 ≠ C3
        if w[2] == w[4] and w[0] != w[2] and is_cons(w[4]):
            c1, c2, c3 = w[0], w[1], w[2]
            if is_cons(c1) and is_cons(c2) and is_cons(c3) and c1 not in C1_REJETEES:
                return 'C1C2C3وC3', c1 + c2 + c3 + c3
        # C1C2C3وC4 : 4 consonnes toutes distinctes
        if all(is_cons(w[i]) for i in [0, 1, 2, 4]):
            c1, c2, c3, c4 = w[0], w[1], w[2], w[4]
            if c1 not in C1_REJETEES and len({c1, c2, c3, c4}) == 4:
                return 'C1C2C3وC4', c1 + c2 + c3 + c4

    # Extension en position 3 : ي
    elif ext3 == 'ي':
        # C1C2C3يC4 : 4 consonnes distinctes, ي en position 3
        if all(is_cons(w[i]) for i in [0, 1, 2, 4]):
            c1, c2, c3, c4 = w[0], w[1], w[2], w[4]
            if c1 not in C1_REJETEES and len({c1, c2, c3, c4}) == 4:
                return 'C1C2C3يC4', c1 + c2 + c3 + c4

    # Extension en position 2 : ا ou ي
    if w[2] == 'ا':
        # C1C2اC1C2 : redoublement du bigramme avec alif médian
        if w[0] == w[3] and w[1] == w[4]:
            c1, c2 = w[0], w[1]
            if is_cons(c1) and is_cons(c2) and c1 not in C1_REJETEES:
                return 'C1C2اC1C2', c1 + c2 + c1 + c2
    if w[2] == 'ي':
        # C1C2يC1C2 : redoublement du bigramme avec ya médian
        if w[0] == w[3] and w[1] == w[4]:
            c1, c2 = w[0], w[1]
            if is_cons(c1) and is_cons(c2) and c1 not in C1_REJETEES:
                return 'C1C2يC1C2', c1 + c2 + c1 + c2

    # 5 consonnes brutes : C3 géminée, racine = C1C2C3C4
    if all(is_cons(w[i]) for i in range(5)) and w[2] == w[3]:
        c1, c2, c3, c4 = w[0], w[1], w[2], w[4]
        if c1 not in C1_REJETEES and len({c1, c2, c3, c4}) == 4:
            return 'C1C2C3C3C4', c1 + c2 + c3 + c4

    return None, None


# ─── Longueur 6 ───────────────────────────────────────────────────────────────

def len_6(w: str) -> tuple[str, str] | tuple[None, None]:
    """Identifie la structure d'un mot normalisé de longueur 6.

    Structures testées :
      C1C2C1C2ان : bigramme redoublé + suffixe ان
      C1C2اC3يC4 : alif en pos. 2, ya en pos. 4, 4 consonnes distinctes
      C1C2اC3يC3 : même schème mais C3 géminée finale (C3==C4)

    Retourne (structure, racine) ou (None, None).
    """
    if len(w) != 6:
        return None, None

    # C1C2C1C2ان : bigramme redoublé + suffixe ان
    if w[4] == 'ا' and w[5] == 'ن' and w[0] == w[2] and w[1] == w[3]:
        c1, c2 = w[0], w[1]
        if is_cons(c1) and is_cons(c2) and c1 not in C1_REJETEES:
            return 'C1C2C1C2ان', c1 + c2 + c1 + c2

    # C1C2اC3يC4 / C1C2اC3يC3
    if w[2] == 'ا' and w[4] == 'ي':
        c1, c2, c3, c4 = w[0], w[1], w[3], w[5]
        if (all(is_cons(c) for c in [c1, c2, c3, c4])
                and c1 not in C1_REJETEES
                and len({c1, c2, c3, c4}) == 4):
            return 'C1C2اC3يC4', c1 + c2 + c3 + c4
        # C1C2اC3يC3 : C3 géminée finale
        if (all(is_cons(c) for c in [c1, c2, c3])
                and c1 not in C1_REJETEES
                and c3 == c4
                and len({c1, c2, c3}) == 3):
            return 'C1C2اC3يC3', c1 + c2 + c3 + c4

    return None, None


# ─── Point d'entrée unifié ────────────────────────────────────────────────────

def identifier_structure(w: str) -> tuple[str, str] | tuple[None, None]:
    """Délègue à len_4, len_5 ou len_6 selon la longueur du mot normalisé.

    w = mot arabe normalisé (sortie de normalise_ar).
    Retourne (structure, racine) ou (None, None) si aucune structure reconnue.
    """
    n = len(w)
    if n == 4:
        return len_4(w)
    if n == 5:
        return len_5(w)
    if n == 6:
        return len_6(w)
    return None, None
