#!/usr/bin/env python3
"""
06_add_racines.py — Insère √racine dans le premier <strong> de chaque entrée lexicale.

Lit   : travail/add_racines.csv  (colonnes: entry_id, ar_word, translitt, racine, source)
Modifie : docs/20260325_DiSBIAC_04_plus.html  (en place)

Résultat :
  <strong>شية šiyaẗ</strong>  →  <strong>شية šiyaẗ √šwy</strong>

Idempotent : les entrées déjà traitées (contenant déjà √racine) sont ignorées.
Lancé manuellement, indépendant du pipeline.
"""

import csv
import re
from pathlib import Path

ROOT    = Path(__file__).parent.parent
CSV_IN  = ROOT / "travail" / "add_racines.csv"

def _latest_04_plus() -> Path:
    candidates = sorted((ROOT / 'docs').glob('*_04_plus.html'), key=lambda p: p.stat().st_mtime)
    if not candidates:
        # fallback sur *_04.html
        candidates = sorted((ROOT / 'docs').glob('*_04.html'), key=lambda p: p.stat().st_mtime)
    if not candidates:
        raise FileNotFoundError('Aucun fichier *_04*.html trouvé dans docs/')
    return candidates[-1]

HTML_IN = _latest_04_plus()


def load_racines(path: Path) -> dict[str, str]:
    """Retourne {entry_id: racine} en ignorant les lignes sans racine."""
    racines = {}
    with open(path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            eid = row["entry_id"].strip()
            rac = row["racine"].strip()
            if eid and rac:
                racines[eid] = rac
    return racines


def main() -> None:
    racines = load_racines(CSV_IN)
    if not racines:
        print("Aucune racine à insérer (colonne 'racine' vide ou CSV absent).")
        return

    print(f"{len(racines)} entrée(s) à traiter.")

    lines = HTML_IN.read_text(encoding="utf-8").splitlines(keepends=True)

    modified  = 0
    skipped   = 0
    not_found = []

    i = 0
    while i < len(lines):
        line = lines[i]

        # Y a-t-il un entry_id connu sur cette ligne ?
        m = re.search(r'id="([^"]+)"', line)
        if m and m.group(1) in racines:
            eid    = m.group(1)
            racine = racines[eid]
            j      = i + 1  # ligne suivante = p.lexical_entry_header

            if j < len(lines):
                # Déjà traité ? Chercher dans les 5 lignes suivantes
                context = ''.join(lines[j:j+5])
                if f"√{racine}" in context:
                    skipped += 1
                    i += 1
                    continue

                # Trouver les lignes qui forment le premier <strong>…</strong>
                # (peut s'étaler sur plusieurs lignes)
                strong_start = None
                for k in range(j, min(j + 5, len(lines))):
                    if '<strong>' in lines[k]:
                        strong_start = k
                        break

                if strong_start is None:
                    not_found.append(eid)
                    print(f"  ✗ {eid}  : <strong> introuvable")
                    i += 1
                    continue

                # Fusionner les lignes jusqu'à </strong>
                strong_end = strong_start
                for k in range(strong_start, min(strong_start + 10, len(lines))):
                    if '</strong>' in lines[k]:
                        strong_end = k
                        break

                # Reconstruire le bloc, appliquer la substitution, ré-éclater
                bloc = ''.join(lines[strong_start:strong_end + 1])

                def _insert(mo: re.Match) -> str:
                    content = mo.group(2).rstrip()
                    return f"{mo.group(1)}{content} √{racine}{mo.group(3)}"

                new_bloc = re.sub(
                    r'(<strong>)(.*?)(</strong>)',
                    _insert,
                    bloc,
                    count=1,
                    flags=re.DOTALL
                )

                if new_bloc != bloc:
                    # Ré-éclater en lignes et remplacer
                    new_lines = new_bloc.splitlines(keepends=True)
                    lines[strong_start:strong_end + 1] = new_lines
                    modified += 1
                    print(f"  ✓ {eid}  →  √{racine}")
                else:
                    not_found.append(eid)
                    print(f"  ✗ {eid}  : substitution échouée")

        i += 1

    HTML_IN.write_text("".join(lines), encoding="utf-8")

    print(f"\nRésultat : {modified} insertion(s), {skipped} déjà traitée(s), "
          f"{len(not_found)} non trouvée(s).")
    if not_found:
        print("Non trouvées :", not_found)


if __name__ == "__main__":
    main()
