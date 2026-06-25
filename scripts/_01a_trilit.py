"""
_01a_trilit.py — Correspondance trilitère par schèmes YAML.

Module interne (préfixe _), pas un script exécutable.
Importé par 04_05a.py (et tout futur script de correspondance trilitère).

Dépend de :
  _01_norm.py  — normalise_ar, RADICAL_LETTERS

Fonctions publiques :
  load_yaml(yaml_path)                  → list[tuple[str, str]]
  corresp_yaml(word_norm, pat_norm)     → list[str] | None
  valid_radicales(radicals)             → bool
  decision_finale(candidates)           → ('certaine'|'ambigue'|'aucune', ...)
"""
from __future__ import annotations

from typing import Literal
import yaml
from pathlib import Path

import sys
_SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(_SCRIPTS))
from _01_norm import normalise_ar, RADICAL_LETTERS


# ─── Chargement et normalisation des patterns YAML ────────────────────────────

def _extract_patterns(obj, out=None):
    """Parcourt récursivement le YAML et collecte toutes les valeurs 'pattern'."""
    if out is None:
        out = []
    if isinstance(obj, dict):
        if 'pattern' in obj:
            out.append(obj['pattern'])
        for v in obj.values():
            _extract_patterns(v, out)
    elif isinstance(obj, list):
        for item in obj:
            _extract_patterns(item, out)
    return out


def load_yaml(yaml_path: Path) -> list[tuple[str, str]]:
    """Charge les patterns trilitères depuis le fichier YAML.

    Retourne une liste de tuples (pattern_brut, pattern_normalisé).
    Filtre : seuls les patterns dont la forme normalisée contient exactement
    les 3 lettres {ف, ع, ل} (chacune au moins une fois) sont conservés.
    Dédoublonnage sur le pattern normalisé.
    """
    data = yaml.safe_load(yaml_path.read_text(encoding='utf-8'))
    raw_list = _extract_patterns(data)
    seen = set()
    result = []
    for p in raw_list:
        pn = normalise_ar(p)
        if not RADICAL_LETTERS.issubset(set(pn)):
            continue
        if pn not in seen:
            seen.add(pn)
            result.append((p, pn))
    return result


# ─── Correspondance lettre-à-lettre ───────────────────────────────────────────

def corresp_yaml(word_norm: str, pat_norm: str) -> list[str] | None:
    """Correspondance lettre-à-lettre avec gestion de la gémination (shadda expansé).

    Après normalise_ar, un schème comme فَعَّال devient فععال (5 chars) et
    le mot حزّاز devient حززاز (5 chars). Deux lettres radicales identiques
    consécutives dans le pattern représentent UNE SEULE radicale géminée.

    Retourne la liste des radicales extraites, ou None si pas de correspondance.

    Algorithme :
      Si longueurs différentes → None.
      Pour chaque position i :
        - pat[i] ∈ RADICAL_LETTERS ET pat[i+1] == pat[i] :
            géminée → word[i] doit == word[i+1] ; absorber les 2, 1 seule radicale.
        - pat[i] ∈ RADICAL_LETTERS (cas simple) :
            ajouter word[i] comme radicale.
        - pat[i] ∉ RADICAL_LETTERS (lettre de construction) :
            word[i] doit être identique.
    """
    if len(word_norm) != len(pat_norm):
        return None

    radicals: list[str] = []
    i = 0
    n = len(pat_norm)

    while i < n:
        pc = pat_norm[i]
        wc = word_norm[i]

        if pc in RADICAL_LETTERS:
            # Géminée dans le pattern (shadda expansé)
            if i + 1 < n and pat_norm[i + 1] == pc:
                if word_norm[i + 1] != wc:
                    return None   # le mot n'a pas la géminée attendue
                radicals.append(wc)
                i += 2            # absorber les deux positions en une radicale
            else:
                radicals.append(wc)
                i += 1
        else:
            # Lettre de construction : doit correspondre exactement
            if wc != pc:
                return None
            i += 1

    return radicals


# ─── Validation des radicales extraites ───────────────────────────────────────

def valid_radicales(radicals: list[str]) -> bool:
    """Valide un triplet de radicales extraites par corresp_yaml.

    Règles :
      - Exactement 3 radicales requises.
      - R1 ∉ {ا, ي}   (lettre de construction / ambigu)
      - R2 ≠ ا
      - R3 ∉ {ا, ى}
    """
    if not radicals or len(radicals) != 3:
        return False
    if radicals[0] in ('ا', 'ي'):
        return False
    if radicals[1] == 'ا':
        return False
    if radicals[2] in ('ا', 'ى'):
        return False
    return True


# ─── Décision finale ──────────────────────────────────────────────────────────

def decision_finale(
    candidates: dict[str, str],
) -> tuple[Literal['aucune'], str, str] | tuple[Literal['certaine'], str, str] | tuple[Literal['ambigue'], list[tuple[str, str]]]:
    """Prend une décision à partir du dict {racine: pattern_brut}.

    Retourne un tuple selon le nombre de candidats valides :
      - 0 candidat  → ('aucune', '', '')
      - 1 candidat  → ('certaine', racine, scheme)
      - N candidats → ('ambigue', [(racine1, scheme1), …])
    """
    n = len(candidates)
    if n == 0:
        return ('aucune', '', '')
    if n == 1:
        racine, scheme = next(iter(candidates.items()))
        return ('certaine', racine, scheme)
    return ('ambigue', list(candidates.items()))
