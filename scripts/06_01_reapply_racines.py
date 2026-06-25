#!/usr/bin/env python3
"""
06b_reapply_racines.py — Réapplication automatique des racines connues après
                          une nouvelle version du DiSBIAC.

Contexte :
  Quand un nouvel ODT est fourni et repasse dans le pipeline, le residuel.csv
  est recalculé. Ce script retrouve automatiquement les racines déjà assignées
  (conservées dans les _*.csv archivés) et peuple add_racines.csv pour que
  06_add_racines.py puisse les réinsérer dans le nouvel HTML.

Sources de racines :
  Tous les fichiers travail/_*.csv (convention : préfixe _ = traité).
  Colonnes requises minimum : entry_id, ar_word, translitt, racine.

Stratégie de correspondance (par priorité) :
  1. entry_id exact
  2. Fallback : (ar_word, translitt) si l'entry_id a changé entre deux versions

Sortie :
  travail/add_racines.csv  — entrées à traiter, prêtes pour 06_add_racines.py
  (les entrées déjà présentes dans add_racines.csv ne sont pas dupliquées)

Rapport :
  - N correspondances par entry_id
  - N correspondances par fallback (ar_word + translitt) → entry_id modifié
  - Entrées des archives sans correspondance dans le résiduel actuel
    (entrées résolues par le pipeline ou disparues de l'ODT)
"""

import csv
import glob
from pathlib import Path

ROOT      = Path(__file__).parent.parent
TRAVAIL   = ROOT / "travail"
RESIDUEL  = TRAVAIL / "residuel.csv"
ADD       = TRAVAIL / "add_racines.csv"
ADD_COLS  = ["entry_id", "ar_word", "translitt", "racine", "source"]


# ── 1. Charger toutes les archives _*.csv ────────────────────────────────────

def load_archives() -> tuple[dict, dict]:
    """
    Retourne :
      by_id    : {entry_id  → {entry_id, ar_word, translitt, racine, source}}
      by_word  : {(ar_word, translitt) → même dict}
    """
    by_id   = {}
    by_word = {}

    patterns = sorted(TRAVAIL.glob("_*.csv"))
    if not patterns:
        print("Aucun fichier archive _*.csv trouvé dans travail/")
        return by_id, by_word

    for path in patterns:
        try:
            with open(path, encoding="utf-8") as f:
                reader = csv.DictReader(f)
                if not all(c in (reader.fieldnames or [])
                           for c in ("entry_id", "ar_word", "racine")):
                    print(f"  ⚠ {path.name} ignoré (colonnes manquantes)")
                    continue
                n = 0
                for row in reader:
                    eid   = row.get("entry_id", "").strip()
                    rac   = row.get("racine",   "").strip()
                    ar    = row.get("ar_word",  "").strip()
                    tr    = row.get("translitt","").strip()
                    src   = row.get("source",   "").strip()
                    if not (eid and rac):
                        continue
                    rec = {"entry_id": eid, "ar_word": ar,
                           "translitt": tr, "racine": rac, "source": src}
                    by_id[eid]        = rec
                    by_word[(ar, tr)] = rec
                    n += 1
                print(f"  {path.name} : {n} entrée(s) chargée(s)")
        except Exception as e:
            print(f"  ✗ {path.name} : erreur — {e}")

    print(f"  → Total archives : {len(by_id)} entrées uniques\n")
    return by_id, by_word


# ── 2. Charger le résiduel actuel ────────────────────────────────────────────

def load_residuel() -> list[dict]:
    with open(RESIDUEL, encoding="utf-8") as f:
        return list(csv.DictReader(f))


# ── 3. Charger add_racines.csv existant (pour éviter les doublons) ───────────

def load_existing_add() -> set[str]:
    """Retourne l'ensemble des entry_id déjà dans add_racines.csv."""
    existing = set()
    if not ADD.exists():
        return existing
    with open(ADD, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            eid = row.get("entry_id", "").strip()
            if eid:
                existing.add(eid)
    return existing


# ── 4. Main ──────────────────────────────────────────────────────────────────

def main() -> None:
    print("=== 06b_reapply_racines.py ===\n")

    print("Chargement des archives :")
    by_id, by_word = load_archives()
    if not by_id:
        print("Rien à faire.")
        return

    residuel = load_residuel()
    print(f"Résiduel actuel : {len(residuel)} entrées")

    existing_add = load_existing_add()
    print(f"add_racines.csv : {len(existing_add)} entrée(s) déjà présente(s)\n")

    matched_id       = []   # correspondance directe par entry_id
    matched_fallback = []   # correspondance par (ar_word, translitt)
    unmatched        = []   # dans résiduel mais pas dans archives

    for row in residuel:
        eid = row["entry_id"].strip()
        ar  = row["ar_word"].strip()
        tr  = row.get("translitt", "").strip()

        if eid in existing_add:
            continue   # déjà dans add_racines, pas besoin de retraiter

        if eid in by_id:
            matched_id.append({**by_id[eid], "entry_id": eid})
        elif (ar, tr) in by_word:
            archive = by_word[(ar, tr)]
            old_id  = archive["entry_id"]
            rec     = {**archive, "entry_id": eid,
                       "source": f"[id changé: {old_id}] " + archive["source"]}
            matched_fallback.append(rec)
        else:
            unmatched.append(eid)

    # Écrire dans add_racines.csv (append)
    to_write = matched_id + matched_fallback
    if to_write:
        file_exists = ADD.exists()
        has_header  = file_exists and ADD.stat().st_size > 0
        with open(ADD, "a", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=ADD_COLS,
                                    extrasaction="ignore")
            if not has_header:
                writer.writeheader()
            writer.writerows(to_write)

    # ── Rapport ──────────────────────────────────────────────────────────────
    print(f"Correspondances par entry_id     : {len(matched_id)}")
    print(f"Correspondances par fallback      : {len(matched_fallback)}")
    if matched_fallback:
        print("  (entry_id modifiés entre deux versions :)")
        for r in matched_fallback:
            print(f"    {r['entry_id']}  ←  {r['ar_word']}  √{r['racine']}")

    print(f"\nNon trouvées dans archives        : {len(unmatched)}")
    print(f"  (entrées nouvelles ou résolues par le pipeline)")

    # Archives dont l'entry_id n'apparaît plus dans le résiduel
    residuel_ids = {r["entry_id"] for r in residuel}
    disparus = [eid for eid in by_id if eid not in residuel_ids]
    print(f"\nArchives sans correspondance résiduel : {len(disparus)}")
    print("  (résolues par le pipeline, dans d'autres CSV, ou disparues de l'ODT)")

    print(f"\n→ {len(to_write)} entrée(s) ajoutée(s) dans add_racines.csv")
    print("  Lancez ensuite : python3 scripts/06_add_racines.py")


if __name__ == "__main__":
    main()
