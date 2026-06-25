#!/usr/bin/env python3
"""
03e_normalize_translit_chars.py
================================

Normalise les caractères de translittération mal saisis dans les <strong>.

Substitutions (dans l'ordre) :
    ğ U+011F → ǧ U+01E7   (ج — g-turc confondu avec g-caron DIN)
    ḡ U+1E21 → ġ U+0121   (غ)
    ḑ U+1E11 → ḍ U+1E0D   (ض)
    ẖ U+1E96 → ḫ U+1E2B   (خ)
    ʽ U+02BD → ʿ U+02BF   (ع — virgule inversée modificatrice)
    ᾽ U+1FBD → ʾ U+02BE   (hamza — koronis grec saisi par erreur)

Seuls les nœuds texte descendants de <strong> sont modifiés.

I/O
---
    IN  : docs/20260318_DiSBIAC_03d.html
    OUT : docs/20260318_DiSBIAC_03e.html
    CSV : travail/03e_normalize_translit_chars.csv
"""

import csv
from pathlib import Path
from bs4 import BeautifulSoup, Tag
from bs4.element import NavigableString

HTML_IN  = Path('docs/20260318_DiSBIAC_03d.html')
HTML_OUT = Path('docs/20260318_DiSBIAC_03e.html')
CSV_OUT  = Path('travail/03e_normalize_translit_chars.csv')

SUBSTITUTIONS = [
    ('\u011F', '\u01E7', 'ğ→ǧ'),   # ğ → ǧ  (ج)
    ('\u1E21', '\u0121', 'ḡ→ġ'),   # ḡ → ġ  (غ)
    ('\u1E11', '\u1E0D', 'ḑ→ḍ'),   # ḑ → ḍ  (ض)
    ('\u1E96', '\u1E2B', 'ẖ→ḫ'),   # ẖ → ḫ  (خ)
    ('\u02BD', '\u02BF', 'ʽ→ʿ'),   # ʽ → ʿ  (ع)
    ('\u1FBD', '\u02BE', '᾽→ʾ'),   # ᾽ → ʾ  (hamza — koronis grec)
]


def is_in_strong(node) -> bool:
    return any(isinstance(p, Tag) and p.name == 'strong' for p in node.parents)


def build_entry_index(soup: BeautifulSoup) -> dict:
    """Construit un index id(élément_toplevel) → texte de l'entrée lexicale."""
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


def normalize_translit_chars(soup: BeautifulSoup) -> list[dict]:
    """Applique les substitutions dans tous les nœuds texte des <strong>."""
    records = []
    body = soup.find('body') or soup
    entry_index = build_entry_index(soup)

    for node in soup.find_all(string=True):
        if not is_in_strong(node):
            continue

        ancestor = get_toplevel_ancestor(node, body)
        entree = entry_index.get(id(ancestor), '(non trouvé)')

        original = str(node)
        current  = original

        for src, dst, label in SUBSTITUTIONS:
            if src in current:
                n = current.count(src)
                new = current.replace(src, dst)
                records.append({
                    'entree_lexicale': entree,
                    'operation'      : label,
                    'statut'         : f'{n} occurrence(s)',
                    'avant'          : current,
                    'après'          : new,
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
    records = normalize_translit_chars(soup)

    HTML_OUT.write_text(str(soup), encoding='utf-8')

    CSV_OUT.parent.mkdir(parents=True, exist_ok=True)
    with CSV_OUT.open('w', newline='', encoding='utf-8') as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=['entree_lexicale', 'operation', 'statut', 'avant', 'après'],
            quoting=csv.QUOTE_ALL,
        )
        writer.writeheader()
        writer.writerows(records)

    from collections import Counter
    counts = Counter(r['operation'] for r in records)
    print('03e | normalize_translit_chars :')
    for _, _, label in SUBSTITUTIONS:
        n = counts.get(label, 0)
        if n:
            print(f'      {label} : {n}')
    print(f'     Total : {len(records)}')
    print(f'  → {HTML_OUT}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
