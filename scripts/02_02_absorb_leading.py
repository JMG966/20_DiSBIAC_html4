"""
02b_absorb_leading.py — Absorption du texte de tête dans le premier <strong>.

Contexte
--------
Dans le HTML produit par Pandoc, certains paragraphes d'en-tête d'entrée
commencent par du texte nu contenant de l'arabe et/ou le signe radical √,
immédiatement suivi du premier <strong> :

    أمر √'<strong>mr – …</strong>

Pandoc n'a pas enveloppé ce texte initial en gras parce que les spans ODT
correspondants (« أمر » et « √' ») avaient des styles différents du span
suivant (« mr »), bien qu'ils forment une unité typographique continue.

Ce module absorbe ce texte dans le premier <strong>, sans toucher au reste
du paragraphe. 02c et 02d, exécutés après, gèrent la suite (enveloppement
de l'arabe nu mid-paragraphe et fusions de <strong> adjacents).

Algorithme
----------
Pour chaque <p> :
  1. Trouver le premier <strong> enfant direct.
  2. Collecter tous les nœuds qui le précèdent (texte et balises inline).
  3. Si le texte cumulé contient au moins un caractère arabe (U+0600–U+06FF)
     ou le signe √ (U+221A) → déplacer ces nœuds en tête du <strong>.
  4. Sinon → ne rien faire (paragraphe de corps français, note, etc.).

Ce qui N'est PAS touché
-----------------------
  - Les paragraphes sans <strong>.
  - Les paragraphes dont le texte initial est purement latin/français
    (corps de définition, notes bibliographiques, titres de section, etc.).
  - Le texte situé après le premier <strong> (traité par 02b et 02c).

Placement dans le pipeline : après 02a (flatten), avant 02c (wrap arabic).

I/O
---
    IN  : docs/20260325_DiSBIAC_pandoc_flattened.html
    OUT : docs/20260325_DiSBIAC_02d.html
    CSV : travail/02b_absorb_leading.csv  (avec --csv)

Modes d'utilisation :
    - module importé  : absorb_leading(soup, log) → int
    - script autonome : python 02b_absorb_leading.py [--csv]
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

from bs4 import BeautifulSoup, Tag
from bs4.element import NavigableString

ROOT     = Path(__file__).parent.parent
HTML_IN  = ROOT / "docs" / "20260325_DiSBIAC_pandoc_flattened.html"
HTML_OUT = ROOT / "docs" / "20260325_DiSBIAC_02b.html"
CSV_OUT  = ROOT / "travail" / "02b_absorb_leading.csv"

# ── Constantes ────────────────────────────────────────────────────────────────

# Caractère arabe (blocs Unicode : arabe de base, supplément, étendu-A)
_ARABIC = re.compile(r'[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]')

# Signe racine
_SQRT = '\u221A'


def _node_text(node) -> str:
    """Retourne le texte brut d'un nœud (NavigableString ou Tag)."""
    if isinstance(node, NavigableString):
        return str(node)
    return node.get_text('')


def absorb_leading(soup: BeautifulSoup,
                   log: list[dict] | None = None) -> int:
    """
    Absorbe le texte précédant le premier <strong> dans chaque <p> dont
    ce texte contient de l'arabe ou le signe √.

    log : si fourni, une ligne de diagnostic est ajoutée par absorption.
    Retourne le nombre de paragraphes traités.
    """
    count = 0

    for p in soup.find_all('p'):

        # ── Premier <strong> enfant direct ────────────────────────────────
        first_strong = None
        for child in p.children:
            if isinstance(child, Tag) and child.name == 'strong':
                first_strong = child
                break

        if first_strong is None:
            continue

        # ── Nœuds précédant ce <strong> ───────────────────────────────────
        leading: list = []
        for child in list(p.children):
            if child is first_strong:
                break
            leading.append(child)

        if not leading:
            continue

        # ── Critère d'activation : arabe ou √ dans le texte initial ───────
        combined = ''.join(_node_text(n) for n in leading)
        if not (_ARABIC.search(combined) or _SQRT in combined):
            continue

        # ── Déplacement en tête du <strong> ───────────────────────────────
        # Opération par référence : extract() puis insert(0) en ordre inverse
        # afin de conserver l'ordre des nœuds.
        before = str(first_strong)[:120] if log is not None else ''

        for node in leading:
            node.extract()

        for node in reversed(leading):
            first_strong.insert(0, node)

        count += 1

        if log is not None:
            log.append({
                'n'            : len(log) + 1,
                'leading_text' : combined[:80].strip(),
                'strong_avant' : before,
                'strong_après' : str(first_strong)[:120],
            })

    return count


# ── CLI autonome ──────────────────────────────────────────────────────────────

def main(argv=None):
    parser = argparse.ArgumentParser(
        description='02d — Absorbe le texte arabe/√ de tête dans le premier <strong>.')
    parser.add_argument('--input',  default=str(HTML_IN),
                        help=f'HTML source (défaut : {HTML_IN.name})')
    parser.add_argument('--output', default=str(HTML_OUT),
                        help=f'HTML sortie (défaut : {HTML_OUT.name})')
    parser.add_argument('--csv', action='store_true',
                        help='Produit le CSV diagnostic dans travail/')
    args = parser.parse_args(argv)

    src = Path(args.input)
    if not src.exists():
        print(f'Fichier introuvable : {src}', file=sys.stderr)
        return 1

    print(f'Lecture : {src}')
    soup = BeautifulSoup(src.read_text(encoding='utf-8'), 'html.parser')

    log: list[dict] = []
    n = absorb_leading(soup, log=log if args.csv else None)
    print(f'Absorptions effectuées : {n}')

    if args.csv and log:
        CSV_OUT.parent.mkdir(parents=True, exist_ok=True)
        with open(CSV_OUT, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=[
                'n', 'leading_text', 'strong_avant', 'strong_après'])
            w.writeheader()
            w.writerows(log)
        print(f'CSV diagnostic : {CSV_OUT}  ({len(log)} lignes)')

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(str(soup), encoding='utf-8')
    print(f'Sortie : {out}')

    return 0


if __name__ == '__main__':
    raise SystemExit(main())
