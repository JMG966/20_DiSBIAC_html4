"""
_diag_yaml_match.py — Matching lettre-à-lettre schème YAML / mot arabe.

Principe (conforme à la consigne) :
  استكتب  ←→  اِسْتَفْعَلَ
  On compare les lettres arabes du mot avec celles du pattern, une à une.
  - Lettre du pattern ∈ {ف, ع, ل} → position radicale : accepte n'importe quelle lettre du mot
  - Toute autre lettre du pattern → lettre de construction : doit être identique dans le mot
  Les diacritiques (harakât, shadda, sukun…) sont ignorés des DEUX côtés pour la comparaison,
  mais on ne "squelettise" pas autrement — on garde ا و ي آ etc. comme lettres à part entière.

Prétraitements minimaux :
  - ة (ta marbuta) finale supprimée du mot (jamais radicale)
  - آ décomposé en أ + ا (maddah = hamza + alif long, deux positions distinctes)
  - Shadda expand : la consonne précédant une shadda est doublée, puis la shadda est supprimée
  - Toutes variantes hamza → ء (normalisation)
  - Ces mêmes traitements s'appliquent au mot ET au pattern

Sélection des entrées :
  - Source : p.lexical_entry_header (toutes les 29 989 entrées)
  - Skip si data-cas déjà présent → déjà traité par un script 04x_ précédent
  - (les div.emprunts ont leurs p marqués data-cas="04b" par 04b_emprunts.py)

Usage : python3 scripts/_diag_yaml_match.py
"""

from __future__ import annotations
import re, sys
from pathlib import Path
import yaml
from bs4 import BeautifulSoup

ROOT      = Path(__file__).parent.parent
HTML_PATH = ROOT / "docs" / "20260325_DiSBIAC_04.html"
YAML_PATH = ROOT / "les_refs" / "schemas_v2_adapted.yaml"

# Diacritiques purs (supprimés avant comparaison, mais PAS les lettres)
DIACS      = str.maketrans("", "", "\u064B\u064C\u064D\u064E\u064F\u0650\u0651\u0652\u0670\u0640")
TA_MARBUTA = "\u0629"
MADDAH     = "\u0622"   # آ → أ + ا
HAMZAT     = str.maketrans("أإؤئٱ", "ءءءءء")
RADICAL    = set("فعل")
WEAK       = set("اوي")   # lettres suspectes : radicale OU voyelle longue de schème
AR_RE      = re.compile(r"[\u0600-\u06FF]")


def letters(word: str) -> list[str]:
    """
    Retourne la liste des lettres arabes du mot, après :
      1. Décomposition maddah : آ → أ + ا
      2. Expand shadda : consonne doublée, shadda supprimée
      3. Suppression diacritiques (harakât, sukun, tatwil…)
      4. Suppression ta marbuta finale
      5. Normalisation hamza → ء
    Ne conserve que les caractères arabes (U+0600–U+06FF).
    """
    # 1. maddah
    w = word.replace(MADDAH, "أا")
    # 2. expand shadda
    out, i, chars = [], 0, list(w)
    while i < len(chars):
        if i + 1 < len(chars) and chars[i+1] == "\u0651":
            out += [chars[i], chars[i]]
            i += 2
        else:
            out.append(chars[i])
            i += 1
    # 3. supprimer diacritiques
    w = "".join(out).translate(DIACS)
    # 4. ta marbuta finale
    if w.endswith(TA_MARBUTA):
        w = w[:-1]
    # 5. hamza
    w = w.translate(HAMZAT)
    # Garder uniquement les caractères arabes
    return [c for c in w if AR_RE.match(c)]


def collect_patterns(obj, results):
    """Collecte toutes les valeurs de clé 'pattern' contenant de l'arabe."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "pattern" and isinstance(v, str) and AR_RE.search(v):
                results.append(v)
            else:
                collect_patterns(v, results)
    elif isinstance(obj, list):
        for item in obj:
            collect_patterns(item, results)


def try_match(word_letters: list[str], pattern_letters: list[str]) -> list[str] | None:
    """
    Correspondance lettre à lettre.
    p ∈ {ف, ع, ل} → position radicale (R1, R2, R3 dans l'ordre d'apparition).
    Règles sur les lettres suspectes selon la position radicale :

      R1 :
        - ا  → lettre de construction (F5+), jamais radicale ici → match échoue
                (si ا est R1 dans le schème c'est une construction, traité côté pattern)
        - و  → radicale claire → accepté
        - ي  → pas clair → INDÉCIDABLE → None
      R2 :
        - ا  → INDÉCIDABLE (ajwaf possible) → None
        - و  → clair → accepté
        - ي  → clair → accepté
        - ى  → INDÉCIDABLE → None
      R3 :
        - ا  → INDÉCIDABLE → None
        - ى  → INDÉCIDABLE → None
        - و  → clair → accepté
        - ي  → clair → accepté

    Toute autre lettre en position radicale → acceptée.
    Lettre de construction : doit correspondre exactement.
    """
    if len(word_letters) != len(pattern_letters):
        return None

    radicals = []
    r_index = 0   # compteur de positions radicales rencontrées (0=R1, 1=R2, 2=R3…)

    for w, p in zip(word_letters, pattern_letters):
        if p in RADICAL:
            pos = r_index   # 0=R1, 1=R2, 2=R3
            r_index += 1
            if pos == 0:    # R1
                if w == "ا":    return None   # construction, pas radicale
                if w == "ي":    return None   # indécidable
                # و en R1 → radicale claire
            elif pos == 1:  # R2
                if w == "ا":    return None   # indécidable (ajwaf)
                if w == "\u0649": return None  # ى indécidable
            elif pos >= 2:  # R3+
                if w == "ا":    return None   # indécidable
                if w == "\u0649": return None  # ى indécidable
            radicals.append(w)
        elif p != w:
            return None

    return radicals if radicals else None


SQRT = "√"

def load_entries(path: Path, n: int = 0) -> list[dict]:
    """
    Extrait les entrées lexicales à traiter :
      - source : p.lexical_entry_header (toutes, 29 989 au total)
      - skip si data-cas déjà présent (déjà traité par un script 04x_)
    n=0 → toutes les entrées ; n>0 → les n premières.
    """
    soup = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
    entries = []
    for p in soup.find_all("p", class_="lexical_entry_header"):
        # Skip : déjà traité par un script 04x_
        if p.get("data-cas") is not None:
            continue
        strong = p.find("strong")
        if not strong: continue
        strong_text = strong.get_text("")
        m = re.search(r"[\u0600-\u06FF][\u0600-\u06FF\u064B-\u065F]*", strong_text)
        if not m: continue
        div = p.find_parent("div", class_="lexical_entry")
        entries.append({
            "id":     div.get("id", "") if div else "",
            "arabic": m.group(0),
        })
        if n and len(entries) >= n:
            break
    return entries


def main():
    # Charger et dédupliquer les patterns
    yaml_data = yaml.safe_load(YAML_PATH.read_text(encoding="utf-8"))
    raw: list[str] = []
    collect_patterns(yaml_data, raw)
    seen, patterns = set(), []
    for p in raw:
        if p not in seen:
            seen.add(p); patterns.append(p)
    print(f"{len(patterns)} patterns uniques.", file=sys.stderr)

    # Précalculer les lettres de chaque pattern
    pat_letters = [(p, letters(p)) for p in patterns]

    # Charger toutes les entrées sans racine
    entries = load_entries(HTML_PATH)
    print(f"{len(entries)} entrées sans racine à traiter.", file=sys.stderr)

    # Affichage
    print(f"{'ID':<22} {'Arabe':<20} {'Lettres mot':<18} {'Schème':<25} Racine")
    print("-" * 95)

    n_matched   = 0
    n_ambiguous = 0
    n_no_match  = 0

    for e in entries:
        word   = e["arabic"]
        w_lett = letters(word)
        w_str  = "".join(w_lett)

        hits = []
        for pattern, p_lett in pat_letters:
            radicals = try_match(w_lett, p_lett)
            if radicals is not None:
                hits.append((pattern, "".join(radicals)))

        if len(hits) == 1:
            n_matched += 1
            pattern, root = hits[0]
            print(f"{e['id']:<22} {word:<20} {w_str:<18} {pattern:<25} {root}")
        elif len(hits) > 1:
            n_ambiguous += 1
            for pattern, root in hits[:2]:
                print(f"{e['id']:<22} {word:<20} {w_str:<18} {pattern:<25} {root}  [AMBIG]")
        else:
            n_no_match += 1
            print(f"{e['id']:<22} {word:<20} {w_str:<18} — aucun match —")

    total = len(entries)
    print(f"\n{'='*95}")
    print(f"Total entrées sans racine : {total}")
    print(f"  match unique    : {n_matched}  ({100*n_matched/total:.1f}%)")
    print(f"  ambigu (≥2)     : {n_ambiguous}  ({100*n_ambiguous/total:.1f}%)")
    print(f"  aucun match     : {n_no_match}  ({100*n_no_match/total:.1f}%)")

if __name__ == "__main__":
    main()
