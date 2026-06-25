"""
02d_merge_strongs.py — Fusion des <strong> adjacents appartenant au même groupe lexical.

Après 02a + 02b, chaque mot arabe et chaque translittération est dans son
propre <strong>. Ce module fusionne les <strong> adjacents qui forment un
seul groupe lexical.

Règle de fusion :
  Deux <strong> s1 et s2 sont fusionnés si le texte entre eux (inter) ne
  contient QUE des séparateurs : espace, virgule, point-virgule, deux-points,
  point, tiret, tiret cadratin, tiret cadratin long.
  Les nœuds inter et le contenu de s2 sont déplacés tels quels dans s1.
  Le contenu original (y compris espaces multiples) est conservé.

Ce qui BLOQUE la fusion :
  Tout caractère qui n'est pas un séparateur dans l'inter-texte : lettre
  latine ou étendue (= texte français) → fin du groupe lexical.

Itération :
  La fusion est répétée par <p> jusqu'à stabilisation car une fusion peut
  en révéler une autre (A + B + C → (A+B) + C).

Exemples :
  <strong>كلمة</strong> <strong>kalima</strong>       → <strong>كلمة kalima</strong>
  <strong>كلمة</strong>, <strong>kalima</strong>      → <strong>كلمة, kalima</strong>
  <strong>كلمة</strong><strong>kalima</strong>         → <strong>كلمةkalima</strong>  (inter vide : pas d'espace ajouté)

Utilisable :
  - comme module importé : merge_adjacent_strongs(p, soup, log) → int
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

from _02_utils import AR, get_text, clean

ROOT    = Path(__file__).parent.parent
HTML_IN  = ROOT / "docs" / "20260318_DiSBIAC_02c.html"
HTML_OUT = ROOT / "docs" / "20260318_DiSBIAC_02d.html"
CSV_OUT = ROOT / "travail" / "02d_merge_strongs.csv"

# Séparateurs autorisés dans l'inter-texte : espaces + ponctuation légère + √
# Un inter qui contient autre chose (lettre) bloque la fusion.
_SEPARATORS_ONLY = re.compile(r'^[\s,;:.\-\u2013\u2014\u221a]*$')

def _collect_inter(s1: Tag, s2: Tag) -> list:
    """Retourne la liste des nœuds entre s1 et s2 (frères directs)."""
    inter = []
    node = s1.next_sibling
    while node is not None and node is not s2:
        inter.append(node)
        node = node.next_sibling
    return inter


def _merge(s1: Tag, inter: list, s2: Tag) -> None:
    """
    Fusionne s2 dans s1 :
    - Déplace les nœuds inter (séparateurs) dans s1 tels quels
    - Déplace le contenu de s2 dans s1 tel quel
    - Supprime s2
    Aucune manipulation du contenu : les espaces sont préservés.
    """
    for node in inter:
        s1.append(node.extract())
    for child in list(s2.children):
        s1.append(child.extract())
    s2.decompose()


def merge_adjacent_strongs(p: Tag, soup: BeautifulSoup,
                           log: list[dict] | None = None) -> int:
    """
    Fusionne les <strong> adjacents dans un <p> jusqu'à stabilisation.
    Retourne le nombre de fusions effectuées.
    """
    count = 0
    changed = True

    while changed:
        changed = False
        # Snapshot des enfants directs du <p>
        children = list(p.children)
        strongs = [c for c in children if isinstance(c, Tag) and c.name == 'strong']

        for idx in range(len(strongs) - 1):
            s1 = strongs[idx]
            s2 = strongs[idx + 1]

            inter = _collect_inter(s1, s2)
            inter_text = ''.join(get_text(n) for n in inter)

            # Vérifier que l'inter ne contient que des séparateurs,
            # ou qu'il est de longueur exactement 1 (ex. ʾ isolé)
            if not _SEPARATORS_ONLY.match(inter_text) and len(inter_text) != 1:
                continue  # texte français ou autre → fin de groupe

            # Vérifier que s2 est bien un frère direct (pas séparé par un <p> ou autre bloc)
            # (garanti par le fait que inter ne contient pas de balises bloc)
            has_block = any(isinstance(n, Tag) and n.name in
                            ('p', 'div', 'h1', 'h2', 'h3', 'h4', 'ul', 'ol', 'li', 'table')
                            for n in inter)
            if has_block:
                continue

            before_s1 = str(s1)[:120] if log is not None else ''
            before_s2 = str(s2)[:80]  if log is not None else ''

            _merge(s1, inter, s2)
            count += 1
            changed = True

            if log is not None:
                log.append({
                    'n': len(log) + 1,
                    'p_id': p.get_text('')[:60].strip(),
                    's1_avant': before_s1,
                    'inter': inter_text[:40],
                    's2_avant': before_s2,
                    's1_apres': str(s1)[:120],
                })
            break  # reprendre depuis le début de ce <p>

    return count


# ── CLI autonome ──────────────────────────────────────────────────────────────

def main(argv=None):
    parser = argparse.ArgumentParser(
        description='02c — Fusionne les <strong> adjacents du même groupe lexical.')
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
    total = 0
    for p in soup.find_all('p'):
        total += merge_adjacent_strongs(p, soup, log=log if args.csv else None)

    print(f'Fusions effectuées : {total}')

    if args.csv:
        CSV_OUT.parent.mkdir(parents=True, exist_ok=True)
        with open(CSV_OUT, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f,
                fieldnames=['n', 'p_id', 's1_avant', 'inter', 's2_avant', 's1_apres'])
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
