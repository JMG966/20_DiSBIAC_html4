"""
02a_flatten_nested_strong.py — Dénidification des <strong> imbriqués.

Pandoc produit parfois des <strong> contenant d'autres <strong>.
Puisque le <strong> externe signifie déjà « tout ce qui est à l'intérieur
est en gras », les <strong> internes sont redondants et doivent être dissous.

Algorithme :
  1. Trouver tout <strong> contenant au moins un <strong> descendant.
  2. Dissoudre (unwrap) chaque <strong> interne : son texte reste en place,
     la balise disparaît.
  3. Normaliser les espaces multiples dans le <strong> externe résultant.

Exemples :
  Avant : <strong><strong>بري</strong><strong> </strong>√<strong>bry</strong>برى</strong>
  Après : <strong>بري √ bry برى</strong>

  Avant : <strong>أوارجة 'awāri<strong>ǧ</strong>aẗ</strong>
  Après : <strong>أوارجة 'awāriǧaẗ</strong>

Utilisable :
  - comme module importé : flatten_nested_strong(soup, log) → int
  - en autonome avec --csv pour le diagnostic
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

from bs4 import BeautifulSoup, Tag
from bs4.element import NavigableString

ROOT    = Path(__file__).parent.parent
HTML_IN  = ROOT / "docs" / "20260318_DiSBIAC_pandoc_flattened.html"
HTML_OUT = ROOT / "docs" / "20260318_DiSBIAC_02a.html"
CSV_OUT = ROOT / "travail" / "02a_flatten_nested_strong.csv"

# Espaces multiples → un seul espace
_MULTI_SPACE = re.compile(r' {2,}')


def _normalize_spaces_in_strong(strong: Tag) -> None:
    """Réduit les espaces multiples dans les nœuds texte directs d'un <strong>."""
    for child in strong.children:
        if isinstance(child, NavigableString):
            normalized = _MULTI_SPACE.sub(' ', str(child))
            if normalized != str(child):
                child.replace_with(NavigableString(normalized))


def flatten_nested_strong(soup: BeautifulSoup,
                          log: list[dict] | None = None) -> int:
    """
    Dissout tous les <strong> imbriqués dans un <strong>.
    Retourne le nombre de <strong> externes traités (ayant eu des internes).
    """
    count = 0

    # Snapshot avant itération (find_all retourne une liste figée)
    for outer in list(soup.find_all('strong')):
        # Ignorer les nœuds déjà détachés du DOM par une itération précédente
        if outer.parent is None:
            continue
        inner_strongs = outer.find_all('strong')
        if not inner_strongs:
            continue

        before_html = str(outer) if log is not None else ''

        # Dissoudre chaque <strong> interne (ordre document = extérieur d'abord,
        # ce qui est correct : unwrap() remonte les enfants au niveau du parent)
        for inner in inner_strongs:
            inner.unwrap()

        # Normaliser les espaces multiples résultants
        _normalize_spaces_in_strong(outer)

        count += 1

        if log is not None:
            p = outer.find_parent('p')
            p_id = p.get_text('')[:60].strip() if p else ''
            log.append({
                'n': count,
                'n_inner': len(inner_strongs),
                'avant': before_html[:200],
                'apres': str(outer)[:200],
                'p_id': p_id,
            })

    return count


# ── CLI autonome ──────────────────────────────────────────────────────────────

def main(argv=None):
    parser = argparse.ArgumentParser(
        description='02a — Dissout les <strong> imbriqués dans un <strong>.')
    parser.add_argument('--input', default=str(HTML_IN),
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
    n = flatten_nested_strong(soup, log=log if args.csv else None)
    print(f'<strong> externes traités (avec internes dissous) : {n}')

    if args.csv:
        CSV_OUT.parent.mkdir(parents=True, exist_ok=True)
        with open(CSV_OUT, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=['n', 'n_inner', 'avant', 'apres', 'p_id'])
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
