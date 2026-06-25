#!/usr/bin/env python3
"""
03f_normalize_apostrophes_outside.py
=====================================

Normalise les apostrophes dans le texte HORS <strong> → U+2019.

Le texte français hors <strong> peut contenir diverses formes d'apostrophe
selon la provenance du fichier source (ODT, saisie clavier, copier-coller).
Toutes sont ramenées à U+2019 RIGHT SINGLE QUOTATION MARK.

Sources → U+2019 ' :
    U+0027  '  ASCII apostrophe
    U+2018  '  LEFT SINGLE QUOTATION MARK
    U+02BC  ʼ  MODIFIER LETTER APOSTROPHE
    U+02BE  ʾ  MODIFIER LETTER RIGHT HALF RING  (hamza égaré hors <strong>)
    U+02BF  ʿ  MODIFIER LETTER LEFT HALF RING   (ayin égaré hors <strong>)

Seuls les nœuds texte NON descendants de <strong> sont modifiés.

I/O
---
    IN  : docs/20260318_DiSBIAC_03e.html
    OUT : docs/20260318_DiSBIAC_03f.html
    CSV : travail/03f_normalize_apostrophes_outside.csv
"""

import csv
from pathlib import Path
from bs4 import BeautifulSoup, Tag
from bs4.element import NavigableString

HTML_IN  = Path('docs/20260318_DiSBIAC_03e.html')
HTML_OUT = Path('docs/20260318_DiSBIAC_03f.html')
CSV_OUT  = Path('travail/03f_normalize_apostrophes_outside.csv')

SOURCES = (
    '\u0027',   # '  ASCII apostrophe
    '\u2018',   # '  LEFT SINGLE QUOTATION MARK
    '\u02BC',   # ʼ  MODIFIER LETTER APOSTROPHE
    '\u02BE',   # ʾ  hamza DIN (égaré hors <strong>)
    '\u02BF',   # ʿ  ayin DIN  (égaré hors <strong>)
)
TARGET = '\u2019'   # '  RIGHT SINGLE QUOTATION MARK

LABELS = {
    '\u0027': "U+0027 '",
    '\u2018': "U+2018 \u2018",
    '\u02BC': "U+02BC ʼ",
    '\u02BE': "U+02BE ʾ",
    '\u02BF': "U+02BF ʿ",
}


def is_in_strong(node) -> bool:
    return any(isinstance(p, Tag) and p.name == 'strong' for p in node.parents)


def normalize_apostrophes_outside(soup: BeautifulSoup) -> list[dict]:
    """Remplace les sources → U+2019 dans les nœuds texte hors <strong>."""
    records = []

    for node in soup.find_all(string=True):
        if is_in_strong(node):
            continue

        original = str(node)
        current  = original

        for src in SOURCES:
            if src in current:
                n = current.count(src)
                new = current.replace(src, TARGET)
                records.append({
                    'source': LABELS[src],
                    'statut': f'{n} occurrence(s)',
                    'avant' : current,
                    'après' : new,
                })
                current = new

        if current != original:
            node.replace_with(NavigableString(current))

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
    records = normalize_apostrophes_outside(soup)

    HTML_OUT.write_text(str(soup), encoding='utf-8')

    CSV_OUT.parent.mkdir(parents=True, exist_ok=True)
    with CSV_OUT.open('w', newline='', encoding='utf-8') as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=['source', 'statut', 'avant', 'après'],
            quoting=csv.QUOTE_ALL,
        )
        writer.writeheader()
        writer.writerows(records)

    from collections import Counter
    counts = Counter(r['source'] for r in records)
    print('03f | normalize_apostrophes_outside :')
    for src in SOURCES:
        n = counts.get(LABELS[src], 0)
        if n:
            print(f'      {LABELS[src]} : {n}')
    print(f'     Total : {len(records)}')
    print(f'  → {HTML_OUT}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
