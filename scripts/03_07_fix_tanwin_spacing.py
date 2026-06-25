#!/usr/bin/env python3
"""
03g_fix_tanwin_spacing.py
==========================

Fusionne le tanwīn espacé dans les translittérations des <strong>.

L'auteur a parfois tapé le tanwīn comme deux tokens séparés :
    « ṯat a n »  →  « ṯatan »   (tanwīn fatha)
    « bad i n »  →  « badin »   (tanwīn kasra)
    « bad u n »  →  « badun »   (tanwīn damma)

Règle : \b(a|i|u) (n)\b  →  \1\2
Appliquée uniquement dans les <strong> contenant de l'arabe.

I/O
---
    IN  : docs/20260318_DiSBIAC_03f.html
    OUT : docs/20260318_DiSBIAC_03g.html
    CSV : travail/03g_fix_tanwin_spacing.csv
"""

import csv
import re
from pathlib import Path
from bs4 import BeautifulSoup, Tag
from bs4.element import NavigableString

HTML_IN  = Path('docs/20260318_DiSBIAC_03f.html')
HTML_OUT = Path('docs/20260318_DiSBIAC_03g.html')
CSV_OUT  = Path('travail/03g_fix_tanwin_spacing.csv')

_ARABIC_RE = re.compile(r'[\u0600-\u06FF]')
_TANWIN_RE = re.compile(r'\b(a|i|u) (n)\b')


def build_entry_index(soup: BeautifulSoup) -> dict:
    body = soup.find('body') or soup
    index = {}
    for child in body.children:
        if not isinstance(child, Tag):
            continue
        strong = child.find('strong')
        entry_txt = (
            strong.get_text(separator=' ', strip=True)
            if strong
            else child.get_text(separator=' ', strip=True)[:60]
        )
        index[id(child)] = entry_txt
    return index


def get_toplevel_ancestor(node, body) -> Tag:
    ancestor = node
    while ancestor.parent and ancestor.parent is not body:
        ancestor = ancestor.parent
    return ancestor


def fix_tanwin_spacing(soup: BeautifulSoup) -> list[dict]:
    """Corrige le tanwīn espacé dans les <strong> contenant de l'arabe."""
    records = []
    body = soup.find('body') or soup
    entry_index = build_entry_index(soup)

    for strong in soup.find_all('strong'):
        if not _ARABIC_RE.search(strong.get_text()):
            continue

        ancestor = get_toplevel_ancestor(strong, body)
        entree = entry_index.get(id(ancestor), '(non trouvé)')

        for node in list(strong.find_all(string=True)):
            original = str(node)
            fixed = _TANWIN_RE.sub(r'\1\2', original)
            if fixed != original:
                records.append({
                    'entree_lexicale': entree,
                    'avant'          : original,
                    'après'          : fixed,
                })
                node.replace_with(NavigableString(fixed))

    return records


def main():
    import sys
    import os
    root = Path(__file__).resolve().parent.parent
    os.chdir(root)

    if not HTML_IN.exists():
        print(f'Fichier introuvable : {HTML_IN}', file=sys.stderr)
        return 1

    soup = BeautifulSoup(HTML_IN.read_text(encoding='utf-8'), 'html.parser')
    records = fix_tanwin_spacing(soup)

    HTML_OUT.write_text(str(soup), encoding='utf-8')

    CSV_OUT.parent.mkdir(parents=True, exist_ok=True)
    with CSV_OUT.open('w', newline='', encoding='utf-8') as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=['entree_lexicale', 'avant', 'après'],
            quoting=csv.QUOTE_ALL,
        )
        writer.writeheader()
        writer.writerows(records)

    print(f'03g | fix_tanwin_spacing : {len(records)} correction(s)')
    print(f'  → {HTML_OUT}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
