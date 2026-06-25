"""
02e_absorb_sup.py — Absorption des <sup><strong>…</strong></sup> dans le <strong> précédent.

Après 02c, les exposants lexicaux se présentent sous la forme :
  <strong>AR TR</strong><sup><strong>in</strong></sup>
  <strong>AR TR</strong><sup><strong>a</strong><strong>n</strong></sup>

Ce module les transforme en :
  <strong>AR TR<sup>in</sup></strong>
  <strong>AR TR<sup>an</sup></strong>

Condition de déclenchement (les trois doivent être vraies) :
  1. Le <sup> est directement adjacent au <strong> précédent (inter vide).
  2. Tous les enfants du <sup> sont des <strong> (pas de <a>, pas de texte nu).
  3. Le nœud immédiatement précédent dans le <p> est un <strong>.

Action :
  - Unwrap chaque <strong> enfant du <sup> (leur contenu reste dans le <sup>).
  - Déplacer le <sup> (maintenant sans <strong> internes) dans le <strong> précédent.

Ce qui N'est PAS touché :
  - <sup><a …> (notes de bas de page)
  - <sup> séparé du <strong> par du texte
  - <sup> dont certains enfants ne sont pas des <strong>

Utilisable :
  - comme module importé : absorb_sup(soup, log) → int
  - en autonome avec --csv pour le diagnostic
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from bs4 import BeautifulSoup, Tag
from bs4.element import NavigableString

ROOT     = Path(__file__).parent.parent
HTML_IN  = ROOT / "docs" / "20260318_DiSBIAC_02d.html"
HTML_OUT = ROOT / "docs" / "20260318_DiSBIAC_02e.html"
CSV_OUT  = ROOT / "travail" / "02e_absorb_sup.csv"


def absorb_sup(soup: BeautifulSoup, log: list[dict] | None = None) -> int:
    """
    Absorbe les <sup><strong>…</strong></sup> dans le <strong> précédent.
    Retourne le nombre d'absorptions effectuées.
    """
    count = 0

    for p in soup.find_all('p'):
        ch = list(p.children)
        for i, node in enumerate(ch):
            if not (isinstance(node, Tag) and node.name == 'sup'):
                continue

            # Remonter vers le <strong> précédent : seul un inter vide est accepté
            j = i - 1
            prev_strong = None
            while j >= 0:
                c = ch[j]
                if isinstance(c, NavigableString):
                    # Un NavigableString non vide bloque
                    if str(c).strip():
                        break
                    j -= 1
                elif isinstance(c, Tag) and c.name == 'strong':
                    prev_strong = c
                    break
                else:
                    break

            if prev_strong is None:
                continue

            # Tous les enfants du <sup> doivent être des <strong>
            sup_children: list[Tag] = list(node.children)  # type: ignore[assignment]
            if not sup_children:
                continue
            if not all(isinstance(c, Tag) and c.name == 'strong' for c in sup_children):
                continue

            before_strong = str(prev_strong)[:120] if log is not None else ''
            before_sup    = str(node)[:80]          if log is not None else ''

            # Unwrap chaque <strong> dans le <sup>
            for strong_in_sup in sup_children:
                strong_in_sup.unwrap()

            # Déplacer le <sup> dans le <strong> précédent
            prev_strong.append(node.extract())
            count += 1

            if log is not None:
                log.append({
                    'n':            len(log) + 1,
                    'p_id':         p.get_text('')[:60].strip(),
                    'strong_avant': before_strong,
                    'sup_avant':    before_sup,
                    'strong_apres': str(prev_strong)[:120],
                })

    return count


# ── CLI autonome ──────────────────────────────────────────────────────────────

def main(argv=None):
    parser = argparse.ArgumentParser(
        description='02e — Absorbe les <sup><strong>…</strong></sup> dans le <strong> précédent.')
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
    n = absorb_sup(soup, log=log if args.csv else None)
    print(f'Absorptions effectuées : {n}')

    if args.csv:
        CSV_OUT.parent.mkdir(parents=True, exist_ok=True)
        with open(CSV_OUT, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f,
                fieldnames=['n', 'p_id', 'strong_avant', 'sup_avant', 'strong_apres'])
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
